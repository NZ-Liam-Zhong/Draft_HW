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
import os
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
        self.j_thread = (st.get("threaded") or {}).get("joints") or []
        self._J = lambda p: UsdPhysics.Joint(stage.GetPrimAtPath(p))
        en = lambda js: bool(js) and all(bool(self._J(j).GetJointEnabledAttr().Get()) if self._J(j).GetJointEnabledAttr().HasAuthoredValue() else True for j in js)
        self.state = "seated" if en(self.j_seated) else ("threaded" if en(self.j_thread) else "loose")
        thr_on = bool(self.j_thread) and all(
            bool(self._J(j).GetJointEnabledAttr().Get()) if self._J(j).GetJointEnabledAttr().HasAuthoredValue() else True
            for j in self.j_thread)
        for j in self.j_thread:   # the thread's friction as a Coulomb drive, on with the thread
            self._friction(stage.GetPrimAtPath(j), thr_on)
        self._slide_hold(not thr_on)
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

    def _set(self, joints, on):
        for j in joints:
            J = self._J(j)
            J.GetJointEnabledAttr().Set(bool(on))
            self._friction(J.GetPrim(), on)
        if joints is self.j_thread:
            self._slide_hold(not on)

    def _thread_on(self):
        return bool(self.j_thread) and all(bool(self._J(j).GetJointEnabledAttr().Get()) for j in self.j_thread)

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
                self.weld_target = (rp, rq)
                self.seat_q = rq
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
        tris = []
        for c in Usd.PrimRange(body):
            if not c.HasAPI(UsdPhysics.CollisionAPI):
                continue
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
        self._surf = np.asarray(tris, float).reshape(-1, 3, 3)
        return self._surf

    def _closest(self, p):
        """Nearest point on the body's surface to body-frame points p (n,3) -> (q, dist)."""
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
            q, dist = self._closest(Xb)
            if not hasattr(self, "_node_armed"):
                self._node_armed = dist > self.release
            self._node_armed |= dist > self.release
            lay = self._node_armed & (dist < self.pos_tol)
            if len(self.vtx):
                lay[np.asarray(self.vtx, int)] = False  # already bonded (alive or let go: re-forms via the lay-back law)
            if lay.any():
                idx = np.flatnonzero(lay)
                self.vtx = np.concatenate([self.vtx, idx]).astype(int)
                self.local = np.vstack([self.local, Xb[idx]]) if len(self.local) else Xb[idx]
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




class _FrictionStick:
    """An rss friction stick (``params.mode == "friction"``, soft_friction.py in the exporter): the static friction
    PhysX's deformable contact lacks, for a volume deformable resting on another one or on its support.

    Rows: the upper body's contact vertices, bonded by one compliant attachment (``OmniPhysicsVtxTetAttachment`` to
    the lower deformable's tets, or ``OmniPhysicsVtxXformAttachment`` to a rigid / static body) of stiffness ``k``.
    Per step and row: the bond's stretch d = vertex - anchor is split along the contact normal n (carried with the
    lower body: its tet's deformation, or the body's rotation) into a normal part dn and a tangential part dt.
    * a row SLIPS (its bond is dropped) when k |dt| > mu_s N_i (``row_break_n``: Coulomb, N_i the vertex's share of
      the as-built normal load), or when it is pulled off, dn > ``floor/2`` (no adhesion);
    * a slipped row RE-STICKS only after it has slipped and come back to rest: its vertex moves less than
      ``rest_speed`` relative to the lower body for ``rest_time``, and lies within ``pos_tol`` of the lower
      surface; it is bonded where it lies (new anchor), with its as-built N_i.
    State: ``stuck`` while any row holds, else ``slipping``.
    """

    def __init__(self, stage, d):
        import numpy as np
        from pxr import Gf, UsdGeom
        self.np, self.Gf, self.UsdGeom = np, Gf, UsdGeom
        self.stage, self.name = stage, d.get("name")
        p = d.get("params") or {}
        self.joined_state, self.free_state = "stuck", "slipping"
        br = d.get("break") or {}
        self.joined_state = br.get("from_state") or self.joined_state
        self.free_state = br.get("to_state") or self.free_state
        self.upper, self.lower = (d.get("bodies") or [None, None])[:2]
        self.att_path = (p.get("attachments") or [None])[0]
        self.att = stage.GetPrimAtPath(self.att_path)
        self.k = float(p.get("stiffness_n_per_m") or 0.0)
        self.floor = float(p.get("floor_m") or 0.0005)
        self.rest_speed = float(p.get("rest_speed_mps") or 0.002)
        self.rest_time = float(p.get("rest_time_s") or 0.1)
        self.pos_tol = float(p.get("pos_tol_m") or 0.001)
        self.restick = bool(p.get("restick", True))
        self.soft = p.get("attach") == "vtx_tet"
        self.Fb = np.asarray(p.get("row_break_n") or [], float)
        self.N = np.asarray(p.get("normal_n") or [], float)
        self.n0 = np.asarray(p.get("normals") or [], float).reshape(-1, 3)
        # every row (bonded as built, or a candidate that bonds when it comes to rest on the lower surface):
        # rss:row* on the attachment; the omniphysics arrays hold the bonded rows only
        def _arr(name, fallback, dtype, shape=None):
            at = self.att.GetAttribute(name)
            v = at.Get() if at and at.IsValid() else None
            if v is None:
                at = self.att.GetAttribute(fallback)
                v = at.Get() if at and at.IsValid() else None
            a = np.asarray(v if v is not None else [], dtype)
            return a.reshape(shape) if shape else a
        self._arr = _arr
        self.vtx = _arr("rss:rowVtxIndicesSrc0", "omniphysics:vtxIndicesSrc0", int)
        bon = self.att.GetAttribute("rss:rowBonded")
        on = self.att.GetAttribute("omniphysics:attachmentEnabled").Get()
        if bon and bon.IsValid() and bon.Get() is not None:
            self.alive = np.asarray(bon.Get(), bool) & (True if on is None else bool(on))
        else:
            self.alive = np.full(len(self.vtx), True if on is None else bool(on))
        self._up = stage.GetPrimAtPath(self.upper)
        self._lo = stage.GetPrimAtPath(self.lower)
        if self.soft:
            self.tet = _arr("rss:rowTetIndicesSrc1", "omniphysics:tetIndicesSrc1", int)
            self.uvw = _arr("rss:rowTetCoordsSrc1", "omniphysics:tetCoordsSrc1", float, (-1, 3))
            self.T = np.asarray(self._lo.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
            self.F = np.asarray(self._lo.GetAttribute("surfaceFaceVertexIndices").Get(), int).reshape(-1, 3)
            XB = self._points(self._lo)
            self.Dm_inv = np.linalg.inv(self._Ds(XB, self.tet))  # per row: its tet as exported
            self._face_tet = None
        else:
            self.local = _arr("rss:rowLocalPositionsSrc1", "omniphysics:localPositionsSrc1", float, (-1, 3))
            m = UsdGeom.Xformable(self._lo).ComputeLocalToWorldTransform(0)
            M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
            self.scale = np.linalg.norm(M[:3, :3], axis=1)  # the src1 frame's scale (a static Cube's)
            # a static support's frame, rotation taken AFTER removing its scale (a non-uniformly scaled Cube's
            # matrix is not a rotation; MechanismRuntime._pose reads it with scale, which turns the anchors)
            from pxr import UsdPhysics
            self._static_lower = None
            if not self._lo.HasAPI(UsdPhysics.RigidBodyAPI):
                tr, q = m.ExtractTranslation(), m.RemoveScaleShear().ExtractRotationQuat()
                self._static_lower = ((tr[0], tr[1], tr[2]), (*q.GetImaginary(), q.GetReal()))
        if self.k > 0:
            self.att.GetAttribute("omniphysics:stiffness").Set(float(self.k))
        self.as_built = int(self.alive.sum())
        self.rows = len(self.vtx)
        # Coulomb capacity: the pair's as-built normal load (equilibrium of the stack, exact) shared over the rows
        # that hold, in proportion to their as-built shares; mu_s * N_pair in all
        self.mu = float(p.get("mu_s") or 0.0)
        self.N_pair = float(self.N.sum())
        # N_i follows the gravity direction: the as-built loads are gravity loads (export: g along
        # gravity_dir_built), so a row's normal load scales with (g_now . n_i) / (g_built . n_i) (a tilt test, or a
        # scene whose gravity is changed, sees mu_s W cos(theta), not mu_s W)
        self.N_built = self.N.copy()
        self.g_built = np.asarray(p.get("gravity_dir_built") or (0.0, 0.0, -1.0), float)
        self._scene, self._g_seen, self._g_next, self.g_vec = None, None, 0.0, None
        self._gravity_factor(stage)
        self._refresh_fb()
        # a vertex-xform bond is rigid in PhysX too (its stiffness is ignored: the stretch does not change when the
        # stiffness doubles), so a support bond's load is read like a soft row's, from the body's elastic forces on
        # the bonded vertices, plus the change of their own weight; summed over the bond (Coulomb on the pair:
        # the whole bond slips when the tangential total exceeds mu_s * N), low-passed (tau 0.05 s)
        self.pool = (not self.soft) and p.get("load", "elastic_pool") == "elastic_pool"
        # momentum load (2026-11-14, replaces the elastic reading for support rows: PhysX's FEM strains are not its
        # forces -- that reading was 15-48x the true load, rising with the load): the support force on the pair's
        # column is Newton on the bodies whose weight reaches the support through it, F = sum share_j M_j (a_j - g),
        # each body's centre-of-mass acceleration from its vertices (low-passed, tau 0.05 s). N = -F.n follows
        # the current load (a body that leaves the column drops out), F_t its tangential part; the whole pair
        # slips when F_t > mu_s N, and lets go at N <= 0 (no adhesion)
        self.mom = (not self.soft) and p.get("load") == "momentum"
        if self.mom:
            self.pool = False
            self._col_init(p.get("column") or [{"body": self.upper, "share": 1.0, "rests_on": []}])
        if self.soft or self.pool:
            self._elastic_init(d)
        self._lp, self.g_form = 0.0, None
        self.prev_d, self.prev_t = None, None
        self.calm = np.zeros(len(self.vtx))
        # rows never bonded yet (as-built contacts the body had not settled onto at export): bond on touch-down
        # (within pos_tol of the lower surface, whatever the speed) during the settle window, then by the rest rule
        self.never = ~self.alive.copy()
        self.settle_window = float(p.get("settle_window_s") or 0.5)
        self.events, self.last = [], {}
        # one attachment prim per bonded row (2026-11-15; as _Stick._split_bonds): PhysX reads an attachment's vertex
        # list once, at parse, so a row dropped from (or added to) the list mid-run is NOT freed (bonded); only
        # attachmentEnabled is honoured live, and a NEW attachment prim is honoured mid-run. So a row slips by
        # disabling its own prim, and bonds (touch-down, or re-stick at a new anchor) by a new prim of its own.
        self._rp = None
        if os.environ.get("RSS_STICK_SPLIT", "1") != "0" and len(self.vtx):
            self._split_rows()

    def _gravity_factor(self, stage=None):
        """Re-read the physics scene's gravity direction; rescale N_i when it changed. True if it changed."""
        np = self.np
        if self._scene is None:
            from pxr import UsdPhysics
            st = stage if stage is not None else self.att.GetStage()
            self._scene = next((q for q in st.Traverse() if q.IsA(UsdPhysics.Scene)), False)
        if not self._scene:
            return False
        g = self._scene.GetAttribute("physics:gravityDirection").Get()
        g = np.asarray(g if g is not None and np.linalg.norm(g) > 0 else (0.0, 0.0, -1.0), float)
        g = g / np.linalg.norm(g)
        gm = self._scene.GetAttribute("physics:gravityMagnitude").Get()
        self.g_vec = g * (float(gm) if gm is not None and gm > 0 else 9.81)
        if self._g_seen is not None and np.allclose(g, self._g_seen, atol=1e-7):
            return False
        self._g_seen = g
        gb = self.g_built / max(np.linalg.norm(self.g_built), 1e-30)
        n = self.n0 if len(self.n0) == len(self.N_built) else np.tile(-gb, (len(self.N_built), 1))
        den = n @ gb
        f = np.where(den > 1e-6, np.maximum(n @ g, 0.0) / np.maximum(den, 1e-6), 1.0)
        self.N = self.N_built * f
        self.N_pair = float(self.N.sum())
        return True

    def _refresh_fb(self):
        np = self.np
        w = np.where(self.alive, self.N, 0.0)
        tot = float(w.sum())
        # a slipped row keeps its as-built share as its capacity for when it re-sticks
        self.Fb = self.mu * np.where(self.alive, self.N_pair * w / max(tot, 1e-30), self.N)
        self.Nnow = np.where(self.alive, self.N_pair * w / max(tot, 1e-30), self.N)

    def _elastic_init(self, d):
        """A deformable-deformable attachment is rigid in PhysX (its stiffness is ignored: < 1 um stretch under
        load), so a soft row's load is read from the body that owns the bonded vertex: the elastic force its tets
        put on it (co-rotated linear elasticity, the material's E and nu, the body's rest shape), measured from
        the moment the bond formed. At rest, bond force = -(change of that elastic force) (gravity is constant)."""
        np = self.np
        from pxr import UsdShade
        prim = self._up
        T = np.asarray(prim.GetAttribute("omniphysics:restTetVtxIndices").Get() or prim.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
        R0 = np.asarray(prim.GetAttribute("omniphysics:restShapePoints").Get() or prim.GetAttribute("points").Get(), float).reshape(-1, 3)
        E, nu = 1e6, 0.3
        try:
            mat, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial("physics")
            if mat:
                E = float(mat.GetPrim().GetAttribute("omniphysics:youngsModulus").Get() or E)
                nu = float(mat.GetPrim().GetAttribute("omniphysics:poissonsRatio").Get() or nu)
        except Exception:  # noqa: BLE001
            pass
        self.lam_mu = (E * nu / ((1 + nu) * (1 - 2 * nu)), E / (2 * (1 + nu)))
        rows_v = set(int(v) for v in self.vtx)
        adj = np.flatnonzero(np.isin(T, list(rows_v)).any(1))
        self.eT = T[adj]
        Dm = np.stack([R0[self.eT[:, 1]] - R0[self.eT[:, 0]], R0[self.eT[:, 2]] - R0[self.eT[:, 0]], R0[self.eT[:, 3]] - R0[self.eT[:, 0]]], -1)
        self.eDmi = np.linalg.inv(Dm)
        self.eV = np.abs(np.linalg.det(Dm)) / 6
        self.f_form = np.zeros((len(self.vtx), 3))
        self._form_pending = self.alive.copy()  # as-built rows: their reference is taken at the first step
        self.E_nu = (E, nu)
        rho = 1000.0
        try:
            if mat:
                rho = float(mat.GetPrim().GetAttribute("omniphysics:density").Get() or rho)
        except Exception:  # noqa: BLE001
            pass
        Tall = np.asarray(prim.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
        Xa = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
        Va = Xa[Tall]
        vol = np.abs(np.einsum("ij,ij->i", np.cross(Va[:, 1] - Va[:, 0], Va[:, 2] - Va[:, 0]), Va[:, 3] - Va[:, 0])) / 6
        mv = np.zeros(len(Xa))
        for j in range(4):
            np.add.at(mv, Tall[:, j], rho * vol / 4)
        self.mv = mv[self.vtx]  # lumped mass of each row's vertex

    def _lumped(self, prim):
        """Lumped vertex masses of a tet mesh (its bound physics material's density)."""
        np = self.np
        from pxr import UsdShade
        rho = 1000.0
        try:
            mat, _ = UsdShade.MaterialBindingAPI(prim).ComputeBoundMaterial("physics")
            if mat:
                rho = float(mat.GetPrim().GetAttribute("omniphysics:density").Get() or rho)
        except Exception:  # noqa: BLE001
            pass
        T = np.asarray(prim.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
        X = self._points(prim)
        V = X[T]
        vol = np.abs(np.einsum("ij,ij->i", np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), V[:, 3] - V[:, 0])) / 6
        mv = np.zeros(len(X))
        for j in range(4):
            np.add.at(mv, T[:, j], rho * vol / 4)
        return mv

    def _col_init(self, column):
        np = self.np
        self.col = []
        for e in column:
            prim = self.stage.GetPrimAtPath(e.get("body"))
            if not prim or not prim.GetAttribute("tetVertexIndices"):
                continue
            mv = self._lumped(prim)
            rests = []
            for r in e.get("rests_on") or []:
                lp = self.stage.GetPrimAtPath(r.get("lower"))
                if lp and lp.GetAttribute("tetVertexIndices") and r.get("vtx"):
                    rests.append({"prim": lp, "path": r.get("lower"), "vtx": np.asarray(r["vtx"], int), "tol": None})
            self.col.append({"path": e["body"], "prim": prim, "mv": mv, "M": float(mv.sum()), "share": float(e.get("share", 1.0)),
                             "rests": rests, "x": None, "v": None, "a": np.zeros(3), "on": True})
        self._col_next = 0.0
        self.F_col = np.zeros(3)

    def _col_step(self, t, h):
        """Support force on the column now (world, on the upper bodies), from Newton on its bodies."""
        np = self.np
        check = t >= self._col_next
        if check:
            self._col_next = t + 0.05
        pts = {}
        for b in self.col:
            X = self._points(b["prim"])
            pts[b["path"]] = X
            x = b["mv"] @ X / max(b["M"], 1e-30)
            if b["x"] is not None and h > 0:
                v = (x - b["x"]) / h
                if b["v"] is not None:
                    al = min(1.0, h / 0.05)
                    b["a"] = (1 - al) * b["a"] + al * (v - b["v"]) / h
                b["v"] = v
            b["x"] = x
        if check:  # still resting on the column? (its own as-built contact vertices near its lower body)
            on = {self.upper: True}
            for _ in range(2):
                for b in self.col:
                    if b["path"] == self.upper or not b["rests"]:
                        continue
                    ok = False
                    for r in b["rests"]:
                        XL = pts.get(r["path"])
                        if XL is None:
                            XL = self._points(r["prim"])
                        P = pts[b["path"]][r["vtx"]]
                        dmin = np.sqrt(((P[:, None, :] - XL[None, :, :]) ** 2).sum(-1).min(1))
                        if r["tol"] is None:  # as built: the vertex spacing sets the scale
                            r["tol"] = float(np.median(dmin)) * 1.5 + 0.002
                        ok = ok or (on.get(r["path"], True) and float((dmin < r["tol"]).mean()) >= 0.1)
                    b["on"] = ok
                    on[b["path"]] = ok
        g = self.g_vec if self.g_vec is not None else np.array([0.0, 0.0, -9.81])
        F = np.zeros(3)
        for b in self.col:
            if b["on"]:
                F += b["share"] * b["M"] * (b["a"] - g)
        self.F_col = F
        return F

    def _fint(self, X):
        """Elastic force of the adjacent tets on every row's vertex (n_rows, 3)."""
        np = self.np
        lam, mu = self.lam_mu
        T = self.eT
        Ds = np.stack([X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]], X[T[:, 3]] - X[T[:, 0]]], -1)
        F = Ds @ self.eDmi
        U, S, Vt = np.linalg.svd(F)
        D = np.ones((len(F), 3)); D[:, 2] = np.sign(np.linalg.det(U @ Vt))
        R = (U * D[:, None, :]) @ Vt
        RtF = np.einsum("nji,njk->nik", R, F)
        tr = np.trace(RtF, axis1=1, axis2=2) - 3.0
        P = 2 * mu * (F - R) + lam * tr[:, None, None] * R
        H = -self.eV[:, None, None] * P @ np.transpose(self.eDmi, (0, 2, 1))
        f = np.zeros((len(X), 3))
        np.add.at(f, T[:, 1], H[:, :, 0]); np.add.at(f, T[:, 2], H[:, :, 1]); np.add.at(f, T[:, 3], H[:, :, 2])
        np.add.at(f, T[:, 0], -H.sum(2))
        return f[self.vtx]

    @property
    def state(self):
        return self.joined_state if bool(self.alive.any()) else self.free_state

    def _points(self, prim):
        np = self.np
        a = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
        m = self.UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
        return a @ M[:3, :3] + M[3, :3]

    def _Ds(self, X, tet):
        np = self.np
        V = X[self.T[tet]]
        return np.stack([V[:, 1] - V[:, 0], V[:, 2] - V[:, 0], V[:, 3] - V[:, 0]], -1)

    def _anchors(self, pose):
        """World anchor of every row and the contact normal carried by the lower body."""
        np = self.np
        if self.soft:
            XB = self._points(self._lo)
            V = XB[self.T[self.tet]]
            u = self.uvw
            a = V[:, 0] * u[:, :1] + V[:, 1] * u[:, 1:2] + V[:, 2] * u[:, 2:3] + V[:, 3] * (1 - u.sum(1))[:, None]
            Fd = np.einsum("nij,njk->nik", self._Ds(XB, self.tet), self.Dm_inv)  # deformation gradient
            n = np.einsum("nji,nj->ni", np.linalg.inv(Fd), self.n0)  # F^-T n
            return a, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30), XB
        pb, qb = self._lower_pose(pose)
        R = np.array(_rot_mat(qb))
        a = np.asarray(pb) + (self.local * self.scale) @ R.T
        return a, self.n0 @ R.T, None

    def _reanchor(self, rows, X, XB, pose):
        """Bond rows where their vertices lie now (re-stick). Returns the rows actually in contact."""
        np = self.np
        if self.soft:
            from_tris = XB[self.F]
            if self._face_tet is None:
                key = {}
                for t, tt in enumerate(self.T):
                    for f in ((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)):
                        key.setdefault(tuple(sorted(int(tt[i]) for i in f)), t)
                self._face_tet = np.array([key.get(tuple(sorted(map(int, f))), 0) for f in self.F], int)
            P = X[self.vtx[rows]]
            q, dist, k = _closest_on_tris(np, P, from_tris[:, 0], from_tris[:, 1], from_tris[:, 2])
            ok = dist < self.pos_tol
            rows, P, k = rows[ok], P[ok], k[ok]
            if not len(rows):
                return rows
            tet = self._face_tet[k]
            Ds = self._Ds(XB, tet)
            V = XB[self.T[tet]]
            M3 = np.stack([V[:, 0] - V[:, 3], V[:, 1] - V[:, 3], V[:, 2] - V[:, 3]], -1)
            self.uvw[rows] = np.einsum("nij,nj->ni", np.linalg.inv(M3), P - V[:, 3])  # p = V0 u + V1 v + V2 w + V3 (1-u-v-w)
            self.tet[rows] = tet
            # the normal at the new place, in the exported frame of its new tet: keep it as a world normal now and
            # make this the tet's reference shape
            tri = from_tris[k]
            nn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-30)
            sg = np.sign((nn * (tri.mean(1) - XB[self.T[tet]].mean(1))).sum(1))
            nn *= np.where(sg == 0, 1.0, sg)[:, None]
            self.n0[rows] = nn
            self.Dm_inv[rows] = np.linalg.inv(Ds)
            return rows
        pb, qb = self._lower_pose(pose)
        R = np.array(_rot_mat(qb))
        loc = ((X[self.vtx[rows]] - np.asarray(pb)) @ R) / self.scale
        # in contact: the old normal distance from the bond plane is small (a slipped row of a resting body)
        self.local[rows] = loc
        return rows

    _ROW_ATTRS = ("omniphysics:vtxIndicesSrc0", "omniphysics:localPositionsSrc1", "omniphysics:tetIndicesSrc1",
                  "omniphysics:tetCoordsSrc1", "omniphysics:attachmentEnabled")

    def _anchor_of(self, k):
        if self.soft:
            return (float(self.tet[k]),) + tuple(float(x) for x in self.uvw[k])
        return tuple(float(x) for x in self.local[k])

    def _split_rows(self):
        """Make (or, when friction_split_rows already did it before PhysX parsed the stage, adopt) one attachment prim
        per bonded row. The exported attachment stays at its path as the state carrier (rss:row*, attachmentEnabled
        = any row bonded), typeless, so it holds no vertex itself."""
        from pxr import Sdf
        self.Sdf = Sdf
        np, a = self.np, self.att
        done = a.GetAttribute("rss:rowSplit")
        done = bool(done and done.IsValid() and done.Get())
        tname = str(a.GetAttribute("rss:rowAttachmentType").Get()) if done else str(a.GetTypeName())
        rels = {r: a.GetRelationship(r).GetTargets() for r in ("omniphysics:src0", "omniphysics:src1")
                if a.GetRelationship(r)}
        extra = [(an.GetName(), an.GetTypeName(), an.Get()) for an in a.GetAttributes()
                 if an.GetName().startswith("omniphysics:") and an.GetName() not in self._ROW_ATTRS and an.Get() is not None]
        types = {n: a.GetAttribute(n).GetTypeName() for n in self._ROW_ATTRS if a.GetAttribute(n)}
        self._tmpl = (tname, rels, extra, types)
        self._rp, self._gen = {}, {}
        for k in np.flatnonzero(self.alive):
            k = int(k)
            if done:
                b = self.stage.GetPrimAtPath(self._row_path(k, 0))
                if b and b.IsValid():
                    self._rp[k], self._gen[k] = [b, self._anchor_of(k), True], 0
                    continue
            self._rp[k] = [self._row_prim(k, 0), self._anchor_of(k), True]
            self._gen[k] = 0
        if not done:
            a.SetTypeName("")
            a.CreateAttribute("rss:rowSplit", Sdf.ValueTypeNames.Bool).Set(True)
            a.CreateAttribute("rss:rowAttachmentType", Sdf.ValueTypeNames.String).Set(tname)
        a.GetAttribute("omniphysics:attachmentEnabled").Set(bool(self.alive.any()))
        self.events.append({"event": "rows_split", "prims": len(self._rp), "type": tname, "adopted": done})

    def _row_path(self, k, gen):
        p = self.att.GetPath()
        return p.GetParentPath().AppendChild(f"{p.name}_row{k:04d}" + (f"_g{gen}" if gen else ""))

    def _row_prim(self, k, gen):
        """Attachment prim of row k alone (its vertex, its anchor), enabled; gen > 0: a re-bond at a new anchor."""
        Sdf, Gf = self.Sdf, self.Gf
        tname, rels, extra, types = self._tmpl
        b = self.stage.DefinePrim(self._row_path(k, gen), tname)
        for r, tg in rels.items():
            b.CreateRelationship(r).SetTargets(tg)
        for n_, t_, v_ in extra:
            b.CreateAttribute(n_, t_).Set(v_)
        T = Sdf.ValueTypeNames
        b.CreateAttribute("omniphysics:vtxIndicesSrc0", types.get("omniphysics:vtxIndicesSrc0", T.IntArray)).Set([int(self.vtx[k])])
        if self.soft:
            b.CreateAttribute("omniphysics:tetIndicesSrc1", types.get("omniphysics:tetIndicesSrc1", T.IntArray)).Set([int(self.tet[k])])
            b.CreateAttribute("omniphysics:tetCoordsSrc1", types.get("omniphysics:tetCoordsSrc1", T.Float3Array)).Set(
                [Gf.Vec3f(*map(float, self.uvw[k]))])
        else:
            b.CreateAttribute("omniphysics:localPositionsSrc1", types.get("omniphysics:localPositionsSrc1", T.Point3fArray)).Set(
                [Gf.Vec3f(*map(float, self.local[k]))])
        b.CreateAttribute("omniphysics:attachmentEnabled", types.get("omniphysics:attachmentEnabled", T.Bool)).Set(True)
        return b

    def _write_rows(self):
        np = self.np
        for k in range(len(self.vtx)):
            cur = self._rp.get(k)
            if self.alive[k]:
                anc = self._anchor_of(k)
                if cur is not None and np.allclose(cur[1], anc, rtol=0.0, atol=1e-9):
                    if not cur[2]:
                        cur[0].GetAttribute("omniphysics:attachmentEnabled").Set(True)
                        cur[2] = True
                    continue
                if cur is not None and cur[2]:
                    cur[0].GetAttribute("omniphysics:attachmentEnabled").Set(False)
                g = self._gen.get(k, -1) + 1
                self._gen[k] = g
                self._rp[k] = [self._row_prim(k, g), anc, True]
            elif cur is not None and cur[2]:
                cur[0].GetAttribute("omniphysics:attachmentEnabled").Set(False)
                cur[2] = False

    def _write(self):
        np = self.np
        if self._rp is not None:
            self._write_rows()
        rows = np.flatnonzero(self.alive)
        a = self.att
        a.GetAttribute("omniphysics:vtxIndicesSrc0").Set([int(self.vtx[k]) for k in rows])
        if self.soft:
            a.GetAttribute("omniphysics:tetIndicesSrc1").Set([int(self.tet[k]) for k in rows])
            a.GetAttribute("omniphysics:tetCoordsSrc1").Set([self.Gf.Vec3f(*map(float, self.uvw[k])) for k in rows])
        else:
            a.GetAttribute("omniphysics:localPositionsSrc1").Set([self.Gf.Vec3f(*map(float, self.local[k])) for k in rows])
        a.GetAttribute("omniphysics:attachmentEnabled").Set(bool(len(rows)))

    def step(self, pose, t):
        if t >= self._g_next:  # the gravity direction (cheap attribute read, every 50 ms)
            self._g_next = t + 0.05
            if self._gravity_factor():
                self._refresh_fb()
        np = self.np
        if not len(self.vtx):
            return False
        try:
            X = self._points(self._up)
            anc, n, XB = self._anchors(pose)
        except Exception as exc:  # noqa: BLE001
            self.last = {"error": f"{type(exc).__name__}: {exc}"}
            return False
        d = X[self.vtx] - anc
        dn = (d * n).sum(1)
        dt = np.linalg.norm(d - dn[:, None] * n, axis=1)
        changed = False
        if self.soft:
            # rigid PhysX bond: its force from the elastic force on the vertex, change since the bond formed
            fi = self._fint(X)
            if self._form_pending.any():
                self.f_form[self._form_pending] = fi[self._form_pending]
                self._form_pending[:] = False
            df = fi - self.f_form
            bn = -(df * n).sum(1)                          # bond force along n (> 0 pushes the vertex off)
            ft = np.linalg.norm(-df + bn[:, None] * n, axis=1)  # tangential bond force
            load_t = ft
            pull = self.alive & (-bn > self.Nnow)        # the pull exceeds the row's normal load: net tension
        elif self.mom:
            h = (t - self.prev_t) if self.prev_t is not None else 0.0
            F = self._col_step(t, h)
            nb = n[self.alive].mean(0) if self.alive.any() else n.mean(0)
            nb = nb / max(float(np.linalg.norm(nb)), 1e-30)       # the support's outward normal (dn > 0: lifted)
            Nl = float(F @ nb)                                     # the support's push, current load
            Ftv = F - Nl * nb
            tot = float(np.linalg.norm(Ftv))
            self._lp, self.N_pair = tot, max(Nl, 0.0)
            load_t = np.zeros(len(self.vtx))
            pull = self.alive & (dn > 0.5 * self.floor)
            if t > self.settle_window and self.alive.any() and (tot > self.mu * Nl or Nl <= 0.0):
                pull = pull | self.alive  # the pair slips as a whole (Coulomb on the column's support force)
        elif self.pool:
            fi = self._fint(X)
            if self.g_form is None:
                self.g_form = np.tile(self.g_vec if self.g_vec is not None else np.array([0.0, 0.0, -9.81]), (len(self.vtx), 1))
            if t <= self.settle_window:  # the start-up settle (bodies landing on their export pose): the
                self._form_pending |= self.alive  # as-built reference is the settled state, no slip test yet
            if self._form_pending.any():
                self.f_form[self._form_pending] = fi[self._form_pending]
                self.g_form[self._form_pending] = self.g_vec if self.g_vec is not None else self.g_form[self._form_pending]
                self._form_pending[:] = False
            gnow = self.g_vec if self.g_vec is not None else self.g_form
            df = (fi - self.f_form) + self.mv[:, None] * (gnow - self.g_form)  # = -(change of the support force)
            # plus the support force already there when the bond formed: the row's as-built (weight) load along
            # the gravity direction of that moment (0 tangential on a level support)
            gu = self.g_form / np.maximum(np.linalg.norm(self.g_form, axis=1, keepdims=True), 1e-30)
            df = df + self.N_built[:, None] * gu
            bn = -(df * n).sum(1)
            ftv = -df + bn[:, None] * n
            load_t = np.linalg.norm(ftv, axis=1)
            tot = float(np.linalg.norm(ftv[self.alive].sum(0))) if self.alive.any() else 0.0
            h = (t - self.prev_t) if self.prev_t is not None else 0.0
            a_lp = min(1.0, h / 0.05) if h > 0 else 1.0
            self._lp = (1 - a_lp) * self._lp + a_lp * tot
            cap = float(self.Fb[self.alive].sum()) if self.alive.any() else 0.0
            pull = self.alive & (dn > 0.5 * self.floor)
            if t <= self.settle_window:
                self._lp = 0.0
            elif self.alive.any() and self._lp > cap:
                pull = pull | self.alive  # the pair slips as a whole (Coulomb on the summed load)
                self._lp = 0.0
        else:
            load_t = self.k * dt
            pull = self.alive & (dn > 0.5 * self.floor)
        slip = self.alive & ((load_t > self.Fb) | pull) if not (self.pool or self.mom) else pull
        if slip.any():
            self.alive &= ~slip
            self.calm[slip] = 0.0
            changed = True
            self.events.append({"t": round(t, 4), "event": "slip", "rows": int(slip.sum()), "left": int(self.alive.sum()),
                                "pull_off": int((slip & pull).sum())})
        if t <= self.settle_window and (self.never & ~self.alive).any():
            cand = self.never & ~self.alive
            if not self.soft:
                cand &= np.abs(dn) < self.pos_tol
            got = self._reanchor(np.flatnonzero(cand), X, XB, pose) if cand.any() else np.zeros(0, int)
            if len(got):
                self.alive[got] = True
                self.never[got] = False
                if self.soft or self.pool:
                    self._form_pending[got] = True
                changed = True
                self.events.append({"t": round(t, 4), "event": "touch_down", "rows": int(len(got)), "now": int(self.alive.sum())})
                anc, n, XB = self._anchors(pose)
                d = X[self.vtx] - anc
                dn = (d * n).sum(1)
                dt = np.linalg.norm(d - dn[:, None] * n, axis=1)
        if self.restick and self.prev_d is not None and (~self.alive).any():
            h = max(t - self.prev_t, 1e-9)
            v = np.linalg.norm(d - self.prev_d, axis=1) / h  # vertex speed relative to the lower body (its anchor)
            free = ~self.alive
            self.calm = np.where(free & (v < self.rest_speed), self.calm + h, 0.0)
            ready = free & (self.calm >= self.rest_time)
            if not self.soft:  # in contact with the rigid surface: on the bond plane of its face (within pos_tol)
                ready &= np.abs(dn) < self.pos_tol
            ready = np.flatnonzero(ready)
            if len(ready):
                got = self._reanchor(ready, X, XB, pose)
                if len(got):
                    self.alive[got] = True
                    self.calm[got] = 0.0
                    if self.soft or self.pool:
                        self._form_pending[got] = True
                    changed = True
                    self.events.append({"t": round(t, 4), "event": "restick", "rows": int(len(got)), "now": int(self.alive.sum())})
                    anc, n, XB = self._anchors(pose)
                    d = X[self.vtx] - anc
        self.prev_d, self.prev_t = d, t
        if changed:
            self._refresh_fb()
        al = self.alive
        self.last = {"bonds": int(al.sum()), "as_built": self.as_built,
                     "max_load_ratio": round(float((load_t[al] / np.maximum(self.Fb[al], 1e-30)).max()), 3) if al.any() else None,
                     "sum_load_t_n": round(float(load_t[al].sum()), 4) if not (self.pool or self.mom) else round(self._lp, 4), "capacity_n": round(self.mu * self.N_pair, 4),
                     "max_dn_m": round(float(dn[al].max()), 6) if al.any() else None}
        if self.mom:
            self.last["load_n_now"] = round(self.N_pair, 4)
            self.last["column_off"] = [b["path"].rsplit("/", 1)[-1] for b in self.col if not b["on"]]
        if changed:
            self._write()
        return changed

    def report(self):
        return {"type": "stick", "mode": "friction", "state": self.state, "bonds": int(self.alive.sum()),
                "as_built": self.as_built, "rows": self.rows, "stiffness_n_per_m": self.k, "attach": "vtx_tet" if self.soft else "vtx_xform",
                "events": self.events[-50:], **self.last}

    def _lower_pose(self, pose):
        """Pose (position, xyzw) of the rigid support: a body's from the runtime, a static prim's from USD."""
        if getattr(self, "_static_lower", None) is not None:
            return self._static_lower
        return pose(self.lower)


def friction_release_moved(stage, mechanisms):
    """Release the as-built bonds of friction sticks whose contact no longer exists on the stage as it is now (USD only;
    call after the start / goal poses and shapes are written and before PhysX attaches the stage).

    A friction bond holds a vertex of the upper body at the place it rested on the lower one at export. When a body is
    placed somewhere else before the run (a Level 1 goal pose, a goal shape), that contact is gone: a bond kept there
    is a rigid tether that drags the bodies back together (019febea: a work dome placed in its seat pulled the tray and
    housing 0.5 m). Rule: a bonded row whose vertex lies farther than pos_tol from its anchor on the lower body is
    released (rss:rowBonded false, dropped from the omniphysics arrays). It re-bonds only by the runtime's own rules
    (touch-down on the bond plane in the settle window, or re-stick after coming to rest in contact).
    Returns {mechanism name: rows released}."""
    import numpy as np
    from pxr import Gf, UsdGeom

    def _world(prim):
        a = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
        m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
        return a @ M[:3, :3] + M[3, :3]

    def _get(att, name, dtype, shape=None):
        at = att.GetAttribute(name)
        v = at.Get() if at and at.IsValid() else None
        a = np.asarray(v if v is not None else [], dtype)
        return a.reshape(shape) if shape else a

    out = {}
    for d in mechanisms or []:
        p = d.get("params") or {}
        if d.get("type") != "stick" or p.get("mode") != "friction":
            continue
        att = stage.GetPrimAtPath((p.get("attachments") or [""])[0] or "/")
        upper, lower = (d.get("bodies") or [None, None])[:2]
        up = stage.GetPrimAtPath(p.get("sheet") or upper or "/")
        lo = stage.GetPrimAtPath(lower or "/")
        if not (att and att.IsValid() and up and up.IsValid() and lo and lo.IsValid()):
            continue
        vtx = _get(att, "rss:rowVtxIndicesSrc0", int)
        bon = att.GetAttribute("rss:rowBonded")
        if not len(vtx) or not (bon and bon.IsValid() and bon.Get() is not None):
            continue
        bonded = np.array(bon.Get(), bool)
        soft = p.get("attach") == "vtx_tet"
        X = _world(up)[vtx]
        if soft:
            tet = _get(att, "rss:rowTetIndicesSrc1", int)
            uvw = _get(att, "rss:rowTetCoordsSrc1", float, (-1, 3))
            T = np.asarray(lo.GetAttribute("tetVertexIndices").Get(), int).reshape(-1, 4)
            V = _world(lo)[T[tet]]
            anc = V[:, 0] * uvw[:, :1] + V[:, 1] * uvw[:, 1:2] + V[:, 2] * uvw[:, 2:3] + V[:, 3] * (1 - uvw.sum(1))[:, None]
        else:
            loc = _get(att, "rss:rowLocalPositionsSrc1", float, (-1, 3))
            m = UsdGeom.Xformable(lo).ComputeLocalToWorldTransform(0)
            M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
            anc = loc @ M[:3, :3] + M[3, :3]
        tol = float(p.get("pos_tol_m") or 0.001)
        gone = bonded & (np.linalg.norm(X - anc, axis=1) > tol)
        if not gone.any():
            continue
        bonded &= ~gone
        rows = np.flatnonzero(bonded)
        bon.Set([bool(b) for b in bonded])
        att.GetAttribute("omniphysics:vtxIndicesSrc0").Set([int(vtx[k]) for k in rows])
        if soft:
            att.GetAttribute("omniphysics:tetIndicesSrc1").Set([int(tet[k]) for k in rows])
            att.GetAttribute("omniphysics:tetCoordsSrc1").Set([Gf.Vec3f(*map(float, uvw[k])) for k in rows])
        else:
            att.GetAttribute("omniphysics:localPositionsSrc1").Set([Gf.Vec3f(*map(float, loc[k])) for k in rows])
        att.GetAttribute("omniphysics:attachmentEnabled").Set(bool(len(rows)))
        out[str(d.get("name"))] = int(gone.sum())
    return out



def friction_split_rows(stage, mechanisms):
    """Give every bonded row of the friction sticks its own attachment prim (USD only; call after
    friction_release_moved and before PhysX attaches the stage). PhysX reads an attachment's vertex list once, at
    parse: a runtime that builds its sticks after the parse (Level 1 builds them on the first step) could otherwise
    not free single rows. The runtime adopts these prims. Off with RSS_STICK_SPLIT=0. Returns {name: row prims}."""
    out = {}
    if os.environ.get("RSS_STICK_SPLIT", "1") == "0":
        return out
    for d in mechanisms or []:
        p = d.get("params") or {}
        if d.get("type") != "stick" or p.get("mode") != "friction":
            continue
        att = stage.GetPrimAtPath((p.get("attachments") or [""])[0] or "/")
        if not (att and att.IsValid()):
            continue
        sk = _FrictionStick(stage, d)
        out[d.get("name")] = len(sk._rp or {})
    return out

def _closest_on_tris(np, X, A, B, C, chunk=128):
    """Closest point of each X on the triangles (A, B, C): (q, dist, triangle index)."""
    nX = len(X)
    oq, od, ok = np.zeros((nX, 3)), np.full(nX, np.inf), np.zeros(nX, int)
    ab, ac = B - A, C - A
    for s in range(0, nX, chunk):
        P = X[s:s + chunk, None, :]
        ap = P - A
        d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
        bp = P - B; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1)
        cp = P - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
        va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
        den = va + vb + vc
        den = np.where(np.abs(den) < 1e-30, 1e-30, den)
        Q = A + ab * (vb / den)[..., None] + ac * (vc / den)[..., None]
        out = (va < 0) | (vb < 0) | (vc < 0)
        if out.any():
            def seg(P0, P1):
                dd = P1 - P0
                tt = np.clip(((P - P0) * dd).sum(-1) / np.maximum((dd * dd).sum(-1), 1e-30), 0, 1)
                return P0 + dd * tt[..., None]
            cands = np.stack([seg(A, B), seg(B, C), seg(A, C)], 0)
            j = np.linalg.norm(P[None] - cands, axis=-1).argmin(0)
            Qe = np.take_along_axis(cands, j[None, ..., None].repeat(3, -1), 0)[0]
            Q = np.where(out[..., None], Qe, Q)
        D = np.linalg.norm(P - Q, axis=-1)
        k = D.argmin(1)
        r = np.arange(len(k))
        oq[s:s + chunk], od[s:s + chunk], ok[s:s + chunk] = Q[r, k], D[r, k], k
    return oq, od, ok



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


def _rot_mat(q):
    x, y, z, w = q
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
            (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
            (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)))


class MechanismRuntime:
    def __init__(self, stage, manifest, physx, exporter_dir=None, bundle_dir=None):
        self.stage, self.physx = stage, physx
        self.mechs, self.unsupported, self.latches = {}, {}, None
        self.screws = {}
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
            if typ == "screw":
                try:
                    self.screws[name] = _Screw(stage, d)
                except Exception as exc:  # noqa: BLE001
                    self.unsupported[name] = f"screw: {type(exc).__name__}: {exc}"
                continue
            if typ == "stick":
                try:
                    # params.mode "friction": static friction of a resting volume deformable (soft_friction.py)
                    self.sticks[name] = (_FrictionStick if params.get("mode") == "friction" else _Stick)(stage, d)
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
        if self.latches:
            self.latches.step(self._latch_pose, t)

    def state(self, name):
        if self.latches and name in getattr(self.latches, "items", {}):
            return self.latches.state(name)
        if name in self.screws:
            return self.screws[name].state
        if name in self.sticks:
            return self.sticks[name].state
        m = self.mechs[name]
        return m["joined"] if all(u.joined for u in m["units"]) else m["free"]

    def report(self):
        out = {n: {"type": m["type"], "state": self.state(n), "units_joined": sum(u.joined for u in m["units"]),
                   "units": len(m["units"]), "events": [e for u in m["units"] for e in u.events]}
               for n, m in self.mechs.items()}
        for n, sc in self.screws.items():
            out[n] = {"type": "screw", "state": sc.state, "events": sc.events, "rewelds": sc.rewelds, **sc.last}
        for n, sk in self.sticks.items():
            out[n] = sk.report()
        if self.latches:
            for n in self.latches.items:
                out[n] = {"type": "latch", "state": self.latches.state(n)}
        return {"mechanisms": out, "unsupported": self.unsupported}
