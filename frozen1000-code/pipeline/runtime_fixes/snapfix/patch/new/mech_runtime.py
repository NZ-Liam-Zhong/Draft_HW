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
  than ``release_pos_tol_m`` and disables the joint (so it can re-form later). A CATCH (``params.catch``: an
  articulation-internal snap exported as a D6 joint whose drives are capped at the break force / torque, 2026-11-13)
  gives way by turning, so it is also let go once it has turned more than ``params.catch.rot_release_rad``.
* the mechanism's state is the joined state when all its units are joined, else the free state.

Latches use the exporter's own ``latch_runtime.LatchController`` (loaded if present). Screws: see _Screw. Sticks (labels,
liners, tape: bonds as a deformable attachment): see _Stick (2026-11-13: per-bond peel / re-stick). Not handled
(reported): other soft (deformable) attachment toggles.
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
        self.rot_release = None  # a catch (capped-drive snap, 2026-11-13): it gives way by turning, so it lets go past this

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
        apart = dp > self.release or (self.rot_release is not None and dr > self.rot_release)
        if self.joined:
            if apart:  # PhysX broke the joint (breakForce), or a catch's drive gave way: free it so it can re-form
                self.attr.Set(False)
                self.joined, self.armed = False, True
                self.events.append({"t": round(t, 4), "joint": self.joint, "event": "break", "dp": round(dp, 5)})
                return True
        else:
            if not self.armed and apart:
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
        # a clamping screw's clamp joints (rss.screw clamps=): with the seated state, but not the bolt's weld
        self.j_clamp = [j for j in self.j_seated
                        if stage.GetPrimAtPath(j) and stage.GetPrimAtPath(j).GetCustomDataByKey("rss:screw_clamp")]
        self.j_seated = [j for j in self.j_seated if j not in self.j_clamp]
        self.j_thread = (st.get("threaded") or {}).get("joints") or []
        self._J = lambda p: UsdPhysics.Joint(stage.GetPrimAtPath(p))
        en = lambda js: bool(js) and all(bool(self._J(j).GetJointEnabledAttr().Get()) if self._J(j).GetJointEnabledAttr().HasAuthoredValue() else True for j in js)
        self.state = "seated" if en(self.j_seated) else ("threaded" if en(self.j_thread) else "loose")
        thr_on = bool(self.j_thread) and all(
            bool(self._J(j).GetJointEnabledAttr().Get()) if self._J(j).GetJointEnabledAttr().HasAuthoredValue() else True
            for j in self.j_thread)
        # thread servo (2026-11-29, snapdbg): PhysX's rack-and-pinion ties the screw's spin to the carrier's velocity in the
        # WORLD, not along the slide on its host. On a host that moves along the axis (a part lifted, dropped, carried) a
        # threaded screw whose thread friction stops it turning is therefore held still in the world and the host leaves it:
        # 019fea63's carrier_screw_3 "unthreaded" 5 mm in 28 ms with 0.0 deg of turn when its 0.22 kg host fell 4 mm.
        # So when the hole's part is a dynamic body the gear stays OFF and the runtime is the thread: every step the
        # carrier's slide (host -> carrier, relative) is driven to  x_engage + turn x pitch / 2 pi  (turn = the screw's
        # twist about the axis in the host's frame since the thread engaged). Turning moves it by the pitch; pushing or
        # pulling along the axis does not (a self-locking thread). A static or kinematic host keeps the exported gear.
        _host = stage.GetPrimAtPath(self.a)
        _dyn = bool(_host) and _host.HasAPI(UsdPhysics.RigidBodyAPI) and not bool(
            UsdPhysics.RigidBodyAPI(_host).GetKinematicEnabledAttr().Get())
        self.j_gear = [j for j in self.j_thread
                       if stage.GetPrimAtPath(j) and stage.GetPrimAtPath(j).GetTypeName() == "PhysxPhysicsRackAndPinionJoint"]
        self.j_slide = [j for j in ((pr.get("carrier") or {}).get("joints") or [])
                        if stage.GetPrimAtPath(j) and stage.GetPrimAtPath(j).IsA(UsdPhysics.PrismaticJoint)]
        self.servo = bool(_dyn and self.j_gear and len(self.j_slide) == 1 and float(pr.get("pitch_m") or 0.0) > 0.0)
        self._sx0, self._stw, self._servo_on = None, 0.0, False
        for j in self.j_thread:   # the thread's friction as a Coulomb drive, on with the thread
            self._friction(stage.GetPrimAtPath(j), thr_on)
        self._slide_hold(not thr_on)
        if self.servo:
            for j in self.j_gear:   # the gear is never on in PhysX; its logical state is kept for the evaluator
                self._J(j).GetJointEnabledAttr().Set(False)
                stage.GetPrimAtPath(j).SetCustomDataByKey("rss:logical_enabled", bool(thr_on))
            self._servo_arm(thr_on)
        self.armed = False
        self.weld_broken = False
        self.seat_armed = True
        self.weld_target = None  # bolt pose IN THE HOST (body a) FRAME that the weld holds (fixer 1zb)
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

    # thread friction (fixer 1r, 2026-11-14): RoboSimStudio carries thread_friction_nm while threaded as MuJoCo
    # frictionloss, a COULOMB torque. The exporter writes threaded_turn's angular drive as a plain viscous damper
    # (the Coulomb torque at 1 rev/s; damping 0 while the joint is off, the value in customData rss:drive_damping),
    # which is no friction at rest (a cracked screw winds out under gravity: 019fd5fb screw_08) and several times it
    # at speed (a fingertip twist at a few rev/s stalls). Here the drive is a Coulomb friction: a velocity drive to 0
    # capped at the friction torque (maxForce), saturating from THREAD_SLIP_DEG_S up, on whenever the thread is.
    THREAD_SLIP_DEG_S = 2.0

    def _thread_friction_nm(self, prim):
        f = float(((self.d.get("params") or {}).get("thread_friction_nm")) or 0.0)
        if f <= 0.0:
            dmp = prim.GetCustomDataByKey("rss:drive_damping")
            f = 360.0 * float(dmp) if dmp is not None else 0.0
        return f

    def _friction(self, prim, on):
        from pxr import UsdPhysics
        if prim.GetCustomDataByKey("rss:drive_damping") is None:
            return
        drv = UsdPhysics.DriveAPI.Get(prim, "angular")
        if not drv:
            return
        f = self._thread_friction_nm(prim)
        (drv.GetMaxForceAttr() or drv.CreateMaxForceAttr()).Set(float(f) if on else 0.0)
        (drv.GetDampingAttr() or drv.CreateDampingAttr()).Set(float(f / self.THREAD_SLIP_DEG_S) if on else 0.0)

    def _slide_hold(self, on):
        """The carrier's slide: a velocity hold (customData rss:slide_hold_damping, N s/m) while the thread is off,
        so a carrier with nothing driving it (no gravity, no collider) rests where it is instead of drifting along
        the axis (74b66f021ad0: 86 mm); off while the gear drives it (it would add to the thread's friction)."""
        from pxr import UsdPhysics
        for j in ((self.d.get("params") or {}).get("carrier") or {}).get("joints") or []:
            prim = self.stage.GetPrimAtPath(j)
            c = prim.GetCustomDataByKey("rss:slide_hold_damping") if prim else None
            drv = UsdPhysics.DriveAPI.Get(prim, "linear") if c is not None else None
            if drv:
                (drv.GetDampingAttr() or drv.CreateDampingAttr()).Set(float(c) if on else 0.0)

    SERVO_SAT_M = 2.5e-4     # the slide servo saturates at SERVO_HOLD_G x the screw's weight within this lag
    SERVO_HOLD_G = 200.0     # ... and holds the screw + carrier on the thread against that many g
    SERVO_MIN_N = 2.0
    SERVO_TURN_OK = 1.0      # rad per runtime step (80 rev/s at 500 Hz): a turn read from two poses is trusted up to
                             # here. The exporter raises a screw's spin limit to ~1e8 deg/s so a seated weld can crack; a
                             # cracked screw still under that torque spins past pi per step and its turn cannot be read
                             # (aliases), while the servo holds it in the thread: its spin then shook the host
                             # (rt_jolt screw_above: the two ring screws' welds moved 2.9 mm). A screw turning faster than
                             # this leaves its thread at once (unthread), as the gear lets it within ~0.1 s. Capping the
                             # spin instead (physxRigidBody:maxAngularVelocity) does not work: PhysX clamps the velocity
                             # an applied torque adds before solving, so a light screw could no longer be turned at all.

    def _set(self, joints, on):
        for j in joints:
            J = self._J(j)
            J.GetJointEnabledAttr().Set(bool(on) and not (self.servo and j in self.j_gear))
            if self.servo and j in self.j_gear:
                J.GetPrim().SetCustomDataByKey("rss:logical_enabled", bool(on))
            self._friction(J.GetPrim(), on)
        if joints is self.j_thread:
            self._slide_hold(not on)
            if self.servo:
                self._servo_arm(on)

    def _servo_arm(self, on):
        """The slide's drive as the thread: armed (its hold is switched on in the next step(), at the carrier's place
        then, and its target follows the turn while threaded) or released."""
        from pxr import UsdPhysics
        self._sx0, self._stw = None, 0.0
        self._servo_on = bool(on)
        if not on:
            prim = self.stage.GetPrimAtPath(self.j_slide[0])
            drv = UsdPhysics.DriveAPI.Get(prim, "linear") or UsdPhysics.DriveAPI.Apply(prim, "linear")
            (drv.GetStiffnessAttr() or drv.CreateStiffnessAttr()).Set(0.0)
            (drv.GetMaxForceAttr() or drv.CreateMaxForceAttr()).Set(float("inf"))
            (drv.GetTargetVelocityAttr() or drv.CreateTargetVelocityAttr()).Set(0.0)
            self._slide_hold(not self._thread_on())

    def _slide_x(self, pose):
        """The carrier's coordinate on its slide (m): joint frame 1's origin in frame 0, along the joint's X."""
        from pxr import Gf
        J = self._J(self.j_slide[0])

        def frame(rel, pos, rot):
            p = pos.Get() or Gf.Vec3f(0, 0, 0)
            r = rot.Get() or Gf.Quatf(1, 0, 0, 0)
            q = (r.GetImaginary()[0], r.GetImaginary()[1], r.GetImaginary()[2], r.GetReal())
            tg = rel.GetTargets()
            if not tg:
                return tuple(p), q
            bp, bq = pose(str(tg[0]))
            return tuple(x + y for x, y in zip(bp, _rot(bq, tuple(p)))), _qmul(bq, q)
        p0, q0 = frame(J.GetBody0Rel(), J.GetLocalPos0Attr(), J.GetLocalRot0Attr())
        p1, _ = frame(J.GetBody1Rel(), J.GetLocalPos1Attr(), J.GetLocalRot1Attr())
        return _rot(_conj(q0), tuple(x - y for x, y in zip(p1, p0)))[0]

    def _servo_step(self, pose, twist):
        from pxr import UsdPhysics
        prim = self.stage.GetPrimAtPath(self.j_slide[0])
        drv = UsdPhysics.DriveAPI.Get(prim, "linear") or UsdPhysics.DriveAPI.Apply(prim, "linear")
        if self._sx0 is None:   # engaged this step (or at the start): the thread holds the screw where it is
            self._sx0, self._stw = self._slide_x(pose), 0.0
            (drv.GetTargetPositionAttr() or drv.CreateTargetPositionAttr()).Set(float(self._sx0))
            (drv.GetTargetVelocityAttr() or drv.CreateTargetVelocityAttr()).Set(0.0)
            m = 0.0
            for b in (self.b, ((self.d.get("params") or {}).get("carrier") or {}).get("body")):
                bp = self.stage.GetPrimAtPath(b) if b else None
                a = UsdPhysics.MassAPI(bp).GetMassAttr() if bp else None
                m += float(a.Get() or 0.0) if a and a.HasAuthoredValue() else 0.0
            cap = max(self.SERVO_MIN_N, self.SERVO_HOLD_G * 9.81 * m)
            k = cap / self.SERVO_SAT_M
            (drv.GetStiffnessAttr() or drv.CreateStiffnessAttr()).Set(float(k))
            (drv.GetDampingAttr() or drv.CreateDampingAttr()).Set(float(2.0 * math.sqrt(k * max(m, 1e-4))))
            (drv.GetMaxForceAttr() or drv.CreateMaxForceAttr()).Set(float(cap))
            return
        tv = drv.GetTargetVelocityAttr() or drv.CreateTargetVelocityAttr()
        if self.state != "threaded":   # seated: the weld holds the screw, the carrier stays with it
            if tv.Get():
                tv.Set(0.0)
            return
        self._stw += twist
        lead = self.pitch / (2.0 * math.pi)
        tgt = self._sx0 + self._stw * lead
        drv.GetTargetPositionAttr().Set(float(tgt))
        dt = getattr(self, "_dt_rt", None)
        tv.Set(float(twist * lead / dt) if dt else 0.0)   # the thread's own axial speed: the damper acts on the lag only
        self.last["servo_target_m"] = round(tgt, 6)

    def _clamps(self, on, pose=None):
        """A clamping screw's clamp joints: off; or on, each only if its part stands at its hole (its two frames
        within the thread's pos_tol, their X axes -- the screw axis -- within rot_tol; any turn about it)."""
        from pxr import Gf
        for j in self.j_clamp:
            J = self._J(j)
            ok = bool(on)
            if ok and pose is not None:
                def world(rel, frame_p, frame_r):
                    p = frame_p.Get() or Gf.Vec3f(0, 0, 0)
                    r = frame_r.Get() or Gf.Quatf(1, 0, 0, 0)
                    q = (r.GetImaginary()[0], r.GetImaginary()[1], r.GetImaginary()[2], r.GetReal())
                    tg = rel.GetTargets()
                    if not tg:
                        return tuple(p), q
                    bp, bq = pose(str(tg[0]))
                    return tuple(x + y for x, y in zip(bp, _rot(bq, tuple(p)))), _qmul(bq, q)
                p0, q0 = world(J.GetBody0Rel(), J.GetLocalPos0Attr(), J.GetLocalRot0Attr())
                p1, q1 = world(J.GetBody1Rel(), J.GetLocalPos1Attr(), J.GetLocalRot1Attr())
                x0, x1 = _rot(q0, (1.0, 0.0, 0.0)), _rot(q1, (1.0, 0.0, 0.0))
                tilt = math.acos(max(-1.0, min(1.0, sum(u * v for u, v in zip(x0, x1)))))
                ok = math.dist(p0, p1) <= self.th_pos and tilt <= self.th_rot
            J.GetJointEnabledAttr().Set(ok)
            self.events.append({"event": "clamp_on" if ok else "clamp_off", "joint": j})

    def _thread_on(self):
        js = [j for j in self.j_thread if not (self.servo and j in self.j_gear)]
        return bool(js) and all(bool(self._J(j).GetJointEnabledAttr().Get()) for j in js)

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

    def _reframe_thread(self, pb, qb):
        """Before the threaded joints are re-enabled on a loose screw: point the turn joint's carrier-side frame at
        the screw's CURRENT pose (the carrier may still sit where the screw last left the thread, e.g. at the seat),
        so enabling it does not yank the screw there. The gear/slide keep their own frames."""
        from pxr import Gf, UsdPhysics
        for j in self.j_thread:
            prim = self.stage.GetPrimAtPath(j)
            if not prim or not prim.IsA(UsdPhysics.RevoluteJoint):
                continue
            J = self._J(j)
            b0 = [str(x) for x in J.GetBody0Rel().GetTargets()]
            b1 = [str(x) for x in J.GetBody1Rel().GetTargets()]
            if b1 != [self.b] or not b0:
                continue
            p1 = J.GetLocalPos1Attr().Get() or Gf.Vec3f(0, 0, 0)
            r1 = J.GetLocalRot1Attr().Get() or Gf.Quatf(1, 0, 0, 0)
            q1 = (r1.GetImaginary()[0], r1.GetImaginary()[1], r1.GetImaginary()[2], r1.GetReal())
            fw_p = tuple(x + y for x, y in zip(pb, _rot(qb, tuple(p1))))
            fw_q = _qmul(qb, q1)
            p0, q0 = self._pose_of(b0[0])
            lp = _rot(_conj(q0), tuple(x - y for x, y in zip(fw_p, p0)))
            lq = _qmul(_conj(q0), fw_q)
            J.GetLocalPos0Attr().Set(Gf.Vec3f(*lp))
            J.GetLocalRot0Attr().Set(Gf.Quatf(lq[3], lq[0], lq[1], lq[2]))
            self.events.append({"event": "reframe_turn", "joint": j})
        # the slide too (fixer 1r, 2026-11-14): PhysX's rack-and-pinion holds turn angle x ratio = slide position
        # ABSOLUTELY. The turn now reads 0 here, so the slide must read 0 where the carrier is now, or the gear
        # yanks the screw (thread_len / pitch turns) or the carrier the moment the thread engages.
        for j in ((self.d.get("params") or {}).get("carrier") or {}).get("joints") or []:
            prim = self.stage.GetPrimAtPath(j)
            if not prim or not prim.IsA(UsdPhysics.PrismaticJoint):
                continue
            J = self._J(j)
            b0 = [str(x) for x in J.GetBody0Rel().GetTargets()]
            b1 = [str(x) for x in J.GetBody1Rel().GetTargets()]
            if len(b1) != 1:
                continue
            pc, qc = self._pose_of(b1[0])
            p1 = J.GetLocalPos1Attr().Get() or Gf.Vec3f(0, 0, 0)
            r1 = J.GetLocalRot1Attr().Get() or Gf.Quatf(1, 0, 0, 0)
            q1 = (r1.GetImaginary()[0], r1.GetImaginary()[1], r1.GetImaginary()[2], r1.GetReal())
            fw_p = tuple(x + y for x, y in zip(pc, _rot(qc, tuple(p1))))
            fw_q = _qmul(qc, q1)
            if b0:
                p0, q0 = self._pose_of(b0[0])
                lp = _rot(_conj(q0), tuple(x - y for x, y in zip(fw_p, p0)))
                lq = _qmul(_conj(q0), fw_q)
            else:
                lp, lq = fw_p, fw_q
            J.GetLocalPos0Attr().Set(Gf.Vec3f(*lp))
            J.GetLocalRot0Attr().Set(Gf.Quatf(lq[3], lq[0], lq[1], lq[2]))
            self.events.append({"event": "reframe_slide", "joint": j})

    def step(self, pose, t):
        self._pose_of = pose
        if getattr(self, "_t_prev", None) is not None and t > self._t_prev:
            self._dt_rt = t - self._t_prev
        self._t_prev = t
        ax, lat, tilt, (pb, qb), (pa, qa) = self._geom(pose)
        self.last = {"axial_m": round(ax, 6), "lateral_m": round(lat, 6), "tilt_deg": round(math.degrees(tilt), 3)}
        ev = None
        # fixer 1zb 2026-11-14: every screw measure is taken in the HOST's frame (bolt pose relative to body a). In the
        # world frame, shoving or twisting the part the screw holds (with the screw riding along, weld intact) read as
        # the bolt leaving its weld / turning -> spurious crack + wind-out (1ddaa g0, jolt_test.py).
        rp = _rot(_conj(qa), tuple(x - y for x, y in zip(pb, pa)))
        rq = _qmul(_conj(qa), qb)
        twist = 0.0
        if self._prev_q is not None:
            dq = _qmul(rq, _conj(self._prev_q))
            if dq[3] < 0:
                dq = tuple(-v for v in dq)
            twist = 2 * math.atan2(sum(x * y for x, y in zip(dq[:3], self.axis)), dq[3])
        self._prev_q = rq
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
                if self.j_clamp:
                    self._clamps(True, pose)
                self.weld_target = (rp, rq)
                self.seat_q = rq
                self.weld_broken = False
                self._ax_ref = None
                self.state, ev = "seated", "seat"
            elif ax >= self.t_unthread or (self.servo and abs(twist) > self.SERVO_TURN_OK):
                if ax < self.t_unthread:
                    self.last["spun_out"] = True
                self._set(self.j_thread, False)
                self._ax_ref = None
                self.state, ev, self.armed = "loose", "unthread", False
        elif self.state == "seated":
            if getattr(self, "_reweld", False):
                self._set(self.j_seated, True)
                self._reweld = False
            if self.weld_target is None:
                self.weld_target = (rp, rq)
            p0, q0 = self.weld_target
            dp = math.dist(rp, p0)
            d = abs(sum(x * y for x, y in zip(rq, q0)))
            dr = 2 * math.acos(min(1.0, d))
            self.last["weld_dp_mm"], self.last["weld_dr_deg"] = round(1e3 * dp, 3), round(math.degrees(dr), 3)
            self.last["weld_broken_evt"] = bool(self.weld_broken)
            broke = self.weld_broken or dp > self.CRACK_POS or dr > self.CRACK_ROT
            # signed turn since the weld formed, about the screw axis (+ = the tightening direction)
            if self.seat_q is None:
                self.seat_q = q0
            dqw = _qmul(rq, _conj(self.seat_q))
            if dqw[3] < 0:
                dqw = tuple(-v for v in dqw)
            turned_raw = 2 * math.atan2(sum(x * y for x, y in zip(dqw[:3], self.axis)), dqw[3])
            turned = turned_raw * (self.tight_sign or 0.0)
            loosening = self.tight_sign is None or turned < -self.CRACK_TURN
            if broke and not loosening:
                # broken by over-TIGHTENING: a seated screw does not loosen that way -> re-weld where it is
                self._reframe_weld(pb, qb, pa, qa)
                self._set(self.j_seated, False)   # re-enabled next step, so PhysX re-creates the joint
                self._reweld = True
                self.weld_target, self.weld_broken, broke = (rp, rq), False, False
                self.rewelds += 1
                if self.on_form:  # the weld is whole again: clear the evaluator's broken-joint record
                    for j in self.j_seated:
                        self.on_form(j)
                if self.rewelds <= 3:
                    self.events.append({"t": round(t, 4), "event": "reweld_overtighten", **self.last})
            if broke:  # PhysX broke the weld at its breakTorque in the loosening direction (crack)
                self._set(self.j_seated, False)
                if self.j_clamp:
                    self._clamps(False)
                if not self._thread_on():   # the thread was off (the screw started seated): engage it from here
                    self._reframe_thread(pb, qb)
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
            # inside the entry window but below the unthread travel (else it would unthread on the next step), or
            # crossed the window in one step while on the axis (a fast drop)
            prev_ax, self._prev_ax = getattr(self, "_prev_ax", None), ax
            in_win = abs(ax - self.tl) <= self.th_entry and ax < self.t_unthread - 2e-4
            crossed = prev_ax is not None and prev_ax >= self.t_unthread and ax <= self.tl - self.th_entry
            if (self.armed and lat <= self.th_pos and tilt <= self.th_rot and (in_win or crossed)):
                self._reframe_thread(pb, qb)
                self._set(self.j_thread, True)
                self.state, ev = "threaded", "thread"
        if self.servo and self._servo_on:
            self._servo_step(pose, twist)
        if ev:
            self.events.append({"t": round(t, 4), "event": ev, **self.last})
            if self.on_form and ev in ("seat", "thread"):
                for j in (self.j_seated if ev == "seat" else self.j_thread):
                    self.on_form(j)


class _Stick:
    """An rss stick (a label / liner / tape: a deformable's nodes bonded to a rigid body), run per bond.

    The exporter writes the as-built bonds as ONE ``OmniPhysicsVtxXformAttachment`` (``params.attachments[0]``:
    vertex indices of the sheet + their anchor places in the body's frame). RoboSimStudio's model is per bond: a
    spring of ``hold`` N/m that lets go at ``break_force`` N. Here, as there:

    * the attachment is made compliant (``omniphysics:stiffness``, set at load) so a pull stretches the bonds; a bond
      whose vertex has left its anchor by more than the release tolerance PEELS: its row is dropped from the
      attachment. Tolerance = ``break_force / hold`` (the stretch at which RoboSimStudio's bond lets go) at ``hold``
      N/m; when that is below PhysX's rest noise (``PEEL_FLOOR_M``) the tolerance is the floor and the stiffness
      ``break_force / floor``, so a bond still lets go at RoboSimStudio's ``break_force``;
      As the attachment is stiff, the peel FRONT is the sheet beside a bond: a bond also lets go when an as-built
      bond one mesh edge away has let go and lifted more than ``reach_m`` off its anchor;
    * no bond left -> ``attachmentEnabled`` False -> the free state (``peeled``); ``stuck`` while any bond holds;
    * RE-STICK (descriptor ``params.restick``, as RoboSimStudio's ``restick=True``, or ``RSS_STICK_RESTICK=1`` to
      force it for a test): a let-go bond re-forms once its vertex, having been ``release_pos_tol`` off its anchor,
      is laid back within ``pos_tol`` of it.  A restick stick built peeled (no as-built bond) bonds any node pressed
      within ``pos_tol`` of the body's collision surface, at the nearest surface point.
    State is measurable: ``attachmentEnabled`` (what doab_eval reads), and ``report()`` gives the bond count.
    """

    PEEL_FLOOR_M = 0.0005

    def __init__(self, stage, d):
        import os
        import numpy as np
        from pxr import Gf, Sdf
        self.np, self.Gf, self.Sdf = np, Gf, Sdf
        self.stage, self.name = stage, d.get("name")
        params = d.get("params") or {}
        br = d.get("break") or {}
        trig = next(iter((d.get("triggers") or {}).values()), {}) or {}
        self.joined_state = br.get("from_state") or "stuck"
        self.free_state = br.get("to_state") or next((s for s in (d.get("states") or {}) if s != self.joined_state), "peeled")
        self.sheet, self.body = (d.get("bodies") or [None, None])[:2]
        atts = params.get("attachments") or []
        att = atts[0] if atts and isinstance(atts[0], str) else (atts[0].get("path") if atts and isinstance(atts[0], dict) else None)
        self.hold = float(params.get("hold_n_per_m") or 0.0)
        self.brk = br.get("force")
        self.reach = float(params.get("reach_m") or 0.002)
        self.restick = bool(params.get("restick")) or os.environ.get("RSS_STICK_RESTICK") == "1"
        # rss.tape (exporter _tape_stick): RoboSimStudio's opening law -- a bond lets go once the sheet has lifted off
        # the face by more than break_opening ALONG THE FACE NORMAL (shear never breaks one), each bond on its own
        nl = params.get("opening_normal_local") if params.get("peel_law") == "opening" else None
        self.opening_n = np.asarray(nl, float) if nl is not None else None
        self.peel_tol = max(float(self.brk) / self.hold if (self.brk and self.hold) else 2 * self.reach, self.PEEL_FLOOR_M)
        self.pos_tol = float(trig.get("pos_tol_m") or 0.001)
        self.release = float(trig.get("release_pos_tol_m") or 2 * self.reach)
        self.events, self.last = [], {}
        scope = "/root/Mechanisms/" + str(self.name)
        if att is None:
            att = scope + "/bonds"
        self.att_path = att
        prim = stage.GetPrimAtPath(att)
        if prim:
            self.att = prim
            self.vtx = np.asarray(prim.GetAttribute("omniphysics:vtxIndicesSrc0").Get() or [], int)
            self.local = np.asarray(prim.GetAttribute("omniphysics:localPositionsSrc1").Get() or [], float).reshape(-1, 3)
            on = prim.GetAttribute("omniphysics:attachmentEnabled").Get()
            self.alive = np.full(len(self.vtx), bool(on) if on is not None else True)
            src0 = prim.GetRelationship("omniphysics:src0").GetTargets()
            if src0:
                self.sheet = str(src0[0])
        else:
            # restick stick built peeled: no attachment yet; made on the first bond, before PhysX parses the stage
            self.att = stage.DefinePrim(att, "OmniPhysicsVtxXformAttachment")
            self.att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(self.sheet)])
            self.att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path(self.body)])
            self.att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([])
            self.att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([])
            self.att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(False)
            if _host_filter_scheme(stage) and _rigid(stage, self.body) and not _rigid(stage, self.sheet) \
                    and not _pair_filtered(stage, self.sheet, self.body):  # a pair filtered already is not ours to switch
                self.att.SetCustomDataByKey("rss:host_filter", str(self.body))
            if os.environ.get("RSS_STICK_SPLIT", "1") != "0":
                self.att.SetTypeName("")  # state carrier only: each pressed bond becomes its own attachment (_bond_prim)
            self.vtx, self.local, self.alive = np.zeros(0, int), np.zeros((0, 3)), np.zeros(0, bool)
            self.events.append({"event": "attachment_created", "path": att})
        self.as_built = int(self.alive.sum())
        # Compliant bonds (each row one bond): RoboSimStudio's `hold` N/m, unless its break stretch
        # (break_force / hold) is below what PhysX resolves (PEEL_FLOOR_M, its rest noise): then the bond keeps its
        # STRENGTH (lets go at break_force) and is made softer, break_force / PEEL_FLOOR_M N/m, so the stretch at
        # which it lets go is measurable. No break_force: `hold`, and the tolerance is the floor.
        self.k = self.hold
        if self.brk and self.hold and float(self.brk) / self.hold < self.PEEL_FLOOR_M:
            self.k = float(self.brk) / self.PEEL_FLOOR_M
        if self.k > 0:
            st = self.att.GetAttribute("omniphysics:stiffness")
            if not st or not st.IsValid():
                st = self.att.CreateAttribute("omniphysics:stiffness", Sdf.ValueTypeNames.Float)
            st.Set(float(self.k))
        self._split_mode = os.environ.get("RSS_STICK_SPLIT", "1") != "0"
        self._split_on = []
        self._split = self._split_bonds() if (len(self.vtx) and self._split_mode) else []
        self.armed = np.zeros(len(self.vtx), bool)
        self.fresh = np.zeros(len(self.vtx), bool)
        self._nbr = self._neighbours()
        self._surf = None  # body-frame collision triangles (restick with no as-built bond)
        self._pts_prim = stage.GetPrimAtPath(self.sheet)
        self._fem = None
        if self.opening_n is not None and self.brk:
            try:
                self._fem = self._fem_setup()
            except Exception as exc:  # noqa: BLE001
                self.events.append({"event": "pull_model_unavailable", "error": f"{type(exc).__name__}: {exc}"})

    def _split_bonds(self):
        """One attachment prim per as-built bond (2026-11-15). PhysX 110.4 reads an attachment's vertex list once, at
        parse: rewriting ``vtxIndicesSrc0`` during the run does NOT free the dropped vertices (3696 film_1: bonds dropped
        from the list stayed on their anchors, the film tore between them and the grip), while ``attachmentEnabled`` is
        honoured live. So each bond is its own attachment (same sheet, body, anchor, stiffness) and a bond lets go /
        re-forms by toggling its own ``attachmentEnabled``. The exported attachment stays at its path as the state carrier
        (``attachmentEnabled`` = any bond holds, what doab_eval / level1 read) but is no longer a physics attachment
        (typeless), so it does not hold the vertices twice. Made before PhysX parses the stage."""
        orig = self.att
        tname = orig.GetTypeName()
        self._tmpl = (str(tname), {r: orig.GetRelationship(r).GetTargets() for r in ("omniphysics:src0", "omniphysics:src1")},
                      [(an.GetName(), an.GetTypeName(), an.Get()) for an in orig.GetAttributes()
                       if an.GetName().startswith("omniphysics:") and an.Get() is not None
                       and an.GetName() not in ("omniphysics:vtxIndicesSrc0", "omniphysics:localPositionsSrc1", "omniphysics:attachmentEnabled")])
        out = [self._bond_prim(k) for k in range(len(self.vtx))]
        orig.SetTypeName("")
        orig.GetAttribute("omniphysics:attachmentEnabled").Set(bool(self.alive.any()))
        self._split_on = [bool(x) for x in self.alive]
        self.events.append({"event": "bonds_split", "prims": len(out), "type": str(tname)})
        return out

    def _bond_prim(self, k):
        """Attachment prim of bond row k (one vertex), enabled = alive[k]. Also used mid-run for a bond pressed on a
        stick built peeled (a new attachment prim is honoured by PhysX mid-run; a rewritten vertex list is not)."""
        Sdf = self.Sdf
        if getattr(self, "_tmpl", None) is None:  # built peeled: copy the runtime-made carrier (typeless) as an attachment
            a0 = self.att
            self._tmpl = ("OmniPhysicsVtxXformAttachment", {r: a0.GetRelationship(r).GetTargets() for r in ("omniphysics:src0", "omniphysics:src1")},
                          [(an.GetName(), an.GetTypeName(), an.Get()) for an in a0.GetAttributes()
                           if an.GetName().startswith("omniphysics:") and an.Get() is not None
                           and an.GetName() not in ("omniphysics:vtxIndicesSrc0", "omniphysics:localPositionsSrc1", "omniphysics:attachmentEnabled")])
        tname, rels, extra = self._tmpl
        path = self.att.GetPath()
        b = self.stage.DefinePrim(path.GetParentPath().AppendChild(f"{path.name}_bond{k:04d}"), tname)
        for r, tg in rels.items():
            b.CreateRelationship(r).SetTargets(tg)
        for n_, t_, v_ in extra:
            b.CreateAttribute(n_, t_).Set(v_)
        b.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(self.vtx[k])])
        b.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([self.Gf.Vec3f(*map(float, self.local[k]))])
        b.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(bool(self.alive[k]))
        return b

    def _neighbours(self):
        """For each bond row: the rows of the as-built bonds one mesh edge away (the sheet beside it)."""
        np = self.np
        prim = self.stage.GetPrimAtPath(self.sheet)
        try:
            counts = prim.GetAttribute("faceVertexCounts").Get(); idx = prim.GetAttribute("faceVertexIndices").Get()
        except Exception:  # noqa: BLE001
            return [np.zeros(0, int)] * len(self.vtx)
        if counts is None or idx is None:
            return [np.zeros(0, int)] * len(self.vtx)
        row_of = {int(v): k for k, v in enumerate(self.vtx)}
        nb = [set() for _ in self.vtx]
        o = 0
        for n in counts:
            f = [int(x) for x in idx[o:o + n]]; o += n
            for i in range(n):
                a, b = f[i], f[(i + 1) % n]
                if a in row_of and b in row_of:
                    nb[row_of[a]].add(row_of[b]); nb[row_of[b]].add(row_of[a])
        return [np.asarray(sorted(x), int) for x in nb]

    @property
    def state(self):
        return self.joined_state if bool(self.alive.any()) else self.free_state

    def _fem_setup(self):
        """The film's own elastic pull on each bonded node (tape). PhysX 110.4 holds a vertex attachment HARD (it ignores
        omniphysics:stiffness: a 0.1 kg sheet on 25 bonds at 1 N/m sags 0.0 mm, fx7c rt/attstiff.py), so a bond never
        stretches and its load cannot be read from its own lift. The load is the force the film around the node exerts
        on it: the membrane (PhysX's own law: co-rotational linear, 3D Lame; the sheet's exported youngsModulus / poissonsRatio /
        surfaceThickness) forces of the triangles at the node, from their stretch against the rest shape."""
        from pxr import UsdGeom, UsdShade
        np = self.np
        prim = self._pts_prim
        mat = UsdShade.MaterialBindingAPI(prim).GetDirectBinding("physics").GetMaterial()
        mp = mat.GetPrim() if mat else None
        get = lambda k: (mp.GetAttribute("omniphysics:" + k).Get() if mp and mp.GetAttribute("omniphysics:" + k) else None)
        E, nu, h = get("youngsModulus"), get("poissonsRatio"), get("surfaceThickness")
        if not (E and h):
            raise ValueError("sheet has no physics material youngsModulus/surfaceThickness")
        nu = float(nu or 0.0); E = float(E); h = float(h)
        # PhysX 110.4's surface (triangle) membrane uses the 3D Lame lambda, not the plane-stress one, and a co-rotational
        # linear stress (fx7c rt/cal/loadcal4.py: bond-load sum vs a hung known mass is 0.89/0.93/1.05 of it at nu 0.3/0/0.45
        # with this law; the plane-stress law reads 0.74/0.93/0.41).
        mu = E / (2.0 * (1.0 + nu)); lam = E * nu / ((1.0 + nu) * (1.0 - 2.0 * nu))
        rp = prim.GetAttribute("omniphysics:restShapePoints").Get()
        rt = prim.GetAttribute("omniphysics:restTriVtxIndices").Get()
        if rp is not None and rt is not None and len(rt):
            P0 = np.asarray(rp, float).reshape(-1, 3); T = np.asarray(rt, int).reshape(-1, 3)
        else:
            P0 = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
            counts = prim.GetAttribute("faceVertexCounts").Get(); idx = prim.GetAttribute("faceVertexIndices").Get()
            T, o = [], 0
            for n in counts:
                f = [int(x) for x in idx[o:o + n]]; o += n
                T += [(f[0], f[k], f[k + 1]) for k in range(1, n - 1)]
            T = np.asarray(T, int).reshape(-1, 3)
        m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        L = np.array([[m[i][j] for j in range(3)] for i in range(3)])
        P0 = P0 @ L  # rest shape at the sheet's world scale (rotation does not change lengths)
        row = np.full(max(int(T.max()) + 1, int(self.vtx.max()) + 1 if len(self.vtx) else 0), -1, int)
        row[self.vtx] = np.arange(len(self.vtx))
        T = T[(row[T] >= 0).any(1)]
        e1, e2 = P0[T[:, 1]] - P0[T[:, 0]], P0[T[:, 2]] - P0[T[:, 0]]
        n = np.cross(e1, e2); A = 0.5 * np.linalg.norm(n, axis=1)
        keep = A > 1e-14; T, e1, e2, A = T[keep], e1[keep], e2[keep], A[keep]
        u = e1 / np.linalg.norm(e1, axis=1)[:, None]; w = np.cross(n[keep] / (2 * A)[:, None], u)
        Dm = np.stack([np.stack([(e1 * u).sum(1), (e2 * u).sum(1)], 1), np.stack([(e1 * w).sum(1), (e2 * w).sum(1)], 1)], 1)
        return {"T": T, "Dm_inv": np.linalg.inv(Dm), "W": A * h, "mu": mu, "lam": lam, "row": row, "E": E, "nu": nu, "h": h}

    def _pull(self, X):
        """(n_bonds, 3) the film's elastic force on each bonded node, world frame [N]."""
        np = self.np
        f = self._fem; T, Di = f["T"], f["Dm_inv"]
        Ds = np.stack([X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]], 2)  # (m,3,2)
        F = Ds @ Di
        U, sv, Vt = np.linalg.svd(F, full_matrices=False)  # co-rotational: F = R Sy, R = U Vt, Sy = V diag(sv) Vt
        R = U @ Vt
        eps = np.transpose(Vt, (0, 2, 1)) @ (sv[:, :, None] * Vt) - np.eye(2)
        S = 2 * f["mu"] * eps + f["lam"] * np.trace(eps, axis1=1, axis2=2)[:, None, None] * np.eye(2)
        H = -f["W"][:, None, None] * (R @ S @ np.transpose(Di, (0, 2, 1)))  # forces on vertices 1, 2
        fv = np.stack([-(H[:, :, 0] + H[:, :, 1]), H[:, :, 0], H[:, :, 1]], 1)  # (m,3 verts,3)
        out = np.zeros((len(self.vtx), 3))
        r = f["row"][T]
        for k in range(3):
            ok = r[:, k] >= 0
            np.add.at(out, r[ok, k], fv[ok, k])
        return out

    def _points(self):
        from pxr import UsdGeom
        np = self.np
        pts = self._pts_prim.GetAttribute("points").Get()
        a = np.asarray(pts, float).reshape(-1, 3)
        m = UsdGeom.Xformable(self._pts_prim).ComputeLocalToWorldTransform(0)
        M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
        return a @ M[:3, :3] + M[3, :3]

    def _write(self):
        if self._split_mode and (self._split or len(self.alive)):
            while len(self._split) < len(self.alive):  # bonds pressed on a stick built peeled
                k = len(self._split); self._split.append(self._bond_prim(k)); self._split_on.append(bool(self.alive[k]))
            for k, b in enumerate(self._split):
                on = bool(self.alive[k])
                if on != self._split_on[k]:
                    b.GetAttribute("omniphysics:attachmentEnabled").Set(on); self._split_on[k] = on
            self.att.GetAttribute("omniphysics:attachmentEnabled").Set(bool(self.alive.any()))
            return
        rows = self.np.flatnonzero(self.alive)
        self.att.GetAttribute("omniphysics:vtxIndicesSrc0").Set([int(self.vtx[k]) for k in rows])
        self.att.GetAttribute("omniphysics:localPositionsSrc1").Set([self.Gf.Vec3f(*map(float, self.local[k])) for k in rows])
        self.att.GetAttribute("omniphysics:attachmentEnabled").Set(bool(len(rows)))

    def _surface(self):
        """The body's collision triangles in its frame (Mesh prims; Cube as 12 triangles)."""
        if self._surf is not None:
            return self._surf
        from pxr import Usd, UsdGeom, UsdPhysics
        np = self.np
        body = self.stage.GetPrimAtPath(self.body)
        Mb = UsdGeom.Xformable(body).ComputeLocalToWorldTransform(0).GetInverse()
        tris, ros = [], []
        for c in Usd.PrimRange(body):
            if not c.HasAPI(UsdPhysics.CollisionAPI):
                continue
            n0 = len(tris)
            M = UsdGeom.Xformable(c).ComputeLocalToWorldTransform(0) * Mb
            T = np.array([[M[i][j] for j in range(4)] for i in range(4)])
            if c.IsA(UsdGeom.Mesh):
                mesh = UsdGeom.Mesh(c)
                P = np.asarray(mesh.GetPointsAttr().Get(), float)
                counts = mesh.GetFaceVertexCountsAttr().Get(); idx = mesh.GetFaceVertexIndicesAttr().Get()
                o = 0
                for n in counts:
                    f = idx[o:o + n]; o += n
                    for k in range(1, n - 1):
                        tris.append([P[f[0]], P[f[k]], P[f[k + 1]]] @ T[:3, :3] + T[3, :3])
            elif c.IsA(UsdGeom.Cube):
                h = float(UsdGeom.Cube(c).GetSizeAttr().Get() or 2.0) / 2
                V = np.array([[x, y, z] for x in (-h, h) for y in (-h, h) for z in (-h, h)])
                for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
                    for k in (1, 2):
                        tris.append(V[[f[0], f[k], f[k + 1]]] @ T[:3, :3] + T[3, :3])
            ros += [self._rest_offset(c)] * (len(tris) - n0)
        self._surf = np.asarray(tris, float).reshape(-1, 3, 3)
        self._surf_ro = np.asarray(ros, float)
        return self._surf

    @staticmethod
    def _rest_offset(prim):
        """A collider's (or the sheet's) authored physxCollision:restOffset [m]; 0 when unauthored or auto (<0)."""
        try:
            v = prim.GetAttribute("physxCollision:restOffset").Get() if prim else None
            v = float(v) if v is not None else 0.0
            return v if 0.0 < v < 1.0 else 0.0
        except Exception:  # noqa: BLE001
            return 0.0

    def _sheet_rest_offset(self):
        if getattr(self, "_ro_sheet", None) is None:
            self._ro_sheet = self._rest_offset(self.stage.GetPrimAtPath(self.sheet))
        return self._ro_sheet

    def _closest(self, p, net=False):
        """Nearest point on the body's surface to body-frame points p (n,3) -> (q, dist).
        net=True: dist net of the pair's contact rest offsets (sheet restOffset + that collider's restOffset): a node
        resting in contact on the body sits that far off its surface, and is pressed on it (l2a DECISION (a), 11-15)."""
        np = self.np
        T = self._surface()
        if not len(T):
            return p, np.full(len(p), np.inf)
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        best_q, best_d = None, None
        for chunk in range(0, len(p), 64):
            P = p[chunk:chunk + 64, None, :]
            ab, ac, ap = b - a, c - a, P - a
            d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
            n = np.cross(ab, ac); nn = (n * n).sum(-1) + 1e-30
            # barycentric projection, clamped to the triangle by its edges (adequate for convex pieces)
            v = ((ac * ac).sum(-1) * d1 - (ab * ac).sum(-1) * d2) / nn
            w = ((ab * ab).sum(-1) * d2 - (ab * ac).sum(-1) * d1) / nn
            v, w = np.clip(v, 0, 1), np.clip(w, 0, 1)
            s = np.maximum(v + w, 1.0); v, w = v / s, w / s
            Q = a + v[..., None] * ab + w[..., None] * ac
            D = np.linalg.norm(P - Q, axis=-1)
            k = D.argmin(1)
            q, dd = Q[np.arange(len(k)), k], D[np.arange(len(k)), k]
            if net:
                ro = getattr(self, "_surf_ro", None)
                gap = self._sheet_rest_offset() + (ro[k] if ro is not None and len(ro) == len(T) else 0.0)
                dd = np.maximum(dd - gap, 0.0)
            best_q = q if best_q is None else np.vstack([best_q, q]); best_d = dd if best_d is None else np.concatenate([best_d, dd])
        return best_q, best_d

    def step(self, pose, t):
        np = self.np
        try:
            X = self._points()
        except Exception as exc:  # noqa: BLE001
            self.last = {"error": f"{type(exc).__name__}: {exc}"}
            return False
        pb, qb = pose(self.body)
        R = np.array(_rot_mat(qb))
        changed = False
        if len(self.vtx):
            anchors = np.asarray(pb) + self.local @ R.T
            s = np.linalg.norm(X[self.vtx] - anchors, axis=1)
            if self.opening_n is not None:  # tape: the lift along the face normal, per bond; no peel front
                s = np.maximum((X[self.vtx] - anchors) @ (R @ self.opening_n), 0.0)
            # a bond lets go when it is pulled off its anchor (s > peel_tol), or when the sheet beside it -- an
            # as-built bond one edge away that has let go -- has lifted off its own anchor by more than `reach`
            # (RoboSimStudio's "how far off the surface a node may lie and still be stuck"): the peel front. A PhysX
            # attachment is stiff, so past the first bonds the pull shows in the sheet beside a bond, not in it.
            lifted = (~self.alive) & (s > self.reach)
            front = np.array([bool(len(nb) and lifted[nb].any()) for nb in self._nbr], bool) if len(self._nbr) == len(s) else np.zeros(len(s), bool)
            if self.opening_n is not None:
                front[:] = False
            # a bond re-formed by a re-lay is not peeled by the front until the sheet beside it is laid back too
            self.fresh &= front
            peel = self.alive & ((s > self.peel_tol) | (front & ~self.fresh))
            pull_n = None
            if self._fem is not None:
                # tape: a bond lets go when the film pulls it off the face (along the face normal) harder than its
                # break_force -- RoboSimStudio's opening law (hold x opening > break_force) with the bond held hard;
                # the row next to freed film carries the pull, so the peel runs as a front. Shear never breaks one.
                pull_n = self._pull(X) @ (R @ self.opening_n)
                peel |= self.alive & (pull_n > float(self.brk))
            if peel.any():
                self.alive &= ~peel
                self.armed |= peel & (s > self.release)
                changed = True
                self.events.append({"t": round(t, 4), "event": "peel", "bonds": int(peel.sum()), "left": int(self.alive.sum()),
                                    "max_stretch_m": round(float(s[peel].max()), 5)})
            if self.restick:
                free = ~self.alive
                self.armed |= free & (s > self.release)
                lay = free & self.armed & (s < self.pos_tol)
                if lay.any():
                    self.alive |= lay; self.armed &= ~lay; self.fresh |= lay
                    changed = True
                    self.events.append({"t": round(t, 4), "event": "restick", "bonds": int(lay.sum()), "now": int(self.alive.sum())})
            self.last = {"bonds": int(self.alive.sum()), "as_built": self.as_built, "max_stretch_alive_m":
                         round(float(s[self.alive].max()), 6) if self.alive.any() else None,
                         "let_go_lift_m": [round(float(x), 4) for x in np.percentile(s[~self.alive], [50, 90, 100])] if (~self.alive).any() else None,
                         "max_pull_alive_n": (round(float(pull_n[self.alive].max()), 5) if pull_n is not None and self.alive.any() else None),
                         "front_bonds": int((self.alive & np.array([bool(len(nb) and (~self.alive)[nb].any()) for nb in self._nbr], bool)).sum()) if len(self._nbr) == len(s) else None}
        if self.restick and not getattr(self, "_built_from_surface", False) and self.as_built == 0:
            # built peeled: bond nodes pressed onto the body (within pos_tol of its surface), after release
            Xb = (X - np.asarray(pb)) @ R
            q, dist = self._closest(Xb, net=True)
            if not hasattr(self, "_node_armed"):
                self._node_armed = dist > self.release
            self._node_armed |= dist > self.release
            lay = self._node_armed & (dist < self.pos_tol)
            if len(self.vtx):
                lay[np.asarray(self.vtx, int)] = False  # already bonded (alive or let go: re-forms via the lay-back law)
            if lay.any():
                idx = np.flatnonzero(lay)
                self.vtx = np.concatenate([self.vtx, idx]).astype(int)
                # anchor where the node rests in contact: its surface point plus the pair's rest gap along the node's side
                # of the surface (a node pressed from 0.5 mm off would otherwise be held 0.5 mm off, and pulled there)
                raw = np.linalg.norm(Xb[idx] - q[idx], axis=1)
                side = (Xb[idx] - q[idx]) / np.maximum(raw, 1e-12)[:, None]
                ro = getattr(self, "_surf_ro", None)
                gap = self._sheet_rest_offset() + (float(np.max(ro)) if ro is not None and len(ro) else 0.0)
                anchor = q[idx] + side * np.minimum(raw, gap)[:, None]
                self.local = np.vstack([self.local, anchor]) if len(self.local) else anchor
                self.alive = np.concatenate([self.alive, np.ones(len(idx), bool)])
                self.armed = np.concatenate([self.armed, np.zeros(len(idx), bool)])
                self.fresh = np.concatenate([self.fresh, np.zeros(len(idx), bool)])
                self._nbr = [np.zeros(0, int)] * len(self.vtx)
                self._node_armed[idx] = False
                changed = True
                if self.opening_n is not None and self.brk:  # the film's pull on the new bonds (load law covers pressed bonds too)
                    try:
                        self._fem = self._fem_setup()
                    except Exception as exc:  # noqa: BLE001
                        self._fem = None
                        self.events.append({"event": "pull_model_unavailable", "error": f"{type(exc).__name__}: {exc}"})
                self.events.append({"t": round(t, 4), "event": "restick_pressed", "bonds": int(len(idx))})
            self.last = {**(self.last or {}), "bonds": int(self.alive.sum()), "as_built": 0, "nearest_surface_m": round(float(dist.min()), 5)}
        if changed:
            self._write()
        return changed

    def report(self):
        return {"type": "stick", "state": self.state, "bonds": int(self.alive.sum()), "as_built": self.as_built,
                "peel_tol_m": self.peel_tol, "restick": self.restick, "pos_tol_m": self.pos_tol,
                "release_pos_tol_m": self.release, "hold_n_per_m": self.hold, "stiffness_n_per_m": self.k,
                "break_force_n": self.brk, "events": self.events[-50:], **self.last}



class _SoftJoin(_Stick):
    """An rss join / snap / plug with a SOFT part (``params.soft``: a deformable with no body, ``soft.side``), as
    RoboSimStudio's ``_step_soft``: a patch of the film's nodes held on the rigid part's body by ONE attachment
    (``soft.attachment``: vertex indices + anchors in the body's frame). Its pull is the patch nodes' pulls summed,
    less any push into the body's surface along each node's surface normal; its twist their moment about the patch's
    centre; past ``break_force`` / ``break_torque`` the patch lets go (``attachmentEnabled`` False, the free state).
    PhysX holds a vertex attachment hard (stiffness ignored, fx7c rt/attstiff.py), so a node's pull is read as the
    film's own membrane force on it (``_Stick._fem_setup`` / ``_pull``, validated against known loads, rt/cal).
    A snap's / plug's patch, after first coming ``release_pos_tol`` off its places, re-forms when brought back (its
    centre within ``pos_tol``; a plug with an insert axis: lined up on it, at most ``pos_tol`` short of home along
    it), pinned from where it stands and drawn home over ZIP_IN; it does not let go while drawn in nor for ZIP_SETTLE."""

    ZIP_IN, ZIP_SETTLE = 0.2, 1.5

    def __init__(self, stage, d):
        import numpy as np
        from pxr import Gf, Sdf
        self.np, self.Gf, self.Sdf = np, Gf, Sdf
        self.stage, self.name, self.typ = stage, d.get("name"), d.get("type")
        params = d.get("params") or {}
        soft = params.get("soft") or {}
        br = d.get("break") or {}
        trig = next(iter((d.get("triggers") or {}).values()), {}) or {}
        self.joined_state = br.get("from_state") or trig.get("to_state") or "joined"
        self.free_state = br.get("to_state") or trig.get("from_state") or "broken"
        bodies = d.get("bodies") or [None, None]
        self.sheet = soft.get("path")
        self.body = bodies[0] if soft.get("side") == "b" else bodies[1]
        self.brk = br.get("force"); self.brk_t = br.get("torque")
        self.has_trigger = bool(trig) and self.typ in ("snap", "plug")
        self.pos_tol = float(trig.get("pos_tol_m") or 0.001)
        self.rot_tol = float(trig.get("rot_tol_rad") or 0.05)
        self.release = float(trig.get("release_pos_tol_m") or 2 * self.pos_tol)
        ax = params.get("insert_axis") if self.typ == "plug" else None
        self.axis = np.asarray(ax, float) / max(np.linalg.norm(ax), 1e-12) if ax is not None else None
        self.att = stage.GetPrimAtPath(soft.get("attachment"))
        if not self.att:
            raise ValueError(f"soft attachment {soft.get('attachment')!r} not in the stage")
        self.vtx = np.asarray(self.att.GetAttribute("omniphysics:vtxIndicesSrc0").Get() or [], int)
        self.local = np.asarray(self.att.GetAttribute("omniphysics:localPositionsSrc1").Get() or [], float).reshape(-1, 3)
        on = self.att.GetAttribute("omniphysics:attachmentEnabled").Get()
        self.joined = bool(on) if on is not None else True
        self.alive = np.full(len(self.vtx), self.joined)
        self.armed = not self.joined
        self.zip, self.zip_from = self.ZIP_SETTLE, None
        self.events, self.last, self.breaks, self.snaps = [], {}, 0, 0
        self._carrier, self._live, self._nprim, self._zip_k = self.att, None, 0, 0
        if len(self.vtx):
            self._live = self._phys_prim(self.local, self.joined)
            self.att.SetTypeName("")  # state carrier only (what doab_eval / level1 read); physics on self._live
        self.peak_force = self.peak_torque = 0.0
        self._pts_prim = stage.GetPrimAtPath(self.sheet)
        self._surf = None
        self._held = self.local.copy()
        self._fem = None
        try:
            self._fem = self._fem_setup()
        except Exception as exc:  # noqa: BLE001
            self.events.append({"event": "pull_model_unavailable", "error": f"{type(exc).__name__}: {exc}"})
        # each held node's outward surface normal (body frame) at its anchor; zero for a node off the surface
        self.normal = np.zeros_like(self.local)
        try:
            T = self._surface()
            if len(T) and len(self.local):
                q, dist = self._closest(self.local)
                c = T.reshape(-1, 3).mean(0)
                for i, p in enumerate(self.local):
                    if dist[i] > 2 * self.pos_tol:
                        continue
                    a, b, cc = T[:, 0], T[:, 1], T[:, 2]
                    ctr = (a + b + cc) / 3.0
                    k = int(np.argmin(np.linalg.norm(ctr - q[i], axis=1)))
                    n = np.cross(T[k, 1] - T[k, 0], T[k, 2] - T[k, 0]); n /= max(np.linalg.norm(n), 1e-12)
                    if np.dot(n, q[i] - c) < 0:
                        n = -n
                    self.normal[i] = n
        except Exception as exc:  # noqa: BLE001
            self.events.append({"event": "normals_unavailable", "error": f"{type(exc).__name__}: {exc}"})

    @property
    def state(self):
        return self.joined_state if self.joined else self.free_state

    ZIP_STAGES = 8

    def _phys_prim(self, held, on):
        """A physics attachment prim (same type, sheet, body, stiffness as the exported one) holding the patch nodes at
        ``held`` (body frame). PhysX 110.4 reads an attachment's anchors once, at parse: rewriting ``localPositionsSrc1``
        mid-run is ignored (019ff06f plug rig: the node stayed 2.4 mm out while the rewritten anchor read 0), but a prim
        made mid-run is parsed and ``attachmentEnabled`` is live. So the zip-in is ZIP_STAGES prims along the draw-in path,
        each enabled as the previous one is disabled. Before the first stage the exported prim's type, rels and attrs
        are copied (it then stays as the typeless state carrier)."""
        from pxr import Sdf
        if not hasattr(self, "_proto"):
            orig = self.att
            self._proto = (orig.GetTypeName(),
                           {r: orig.GetRelationship(r).GetTargets() for r in ("omniphysics:src0", "omniphysics:src1")},
                           [(an.GetName(), an.GetTypeName(), an.Get()) for an in orig.GetAttributes()
                            if an.GetName().startswith("omniphysics:") and an.Get() is not None
                            and an.GetName() not in ("omniphysics:localPositionsSrc1", "omniphysics:attachmentEnabled")])
        tname, rels, extra = self._proto
        path = self.att.GetPath()
        b = self.stage.DefinePrim(path.GetParentPath().AppendChild(f"{path.name}_live{self._nprim:04d}"), tname)
        self._nprim += 1
        for r, tg in rels.items():
            b.CreateRelationship(r).SetTargets(tg)
        for n_, t_, v_ in extra:
            b.CreateAttribute(n_, t_).Set(v_)
        b.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set([self.Gf.Vec3f(*map(float, p)) for p in held])
        b.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(bool(on))
        return b

    def _enable(self, on):
        if self._live is not None:
            self._live.GetAttribute("omniphysics:attachmentEnabled").Set(bool(on))
        self._carrier.GetAttribute("omniphysics:attachmentEnabled").Set(bool(on))

    def _set_held(self, held, stage=None):
        """Hold the patch at ``held``: a new physics prim there (old one off). ``stage`` = zip stage index; a call with
        the same stage as the last is a no-op (the zip advances in ZIP_STAGES steps)."""
        if stage is not None and stage == self._zip_k and self._live is not None and stage > 0:
            return
        self._held = held
        old = self._live
        self._live = self._phys_prim(held, True)
        if old is not None:
            old.GetAttribute("omniphysics:attachmentEnabled").Set(False)
        self._carrier.GetAttribute("omniphysics:attachmentEnabled").Set(True)
        if stage is not None:
            self._zip_k = stage

    def step(self, pose, t, dt=None):
        import os
        np = self.np
        try:
            X = self._points()
        except Exception as exc:  # noqa: BLE001
            self.last = {"error": f"{type(exc).__name__}: {exc}"}
            return False
        pb, qb = pose(self.body)
        R = np.array(_rot_mat(qb))
        world = X[self.vtx]
        local = (world - np.asarray(pb)) @ R
        gap = float(np.linalg.norm(local.mean(0) - self.local.mean(0))) if len(local) else 0.0
        dt = dt if dt is not None else (t - getattr(self, "_t_prev", t))
        self._t_prev = t
        if self.joined:
            zipping = self.zip < self.ZIP_SETTLE
            if zipping:
                self.zip = min(self.ZIP_SETTLE, self.zip + max(dt, 0.0) / self.ZIP_IN)
                if self.zip_from is not None:
                    z = min(1.0, self.zip); k = int(np.ceil(z * self.ZIP_STAGES - 1e-9))
                    zq = k / self.ZIP_STAGES; f = zq * zq * (3.0 - 2.0 * zq)
                    self._set_held((1.0 - f) * self.zip_from + f * self.local, stage=k)
                    if z >= 1.0:
                        self.zip_from = None
            if self._fem is None:
                self.last = {"gap_m": round(gap, 5), "force_n": None}
                return False
            pull = self._pull(X)
            nrm = self.normal @ R.T
            along = np.minimum((pull * nrm).sum(1), 0.0)  # a node pushed into the surface squeezes, does not pull off
            pull = pull - along[:, None] * nrm
            force = float(np.linalg.norm(pull.sum(0)))
            torque = float(np.linalg.norm(np.cross(world - world.mean(0), pull).sum(0)))
            self.peak_force, self.peak_torque = max(self.peak_force, force), max(self.peak_torque, torque)
            self.last = {"gap_m": round(gap, 5), "force_n": round(force, 4), "torque_nm": round(torque, 5),
                         "pull_out_n": round(float(pull.sum(0) @ (R @ self.axis)), 4) if self.axis is not None else None}
            over = (self.brk is not None and force > float(self.brk)) or (self.brk_t is not None and torque > float(self.brk_t))
            if over and not zipping and os.environ.get("RSS_SOFT_DIAG_NOBREAK") != "1":  # diag env: read only, never break
                self.joined = False; self.alive[:] = False; self.armed = False; self.breaks += 1
                self._enable(False)
                self.events.append({"t": round(t, 4), "event": "break", "force_n": round(force, 4), "torque_nm": round(torque, 5)})
                return True
            return False
        self.last = {"gap_m": round(gap, 5), "armed": self.armed}
        if not self.has_trigger:
            return False
        if not self.armed and gap > self.release:
            self.armed = True
            return False
        if self.armed:
            d = local.mean(0) - self.local.mean(0)
            if self.axis is not None:
                out = float(d @ self.axis); side = float(np.linalg.norm(d - out * self.axis))
                seats = side <= self.pos_tol and out <= self.pos_tol
            else:
                seats = gap <= self.pos_tol
            if seats:
                # pinned from where it stands, drawn home over ZIP_IN
                self.zip_from, self.zip = local.copy(), 0.0
                self._zip_k = -1
                self._set_held(local.copy(), stage=0)
                self.joined = True; self.alive[:] = True; self.armed = False; self.snaps += 1
                self.events.append({"t": round(t, 4), "event": "seat", "gap_m": round(gap, 5)})
                return True
        return False

    def report(self):
        return {"type": self.typ, "soft": True, "state": self.state, "breaks": self.breaks, "snaps": self.snaps,
                "break_force_n": self.brk, "break_torque_nm": self.brk_t, "peak_force_n": round(self.peak_force, 4),
                "peak_torque_nm": round(self.peak_torque, 5), "pos_tol_m": self.pos_tol, "release_pos_tol_m": self.release,
                "insert_axis": None if self.axis is None else self.axis.tolist(), "nodes": int(len(self.vtx)),
                "events": self.events[-50:], **self.last}


def _rigid(stage, path):
    from pxr import UsdPhysics
    p = stage.GetPrimAtPath(str(path)) if path else None
    return bool(p) and p.HasAPI(UsdPhysics.RigidBodyAPI)


def _pair_filtered(stage, a, b):
    """True when a FilteredPairs relation between a and b exists on either side."""
    from pxr import Sdf, UsdPhysics
    for x, y in ((a, b), (b, a)):
        p = stage.GetPrimAtPath(str(x)) if x else None
        if p and p.HasAPI(UsdPhysics.FilteredPairsAPI) and \
                Sdf.Path(str(y)) in UsdPhysics.FilteredPairsAPI(p).GetFilteredPairsRel().GetTargets():
            return True
    return False


def _host_filter_scheme(stage):
    """True when the bundle's exporter tags deformable<->rigid attachments with customData ``rss:host_filter`` (and
    filters the pair while the attachment is on). Older bundles: nothing is switched here."""
    for p in stage.Traverse():
        if p.GetCustomDataByKey("rss:host_filter"):  # typed, or a stick's / soft join's state carrier (typeless)
            return True
    return False


class _HostFilters:
    """While any attachment between a deformable and its rigid host is on, the pair does not collide (the exporter's
    FilteredPairs, approved 2026-11-15: PhysX self-propels an attached deformable touching its own host); when the
    last one lets go (peel, unplug, unsnap) the pair collides again, so a peeled label lies on its housing instead of
    sinking into it; when one re-forms (restick, re-plug) the filter comes back. Groups = attachments tagged
    ``rss:host_filter`` (exported, or made by a built-peeled restick) with the same (src0, host); a group is switched
    only if a runtime stick / soft join owns one of its attachments (the others never change state). A pair filtered
    from the host side (seal strips, rod joins) is a permanent design filter and is left alone."""

    def __init__(self, stage, owned):
        from pxr import Sdf, UsdPhysics
        self.stage, self.Sdf, self.UsdPhysics = stage, Sdf, UsdPhysics
        self.groups, self.events = {}, []
        owned = {str(p.GetPath()): name for name, p in owned}
        for p in stage.Traverse():
            host = p.GetCustomDataByKey("rss:host_filter")
            r0 = p.GetRelationship("omniphysics:src0")
            if not host or not r0 or len(r0.GetTargets()) != 1:
                continue
            key = (str(r0.GetTargets()[0]), str(host))
            g = self.groups.setdefault(key, {"prims": [], "owners": set()})
            g["prims"].append(p)
            if str(p.GetPath()) in owned:
                g["owners"].add(owned[str(p.GetPath())])
        for key in [k for k, g in self.groups.items() if not g["owners"] or self._host_side(*k)]:
            del self.groups[key]
        for (soft, host), g in self.groups.items():
            g["on"] = self._filtered(soft, host)

    def _host_side(self, soft, host):
        hp = self.stage.GetPrimAtPath(host)
        return bool(hp) and hp.HasAPI(self.UsdPhysics.FilteredPairsAPI) and \
            self.Sdf.Path(soft) in self.UsdPhysics.FilteredPairsAPI(hp).GetFilteredPairsRel().GetTargets()

    def _filtered(self, soft, host):
        sp = self.stage.GetPrimAtPath(soft)
        return bool(sp) and sp.HasAPI(self.UsdPhysics.FilteredPairsAPI) and \
            self.Sdf.Path(host) in self.UsdPhysics.FilteredPairsAPI(sp).GetFilteredPairsRel().GetTargets()

    def step(self, t):
        for (soft, host), g in self.groups.items():
            on = any(bool(p.GetAttribute("omniphysics:attachmentEnabled").Get()) for p in g["prims"])
            if on == g["on"]:
                continue
            rel = self.UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(soft)).CreateFilteredPairsRel()
            (rel.AddTarget if on else rel.RemoveTarget)(self.Sdf.Path(host))
            g["on"] = on
            self.events.append({"t": round(float(t), 4), "event": "host_filter_on" if on else "host_filter_off",
                                "soft": soft, "host": host, "owners": sorted(g["owners"])})


def _rot_mat(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


class _Switch:
    """Over-centre rocker switch. The exporter models its bistable spring as an angular drive on the switch joint
    whose target the CONTROLLER retargets (usd_export: target_on_rad while on, target_off_rad while off, stiff enough
    that flip_torque takes it from its stop to centre + hysteresis). This is that controller: the joint angle
    (b relative to a, from rel_pose about params.axis) past centre + hysteresis toward on -> state on, drive target
    target_on_rad; past centre - hysteresis toward off -> off, target_off_rad. Nothing else is touched."""

    def __init__(self, stage, d):
        self.name = d["name"]
        self.a, self.b = d["bodies"]
        pr = d.get("params") or {}
        iz = pr.get("isaac") or {}
        self.rel = pr["rel_pose"]
        ax = pr.get("axis") or [0, 0, 1]
        n = math.sqrt(sum(v * v for v in ax)) or 1.0
        self.axis = [v / n for v in ax]
        trig = next(iter((d.get("triggers") or {}).values()), {}) or {}
        self.on_rad, self.off_rad = float(pr.get("on_rad", 0.0)), float(pr.get("off_rad", 0.0))
        self.centre = float(trig.get("centre_rad", 0.5 * (self.on_rad + self.off_rad)))
        self.hyst = float(trig.get("hysteresis_rad", 0.0))
        self.sign = 1.0 if self.on_rad >= self.off_rad else -1.0
        self.t_on, self.t_off = float(iz["target_on_rad"]), float(iz["target_off_rad"])
        joints = pr.get("joint") or []
        joints = [joints] if isinstance(joints, str) else list(joints)
        prim = stage.GetPrimAtPath(joints[0]) if joints else None
        self.attr = None
        if prim:
            for tok in ("angular", "rotX", "rotY", "rotZ"):
                at = prim.GetAttribute(f"drive:{tok}:physics:targetPosition")
                if at and at.IsValid():
                    self.attr = at
                    break
        if self.attr is None:
            raise ValueError("switch joint has no angular drive target")
        self.state = d.get("initial_state") or "off"
        self.flips, self.events, self.last = 0, [], {}
        self._synced = False

    def angle(self, pose):
        (_, qa), (_, qb) = pose(self.a), pose(self.b)
        rq = _qmul(_conj(tuple(self.rel["q"])), _qmul(_conj(qa), qb))
        return 2 * math.atan2(sum(x * y for x, y in zip(rq[:3], self.axis)), rq[3])

    def _set(self, st, t, x):
        self.state = st
        self.attr.Set(math.degrees(self.t_on if st == "on" else self.t_off))
        self.flips += 1
        self.events.append({"t": round(t, 4), "event": st, "rad": round(x, 4)})

    def step(self, pose, t):
        x = self.angle(pose)
        s = (x - self.centre) * self.sign
        self.last = {"rad": round(x, 4)}
        if not self._synced:   # a start state may have posed it on (or off): the drive follows the pose it starts in
            self._synced = True
            want = "on" if s > 0 else "off"
            self.state = want
            self.attr.Set(math.degrees(self.t_on if want == "on" else self.t_off))
            return
        if self.state != "on" and s > self.hyst:
            self._set("on", t, x)
        elif self.state != "off" and s < -self.hyst:
            self._set("off", t, x)

    def report(self):
        return {"type": "switch", "state": self.state, "flips": self.flips, "events": self.events[-10:], **self.last}


class MechanismRuntime:
    def __init__(self, stage, manifest, physx, exporter_dir=None, bundle_dir=None):
        self.stage, self.physx = stage, physx
        self.mechs, self.unsupported, self.latches = {}, {}, None
        self.screws = {}
        self.switches = {}
        self.sticks = {}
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
            if typ == "switch":
                try:
                    self.switches[name] = _Switch(stage, d)
                except Exception as exc:  # noqa: BLE001
                    self.unsupported[name] = f"switch: {type(exc).__name__}: {exc}"
                continue
            if typ == "screw":
                try:
                    self.screws[name] = _Screw(stage, d)
                except Exception as exc:  # noqa: BLE001
                    self.unsupported[name] = f"screw: {type(exc).__name__}: {exc}"
                continue
            if typ == "stick":
                try:
                    self.sticks[name] = _Stick(stage, d)
                except Exception as exc:  # noqa: BLE001
                    self.unsupported[name] = f"stick: {type(exc).__name__}: {exc}"
                continue
            if (params.get("soft") or {}).get("attachment"):
                try:
                    self.sticks[name] = _SoftJoin(stage, d)
                except Exception as exc:  # noqa: BLE001
                    self.unsupported[name] = f"soft {typ}: {type(exc).__name__}: {exc}"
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
                    u = _Unit(stage, bodies[0], bodies[1], joints[0], rel, trig)
                    if params.get("catch"):
                        u.rot_release = float(params["catch"].get("rot_release_rad") or 0.05)
                    units.append(u)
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

        self.host_filters = None
        if _host_filter_scheme(stage):
            owned = [(n, sk.att) for n, sk in self.sticks.items() if getattr(sk, "att", None)]
            self.host_filters = _HostFilters(stage, owned)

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
        for sk in self.sticks.values():
            sk.step(self._pose, t)
        for sw in self.switches.values():
            sw.step(self._pose, t)
        if self.host_filters:
            self.host_filters.step(t)
        if self.latches:
            self.latches.step(self._latch_pose, t)

    def state(self, name):
        if self.latches and name in getattr(self.latches, "items", {}):
            return self.latches.state(name)
        if name in self.screws:
            return self.screws[name].state
        if name in self.switches:
            return self.switches[name].state
        if name in self.sticks:
            return self.sticks[name].state
        m = self.mechs[name]
        return m["joined"] if all(u.joined for u in m["units"]) else m["free"]

    def report(self):
        out = {n: {"type": m["type"], "state": self.state(n), "units_joined": sum(u.joined for u in m["units"]),
                   "units": len(m["units"]), "events": [e for u in m["units"] for e in u.events]}
               for n, m in self.mechs.items()}
        for n, sw in self.switches.items():
            out[n] = sw.report()
        for n, sc in self.screws.items():
            out[n] = {"type": "screw", "state": sc.state, "events": sc.events, "rewelds": sc.rewelds, **sc.last}
        for n, sk in self.sticks.items():
            out[n] = sk.report()
        if self.latches:
            for n in self.latches.items:
                out[n] = {"type": "latch", "state": self.latches.state(n)}
        rep = {"mechanisms": out, "unsupported": self.unsupported}
        if self.host_filters:
            rep["host_filters"] = {"pairs": {f"{s}|{h}": g["on"] for (s, h), g in self.host_filters.groups.items()},
                                   "events": self.host_filters.events}
        return rep
