"""rss-mechanism/1 runtime for Isaac (level-2 harness): re-forms and tracks seals / snaps / joins while PhysX runs.

The exporter writes each mechanism's joined state as stage joints (``states[<joined>].joints``, enabled only when it
starts joined) with PhysX ``breakForce``; the ``rss_mechanisms`` controller that should re-close them in Isaac does
not exist in this install (manifest ``mechanisms_runtime`` names it, ``import rss_mechanisms`` fails), so this is a
minimal stand-in following RoboSimStudio's spec (robosimstudio/specs/mechanism.py):

* a unit = two bodies + the joint that joins them + the mated relative pose (``rel_pose`` of b in a's frame).
  A seal has one unit per ``params.points`` entry (it zips point by point); a join/snap/plug has one unit.
* free unit: once its bodies have come ``release_pos_tol_m`` apart (re-arm), it closes when they are within
  ``pos_tol_m`` and ``rot_tol_rad`` of the mated pose -> its joint's ``physics:jointEnabled`` is set True.
* joined unit: PhysX breaks the joint at ``breakForce``; the runtime sees the bodies leave the mated pose by more
  than ``release_pos_tol_m`` and disables the joint (so it can re-form later).
* the mechanism's state is the joined state when all its units are joined, else the free state.

Latches use the exporter's own ``latch_runtime.LatchController`` (loaded if present). Screws: see _Screw. Not handled (reported):
``stick`` (bonds are deformable attachments) and soft (deformable) attachment toggles.
Only the scene's OWN mechanism joints are touched -- nothing ever joins a gripper to an object.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _rot(q, v):
    p = _qmul(_qmul(q, (v[0], v[1], v[2], 0.0)), (-q[0], -q[1], -q[2], q[3]))
    return p[:3]


def _conj(q):
    return (-q[0], -q[1], -q[2], q[3])


class _Unit:
    def __init__(self, stage, a, b, joint, rel, trig):
        from pxr import UsdPhysics
        self.a, self.b, self.joint, self.rel = a, b, joint, rel
        self.pos_tol = float(trig.get("pos_tol_m") or 0.003)
        self.rot_tol = float(trig.get("rot_tol_rad") or 0.35)
        self.release = float(trig.get("release_pos_tol_m") or 2 * self.pos_tol)
        self.attr = UsdPhysics.Joint(stage.GetPrimAtPath(joint)).GetJointEnabledAttr()
        self.joined = bool(self.attr.Get()) if self.attr and self.attr.HasAuthoredValue() else True
        self.armed = False
        self.events = []
        self.on_form = None

    def error(self, pose):
        (pa, qa), (pb, qb) = pose(self.a), pose(self.b)
        rp = _rot(_conj(qa), tuple(x - y for x, y in zip(pb, pa)))
        rq = _qmul(_conj(qa), qb)
        want_p, want_q = self.rel["p"], self.rel["q"]
        dp = math.dist(rp, want_p)
        d = abs(sum(x * y for x, y in zip(rq, want_q)))
        return dp, 2 * math.acos(min(1.0, d))

    def step(self, pose, t):
        dp, dr = self.error(pose)
        if self.joined:
            if dp > self.release:  # PhysX broke the joint (breakForce): free it so it can re-form
                self.attr.Set(False)
                self.joined, self.armed = False, True
                self.events.append({"t": round(t, 4), "joint": self.joint, "event": "break", "dp": round(dp, 5)})
                return True
        else:
            if not self.armed and dp > self.release:
                self.armed = True
            if self.armed and dp < self.pos_tol and dr < self.rot_tol:
                self.attr.Set(True)
                self.joined, self.armed = True, False
                if self.on_form:
                    self.on_form(self.joint)
                self.events.append({"t": round(t, 4), "joint": self.joint, "event": "form", "dp": round(dp, 5),
                                    "dr": round(dr, 4)})
                return True
        return False


class _Screw:
    """An rss screw: seated (weld) / threaded (turn + rack-and-pinion gear to a carrier slide) / loose.

    Axial offset ax = (b's position in a's frame - rel_pose.p) . axis  (0 = seated depth, thread_len = thread start).
    * seat    threaded -> seated when ax <= seat.travel_m: the seated weld is re-framed to the bolt's CURRENT pose
              (no snap; the bolt keeps its turned angle) and enabled. The threaded joints stay enabled: they agree
              with the weld while it holds, and keep the carrier on the bolt so a later crack resumes threading.
    * crack   seated -> threaded when PhysX breaks the weld at its breakTorque (crack.torque_nm): seen as the bolt
              leaving the weld pose (> 0.3 mm or > 1 deg) -> the weld is disabled.
    * unthread threaded -> loose when ax >= unthread.travel_m: turn + gear disabled, the bolt comes free.
    * thread  loose -> threaded when the bolt is back on the axis (lateral <= pos_tol, tilt <= rot_tol) within
              entry_tol of the thread start, after having been release_pos_tol away: turn + gear re-enabled.
    """
    CRACK_POS, CRACK_ROT = 2e-3, math.radians(10.0)   # fallback if no PhysX break event arrives
    RESEAT_HYST = 5e-4
    CRACK_TURN = math.radians(0.2)
    SEAT_MIN_TURN = math.radians(20.0)
    SEAT_MIN_DESCENT = 3e-4             # with no known tightening sign, the bolt must have come down this far  # at least this much turning-in before a (re)seat
    TURN_FRACTION = 0.7               # seat needs >= 70 % of the turns the depth implies (pitch)   # a broken weld counts as a crack only after this much loosening turn                                  # after a crack, back out this far before it can re-seat

    def __init__(self, stage, d):
        from pxr import UsdPhysics
        self.stage, self.d, self.name = stage, d, d["name"]
        self.a, self.b = d["bodies"]
        pr = d.get("params") or {}
        self.rel = pr["rel_pose"]
        ax = pr.get("axis") or [0, 0, 1]
        n = math.sqrt(sum(v * v for v in ax)) or 1.0
        self.axis = [v / n for v in ax]
        self.tl = float(pr.get("thread_len_m") or 0.0)
        tr = d.get("triggers") or {}
        self.t_seat = float((tr.get("seat") or {}).get("travel_m") or 1.5e-4)
        self.t_unthread = float((tr.get("unthread") or {}).get("travel_m") or self.tl)
        th = tr.get("thread") or {}
        self.th_pos, self.th_rot = float(th.get("pos_tol_m") or 0.002), float(th.get("rot_tol_rad") or 0.08)
        self.th_entry = float(th.get("entry_tol_m") or 0.002)
        self.th_release = float(th.get("release_pos_tol_m") or 0.004)
        st = d.get("states") or {}
        self.j_seated = (st.get("seated") or {}).get("joints") or []
        self.j_thread = (st.get("threaded") or {}).get("joints") or []
        self._J = lambda p: UsdPhysics.Joint(stage.GetPrimAtPath(p))
        en = lambda js: bool(js) and all(bool(self._J(j).GetJointEnabledAttr().Get()) if self._J(j).GetJointEnabledAttr().HasAuthoredValue() else True for j in js)
        self.state = "seated" if en(self.j_seated) else ("threaded" if en(self.j_thread) else "loose")
        self.armed = False
        self.weld_broken = False
        self.seat_armed = True
        self.weld_target = None  # bolt's world pose the weld holds
        self.seat_q = None       # bolt orientation when it seated (net turn since then decides crack vs over-tighten)
        self.tight_sign = None   # sign of the bolt's twist about the axis while it threads IN (from its seat)
        self._prev_q = None
        self._ax_ref, self._net_twist, self._twist_at_hi = None, 0.0, 0.0   # axial offset where threading (re)started, twist since
        self.pitch = float(pr.get("pitch_m") or 0.001)
        self.rewelds = 0
        self.cracked = False
        self.events = []
        self.on_form = None
        self.last = {}

    def _set(self, joints, on):
        for j in joints:
            self._J(j).GetJointEnabledAttr().Set(bool(on))

    def _geom(self, pose):
        (pa, qa), (pb, qb) = pose(self.a), pose(self.b)
        rp = _rot(_conj(qa), tuple(x - y for x, y in zip(pb, pa)))
        rq = _qmul(_conj(qa), qb)
        off = [x - y for x, y in zip(rp, self.rel["p"])]
        ax = sum(o * a for o, a in zip(off, self.axis))
        lateral = math.sqrt(max(0.0, sum(o * o for o in off) - ax * ax))
        dq = _qmul(rq, _conj(tuple(self.rel["q"])))
        aw = _rot(dq, self.axis)
        tilt = math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(aw, self.axis)))))
        return ax, lateral, tilt, (pb, qb), (pa, qa)

    def _reframe_weld(self, pb, qb, pa, qa):
        """Point the seated weld at the bolt's current pose (frame on body0, or the world when body0 is unset)."""
        from pxr import Gf
        for j in self.j_seated:
            jp = self.stage.GetPrimAtPath(j)
            J = self._J(j)
            b0 = J.GetBody0Rel().GetTargets()
            p1 = J.GetLocalPos1Attr().Get() or Gf.Vec3f(0, 0, 0)
            r1 = J.GetLocalRot1Attr().Get() or Gf.Quatf(1, 0, 0, 0)
            q1 = (r1.GetImaginary()[0], r1.GetImaginary()[1], r1.GetImaginary()[2], r1.GetReal())
            # joint frame in world = bolt pose * local1
            fw_p = tuple(x + y for x, y in zip(pb, _rot(qb, tuple(p1))))
            fw_q = _qmul(qb, q1)
            if b0:
                (p0, q0) = self._pose_of(str(b0[0]))
                lp = _rot(_conj(q0), tuple(x - y for x, y in zip(fw_p, p0)))
                lq = _qmul(_conj(q0), fw_q)
            else:
                lp, lq = fw_p, fw_q
            J.GetLocalPos0Attr().Set(Gf.Vec3f(*lp))
            J.GetLocalRot0Attr().Set(Gf.Quatf(lq[3], lq[0], lq[1], lq[2]))

    def step(self, pose, t):
        self._pose_of = pose
        ax, lat, tilt, (pb, qb), (pa, qa) = self._geom(pose)
        self.last = {"axial_m": round(ax, 6), "lateral_m": round(lat, 6), "tilt_deg": round(math.degrees(tilt), 3)}
        ev = None
        axis_w = _rot(qa, tuple(self.axis))
        twist = 0.0
        if self._prev_q is not None:
            dq = _qmul(qb, _conj(self._prev_q))
            if dq[3] < 0:
                dq = tuple(-v for v in dq)
            twist = 2 * math.atan2(sum(x * y for x, y in zip(dq[:3], axis_w)), dq[3])
        self._prev_q = qb
        if self.state == "threaded":
            if self._ax_ref is None:
                self._ax_ref, self._net_twist, self._twist_at_hi = ax, 0.0, 0.0
            self._net_twist += twist
            if ax > self._ax_ref:  # highest point since threading (re)started, and the twist there
                self._ax_ref, self._twist_at_hi = ax, self._net_twist
            # to seat, the bolt must have TURNED IN for the depth it went down since its highest point (a push
            # slides it axially through the soft gear), and at least SEAT_MIN_TURN: a cracked screw resting at
            # the seat does not re-seat by jitter
            turn_in = self._net_twist - self._twist_at_hi
            if self.tight_sign is not None:
                turn_in *= self.tight_sign
            else:
                turn_in = abs(turn_in)
            need = max(self.SEAT_MIN_TURN,
                       self.TURN_FRACTION * 2 * math.pi * max(0.0, self._ax_ref - ax) / self.pitch)
            turned_in = turn_in >= need
            if self.tight_sign is None and (self.cracked or self._ax_ref - ax < self.SEAT_MIN_DESCENT):
                # tightening direction unknown: a screw that started seated and cracked is not re-seated (being
                # unscrewed it can be pushed back down through the soft gear); a threaded one must truly descend
                turned_in = False
            if ax <= self.t_seat and turned_in:
                if self.tight_sign is None and abs(self._net_twist - self._twist_at_hi) > 1e-3:
                    self.tight_sign = 1.0 if self._net_twist - self._twist_at_hi > 0 else -1.0
                self._reframe_weld(pb, qb, pa, qa)
                self._set(self.j_seated, True)
                self.weld_target = (pb, qb)
                self.seat_q = qb
                self.weld_broken = False
                self._ax_ref = None
                self.state, ev = "seated", "seat"
            elif ax >= self.t_unthread:
                self._set(self.j_thread, False)
                self._ax_ref = None
                self.state, ev, self.armed = "loose", "unthread", False
        elif self.state == "seated":
            if getattr(self, "_reweld", False):
                self._set(self.j_seated, True)
                self._reweld = False
            if self.weld_target is None:
                self.weld_target = (pb, qb)
            p0, q0 = self.weld_target
            dp = math.dist(pb, p0)
            d = abs(sum(x * y for x, y in zip(qb, q0)))
            dr = 2 * math.acos(min(1.0, d))
            broke = self.weld_broken or dp > self.CRACK_POS or dr > self.CRACK_ROT
            # signed turn since the weld formed, about the screw axis (+ = the tightening direction)
            if self.seat_q is None:
                self.seat_q = q0
            dqw = _qmul(qb, _conj(self.seat_q))
            if dqw[3] < 0:
                dqw = tuple(-v for v in dqw)
            turned_raw = 2 * math.atan2(sum(x * y for x, y in zip(dqw[:3], axis_w)), dqw[3])
            turned = turned_raw * (self.tight_sign or 0.0)
            loosening = self.tight_sign is None or turned < -self.CRACK_TURN
            if broke and not loosening:
                # broken by over-TIGHTENING: a seated screw does not loosen that way -> re-weld where it is
                self._reframe_weld(pb, qb, pa, qa)
                self._set(self.j_seated, False)   # re-enabled next step, so PhysX re-creates the joint
                self._reweld = True
                self.weld_target, self.weld_broken, broke = (pb, qb), False, False
                self.rewelds += 1
                if self.on_form:  # the weld is whole again: clear the evaluator's broken-joint record
                    for j in self.j_seated:
                        self.on_form(j)
                if self.rewelds <= 3:
                    self.events.append({"t": round(t, 4), "event": "reweld_overtighten", **self.last})
            if broke:  # PhysX broke the weld at its breakTorque in the loosening direction (crack)
                self._set(self.j_seated, False)
                self._set(self.j_thread, True)
                self.weld_target = None
                self.seat_q = None
                self.weld_broken = False
                self.seat_armed = False
                self.cracked = True
                self.state, ev = "threaded", "crack"
        else:  # loose
            if not self.armed and (lat > self.th_release or abs(ax - self.tl) > self.th_release):
                self.armed = True
            if (self.armed and lat <= self.th_pos and tilt <= self.th_rot and abs(ax - self.tl) <= self.th_entry):
                self._set(self.j_thread, True)
                self.state, ev = "threaded", "thread"
        if ev:
            self.events.append({"t": round(t, 4), "event": ev, **self.last})
            if self.on_form and ev in ("seat", "thread"):
                for j in (self.j_seated if ev == "seat" else self.j_thread):
                    self.on_form(j)


class MechanismRuntime:
    def __init__(self, stage, manifest, physx, exporter_dir=None, bundle_dir=None):
        self.stage, self.physx = stage, physx
        self.mechs, self.unsupported, self.latches = {}, {}, None
        self.screws = {}
        self.broken = set()  # joints PhysX reported broken (JOINT_BREAK events, fed by level2.py)
        self._is_body, self._static_pose = {}, {}
        from pxr import UsdGeom
        self._UsdGeom = UsdGeom
        for d in manifest.get("mechanisms") or []:
            name, typ = d.get("name"), d.get("type")
            if typ == "latch":
                continue
            br = d.get("break") or {}
            trig = next(iter((d.get("triggers") or {}).values()), {}) or {}
            joined_state = br.get("from_state") or trig.get("to_state")
            free_state = br.get("to_state") or trig.get("from_state")
            params = d.get("params") or {}
            if typ == "screw":
                try:
                    self.screws[name] = _Screw(stage, d)
                except Exception as exc:  # noqa: BLE001
                    self.unsupported[name] = f"screw: {type(exc).__name__}: {exc}"
                continue
            if typ == "stick" or (params.get("soft") or {}).get("attachment"):
                self.unsupported[name] = f"type {typ}: not handled by this runtime (soft attachment)"
                continue
            units = []
            if params.get("points"):
                for pt in params["points"]:
                    a, b = pt["bodies"]
                    units.append(_Unit(stage, a, b, pt["joint"], pt["rel_pose"], trig))
            else:
                joints = ((d.get("states") or {}).get(joined_state) or {}).get("joints") or []
                rel = params.get("rel_pose")
                if rel is None and params.get("mated") and len(params["mated"]) == 7:
                    m = params["mated"]
                    rel = {"p": m[:3], "q": m[3:]}
                bodies = d.get("bodies") or []
                if len(joints) == 1 and len(bodies) == 2 and rel:
                    units.append(_Unit(stage, bodies[0], bodies[1], joints[0], rel, trig))
                else:
                    self.unsupported[name] = f"type {typ}: no single joint + rel_pose to re-form ({len(joints)} joints)"
                    continue
            self.mechs[name] = {"type": typ, "units": units, "joined": joined_state, "free": free_state,
                                "has_trigger": bool(trig)}
        # latches: the exporter's own controller
        for src in [Path(bundle_dir or ".") / "rss_latch_runtime.py", Path(exporter_dir or ".") / "latch_runtime.py"]:
            if src.exists() and any(d.get("type") == "latch" for d in manifest.get("mechanisms") or []):
                import importlib.util
                spec = importlib.util.spec_from_file_location("rss_latch_runtime", src)
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                self.latches = mod.LatchController(stage)
                self._latch_pose = mod.physx_pose_of(stage)
                break

    def joint_broken(self, path):
        self.broken.add(path)
        for sc in self.screws.values():
            if path in sc.j_seated:
                sc.weld_broken = True

    def set_on_form(self, fn):
        """fn(joint_path) when a unit re-forms (e.g. to clear doab_eval's broken-joint record)."""
        for m in self.mechs.values():
            for u in m["units"]:
                u.on_form = fn
        for sc in self.screws.values():
            sc.on_form = fn

    def _pose(self, path):
        if path not in self._is_body:
            from pxr import UsdPhysics
            pr = self.stage.GetPrimAtPath(path)
            self._is_body[path] = bool(pr) and pr.HasAPI(UsdPhysics.RigidBodyAPI)
        if self._is_body[path]:
            got = self.physx.get_rigidbody_transformation(path)
            if got and got.get("ret_val"):
                return tuple(map(float, got["position"])), tuple(map(float, got["rotation"]))
        if path in self._static_pose:
            return self._static_pose[path]
        m = self._UsdGeom.Xformable(self.stage.GetPrimAtPath(path)).ComputeLocalToWorldTransform(0)
        t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
        out = (t[0], t[1], t[2]), (*q.GetImaginary(), q.GetReal())
        if not self._is_body[path]:
            self._static_pose[path] = out  # a static prim does not move
        return out

    def step(self, t):
        for m in self.mechs.values():
            for u in m["units"]:
                if m["has_trigger"] or u.joined:
                    u.step(self._pose, t)
        for sc in self.screws.values():
            sc.step(self._pose, t)
        if self.latches:
            self.latches.step(self._latch_pose, t)

    def state(self, name):
        if self.latches and name in getattr(self.latches, "items", {}):
            return self.latches.state(name)
        if name in self.screws:
            return self.screws[name].state
        m = self.mechs[name]
        return m["joined"] if all(u.joined for u in m["units"]) else m["free"]

    def report(self):
        out = {n: {"type": m["type"], "state": self.state(n), "units_joined": sum(u.joined for u in m["units"]),
                   "units": len(m["units"]), "events": [e for u in m["units"] for e in u.events]}
               for n, m in self.mechs.items()}
        for n, sc in self.screws.items():
            out[n] = {"type": "screw", "state": sc.state, "events": sc.events, "rewelds": sc.rewelds, **sc.last}
        if self.latches:
            for n in self.latches.items:
                out[n] = {"type": "latch", "state": self.latches.state(n)}
        return {"mechanisms": out, "unsupported": self.unsupported}
