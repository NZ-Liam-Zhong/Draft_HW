"""Level-2 doability harness: a floating parallel gripper does the task in an exported scene, by contact only.

    <isaac python> level2.py --bundle <isaac dir> --twin <twin dir> --routine routine.py --out <dir>
                             [--record] [--camera ego] [--grippers 1|2] [--eval doab_eval.py --eval-every 250]

Rules enforced: scene.usda is opened as is and never saved; the gripper(s) live under /World/Doab in a separate
anonymous layer (dumped to <out>/doab_gripper_layer.usda for audit); the routine API has no way to set object
poses/velocities, add joints or touch scene prims -- objects move only through gripper contact.

Routine API (routine.py is exec'd with these globals):
  grippers[i] / g (= grippers[0])   floating 2F-85-sized parallel gripper; TCP frame, quat xyzw; identity = fingers
                                    pointing down (approach -Z), opening along world Y; yaw_quat(deg) rotates about Z
    g.move_to(pos, quat=None, speed=0.2, wait=True)  straight-line min-jerk Cartesian move (speed = mean m/s);
                                    wait=False queues it and returns (concurrent grippers)
    g.open(width=0.085, wait=0.4) / g.close(wait=0.6, force=None)  wait=False -> non-blocking; close ramps the
                                    fingers in and then squeezes with `force` N per finger (default --max-force 15)
    g.wait(s), g.busy, g.stop(), g.wait_done(), g.tcp(), g.width(), g.holding()
    g.press(direction, force, max_travel=0.01)  force-limited fingertip press/clamp (stays on until move_to/stop)
    g.contact_force()                 pad contact force (N) last step; close(mode="hold"|"squeeze"), --grip-mode
  world.run_until_done(grippers=None)  step until all (given) grippers finished their queued commands
  world.step(n), world.wait(s), world.t
  world.pose(name|path) -> (xyz, xyzw); world.bbox(name) -> (lo, hi) world AABB; world.names()
  world.regions / world.in_region(obj, region) / world.region_world(region)  (RegionSpecs parsed from twin/scene.py)
  world.overlap(center, half, quat) / world.path_clear(p0, p1, half, ignore)  read-only PhysX scene queries
  world.mechanism_state(name)       rss mechanisms (seals/snaps) as the mechanism runtime tracks them
  log(*msg), yaw_quat(deg), quat_yaw_deg(q), math, STROKE
Every physics step: gripper kinematic targets -> PhysX step -> mechanism runtime -> (render frame) -> (eval hook).
"""
from __future__ import annotations

import argparse
import inspect
import json
import math
import os
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gripper as G  # noqa: E402


class FingerForceMonitor:
    """Finger-pad contact forces from PhysX contact reports (impulse / dt), every physics step.

    A run is invalid if a finger pushes a scene body with more than max(60 N, 5 x its weight) continuously for over
    0.1 s (single-step solver spikes are ignored), or CLOSES on it faster than 0.3 m/s for 3+ steps: the relative
    velocity of the pad and the body AT the contact points along the contact normal, rigid-body exact (both bodies'
    previous poses), so carrying a held object -- or rotating with it -- is never a violation.
    """
    F_MIN, WEIGHT_X, HOLD_S, V_MAX, V_STEPS = 60.0, 5.0, 0.1, 0.3, 3

    def __init__(self, stage, physx, sim, grippers, dt):
        from collections import deque
        from pxr import PhysicsSchemaTools, UsdPhysics
        self._stage, self._physx, self._sim, self.dt = stage, physx, sim, dt
        self._int2path = PhysicsSchemaTools.intToSdfPath
        self.fingers, self._side, self.palms = {}, {}, {}
        for gr in grippers:
            for side, sgn in (("left", 1.0), ("right", -1.0)):
                path = f"{gr.path}/finger_{side}"
                self.fingers[int(PhysicsSchemaTools.sdfPathToInt(path))] = path
                self._side[path] = sgn
            pp = f"{gr.path}/palm"  # the kinematic palm reports contacts too (relaxed palm rule)
            self.palms[int(PhysicsSchemaTools.sdfPathToInt(pp))] = pp
        self.actors = {**self.fingers, **self.palms}
        self.palm_violations = []
        self.palm_raw_peak = {"force_n": 0.0, "palm": None, "body": None, "t": None}
        self.palm_sustained_peak = {"force_n": 0.0, "palm": None, "body": None, "t": None}
        self._UsdPhysics = UsdPhysics
        self._mass, self._prev = {}, {}
        self._win = {}                       # (finger, body) -> deque of forces over the last HOLD_S
        self._wlen = max(2, int(round(self.HOLD_S / dt)) + 1)
        self._deque = deque
        self._fast = {}
        self.raw_peak = {"force_n": 0.0, "finger": None, "body": None, "t": None}
        self.sustained_peak = {"force_n": 0.0, "finger": None, "body": None, "t": None}
        self.violations, self._flagged = [], set()
        self.last_forces = {}
        self.steps_with_contact = 0
        self._series = deque(maxlen=40)      # (t, max force, pair) per contact step
        self.peak_series, self._post = [], 0

    def _body_mass(self, path):
        if path not in self._mass:
            prim = self._stage.GetPrimAtPath(path)
            m = None
            while prim and prim.GetPath() != prim.GetPath().absoluteRootPath:
                if prim.HasAPI(self._UsdPhysics.RigidBodyAPI):
                    kin = self._UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get()
                    a = self._UsdPhysics.MassAPI(prim).GetMassAttr() if prim.HasAPI(self._UsdPhysics.MassAPI) else None
                    m = None if kin else (float(a.Get()) if a and a.Get() else None)
                    break
                prim = prim.GetParent()
            self._mass[path] = m  # None: static / kinematic / unknown mass -> the 60 N floor
        return self._mass[path]

    def _pose(self, path):
        got = self._physx.get_rigidbody_transformation(path)
        if got and got.get("ret_val"):
            return tuple(map(float, got["position"])), tuple(map(float, got["rotation"]))
        return None

    def _point_vel(self, path, pt, cur):
        """Velocity of the material point of body ``path`` now at ``pt`` (finite difference of the rigid pose)."""
        now, before = cur.get(path), self._prev.get(path)
        if now is None:            # static body (no PhysX pose): at rest
            return (0.0, 0.0, 0.0) if path not in self.actors else None
        if before is None:
            return None
        (p1, q1), (p0, q0) = now, before
        local = G._rot((-q1[0], -q1[1], -q1[2], q1[3]), tuple(a - b for a, b in zip(pt, p1)))
        was = G._add(p0, G._rot(q0, local))
        return tuple((a - b) / self.dt for a, b in zip(pt, was))

    def _closing(self, f, center, e, cur, other):
        vals = []
        for pt, n in e["pts"]:
            if sum((a - b) * c for a, b, c in zip(pt, center, n)) < 0:
                n = tuple(-x for x in n)
            vf, vo = self._point_vel(f, pt, cur), self._point_vel(other, pt, cur)
            if vf is None or vo is None:
                continue
            vals.append(sum((a - b) * c for a, b, c in zip(vf, vo, n)))
        return sum(vals) / len(vals) if vals else None

    def _palm_update(self, key, F, e, cur, t):
        """Kinematic palm on a dynamic body (relaxed palm rule): same force cap and closing-speed rule as a finger."""
        f, other = key
        if F > self.palm_raw_peak["force_n"]:
            self.palm_raw_peak = {"force_n": round(F, 3), "palm": f, "body": other, "t": round(t, 4)}
        w = self._win.setdefault(key, self._deque(maxlen=self._wlen))
        w.append(F)
        if len(w) == self._wlen:
            sus = min(w)
            if sus > self.palm_sustained_peak["force_n"]:
                self.palm_sustained_peak = {"force_n": round(sus, 3), "palm": f, "body": other, "t": round(t, 4)}
            m = self._body_mass(other)
            thr = max(self.F_MIN, self.WEIGHT_X * m * 9.81) if m else self.F_MIN
            if sus > thr and ("pforce",) + key not in self._flagged:
                self._flagged.add(("pforce",) + key)
                self.palm_violations.append({"type": "palm_force", "t": round(t, 4), "palm": f, "body": other,
                                             "force_n_min_over_window": round(sus, 2), "limit_n": round(thr, 2),
                                             "window_s": self.HOLD_S})
        fp = cur.get(f)
        closing = None
        if fp is not None and e["pts"]:
            closing = self._closing(f, G._add(fp[0], G._rot(fp[1], (0.0, 0.0, G.PALM_CENTER_Z))), e, cur, other)
        fast = closing is not None and closing > self.V_MAX
        self._fast[key] = self._fast.get(key, 0) + 1 if fast else 0
        if self._fast[key] >= self.V_STEPS and ("pspeed",) + key not in self._flagged:
            self._flagged.add(("pspeed",) + key)
            self.palm_violations.append({"type": "palm_closing_speed_in_contact", "t": round(t, 4), "palm": f,
                                         "body": other, "closing_m_s": round(closing, 3), "limit_m_s": self.V_MAX})

    def update(self, dt, t):
        headers, data = self._sim.get_contact_report()
        pairs = {}
        for h in headers:
            a0, a1 = int(h.actor0), int(h.actor1)
            if a0 in self.actors:
                f, other = self.actors[a0], str(self._int2path(a1))
            elif a1 in self.actors:
                f, other = self.actors[a1], str(self._int2path(a0))
            else:
                continue
            if other.startswith("/World/Doab"):
                continue
            e = pairs.setdefault((f, other), {"imp": [0.0, 0.0, 0.0], "pts": []})
            for k in range(h.contact_data_offset, h.contact_data_offset + h.num_contact_data):
                c = data[k]
                e["imp"] = [e["imp"][0] + c.impulse[0], e["imp"][1] + c.impulse[1], e["imp"][2] + c.impulse[2]]
                e["pts"].append((tuple(map(float, c.position)), tuple(map(float, c.normal))))
        cur = {f: self._pose(f) for f in self.actors.values()}
        for (_, other) in pairs:
            if other not in cur:
                cur[other] = self._pose(other)
        step_max = (0.0, None)
        self.last_forces = {}   # finger/palm path -> total contact force (N) on scene bodies this step (Gripper.press)
        if pairs:
            self.steps_with_contact += 1
        for (f, other), e in pairs.items():
            key = (f, other)
            F = math.sqrt(sum(v * v for v in e["imp"])) / dt
            self.last_forces[f] = self.last_forces.get(f, 0.0) + F
            is_palm = f.endswith("/palm")
            if is_palm:
                self._palm_update(key, F, e, cur, t)
                continue
            if F > step_max[0]:
                step_max = (F, key)
            if F > self.raw_peak["force_n"]:
                self.raw_peak = {"force_n": round(F, 3), "finger": f, "body": other, "t": round(t, 4)}
                self._post = 15
                self.peak_series = [{"t": s[0], "force_n": s[1], "pair": s[2]} for s in self._series]
            w = self._win.setdefault(key, self._deque(maxlen=self._wlen))
            w.append(F)
            if len(w) == self._wlen:
                sus = min(w)       # force held for the whole last HOLD_S
                if sus > self.sustained_peak["force_n"]:
                    self.sustained_peak = {"force_n": round(sus, 3), "finger": f, "body": other, "t": round(t, 4)}
                m = self._body_mass(other)
                thr = max(self.F_MIN, self.WEIGHT_X * m * 9.81) if m else self.F_MIN
                if sus > thr and ("force",) + key not in self._flagged:
                    self._flagged.add(("force",) + key)
                    self.violations.append({"type": "finger_force", "t": round(t, 4), "finger": f, "body": other,
                                            "force_n_min_over_window": round(sus, 2), "limit_n": round(thr, 2),
                                            "window_s": self.HOLD_S})
            # closing speed at the contact points along the normal (oriented out of the pad)
            closing = None
            fp = cur.get(f)
            if fp is not None and e["pts"]:
                sgn = self._side[f]
                pad_c = G._add(fp[0], G._rot(fp[1], (0.0, sgn * G.PAD_HALF[1], G.PAD_CENTER_Z)))
                vals = []
                for pt, n in e["pts"]:
                    if sum((a - b) * c for a, b, c in zip(pt, pad_c, n)) < 0:
                        n = tuple(-x for x in n)
                    vf, vo = self._point_vel(f, pt, cur), self._point_vel(other, pt, cur)
                    if vf is None or vo is None:
                        continue
                    vals.append(sum((a - b) * c for a, b, c in zip(vf, vo, n)))
                if vals:
                    closing = sum(vals) / len(vals)
            fast = closing is not None and closing > self.V_MAX
            self._fast[key] = self._fast.get(key, 0) + 1 if fast else 0
            if self._fast[key] >= self.V_STEPS and ("speed",) + key not in self._flagged:
                self._flagged.add(("speed",) + key)
                self.violations.append({"type": "finger_closing_speed_in_contact", "t": round(t, 4), "finger": f,
                                        "body": other, "closing_m_s": round(closing, 3), "limit_m_s": self.V_MAX})
        for key in list(self._win):
            if key not in pairs:
                self._win[key].clear()
                self._fast[key] = 0
        if pairs:
            self._series.append((round(t, 4), round(step_max[0], 2), list(step_max[1]) if step_max[1] else None))
            if self._post > 0:
                self._post -= 1
                self.peak_series.append({"t": round(t, 4), "force_n": round(step_max[0], 2), "pair": step_max[1]})
        self._prev = cur


class DeformableContactMonitor:
    """Palm / finger contact with deformables (cloth, surface/volume soft bodies), from their simulated points.

    Rigid contact reports do not include deformables, so every ``every`` steps the points PhysX writes back to the
    stage are tested against each palm housing and finger pad box (gripper frames):
    * any point inside a palm housing (+1 mm) = palm contact -> invalid, as for rigid bodies;
    * a pad closing on the points it touches faster than 0.3 m/s (pad velocity minus the touched points' mean
      velocity, along the pad's inward normal) for 3+ samples -> invalid.
    Pad force on a deformable is NOT measured (pinching cloth legitimately squeezes points into the pad's contact
    offset, so depth is no force proxy); the deepest point-in-pad depth is reported for reference only.
    """
    V_MAX, V_STEPS, PAD_MARGIN, PALM_MARGIN = 0.3, 3, 0.002, 0.001

    def __init__(self, stage, physx, grippers, dt, every=5):
        import numpy as np
        self.np, self._stage, self._physx, self.grippers, self.every = np, stage, physx, grippers, max(1, every)
        self.dt = dt * self.every
        self.prims = {}  # body path -> points prim path
        for p in stage.Traverse():
            if "OmniPhysicsDeformableBodyAPI" not in p.GetAppliedSchemas():
                continue
            if p.GetAttribute("points"):
                self.prims[str(p.GetPath())] = str(p.GetPath())
                continue
            kids = [c for c in p.GetChildren() if any(a in c.GetAppliedSchemas() for a in (
                "OmniPhysicsSurfaceDeformableSimAPI", "OmniPhysicsVolumeDeformableSimAPI"))]
            self.prims[str(p.GetPath())] = str((kids[:1] or [p])[0].GetPath())
        self.readable = True
        self._prev_pts, self._prev_pose, self._fast = {}, {}, {}
        self.palm = {"samples": 0, "first_t": None, "bodies": {}, "max_depth_m": 0.0}
        self.pads = {"samples": 0, "bodies": {}, "max_depth_m": 0.0, "max_closing_m_s": 0.0}
        self.violations, self._flagged = [], set()

    def _world_points(self, path):
        from pxr import UsdGeom
        prim = self._stage.GetPrimAtPath(path)
        pts = prim.GetAttribute("points").Get() if prim else None
        if pts is None:
            self.readable = False
            return None
        m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        a = self.np.asarray(pts, float).reshape(-1, 3)
        M = self.np.array([[m[i][j] for j in range(4)] for i in range(4)])  # row-vector convention
        return a @ M[:3, :3] + M[3, :3]

    def _pose(self, path):
        got = self._physx.get_rigidbody_transformation(path)
        return (tuple(map(float, got["position"])), tuple(map(float, got["rotation"]))) if got and got.get("ret_val") else None

    def _R(self, q):
        x, y, z, w = q
        return self.np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

    def _inside(self, pts, pose, center, half, margin):
        """Mask of points inside a box (body frame center/half), and each point's depth below the box surface."""
        np = self.np
        R = self._R(pose[1])
        loc = (pts - np.asarray(pose[0])) @ R - np.asarray(center)
        d = (np.asarray(half) + margin) - np.abs(loc)
        mask = np.all(d > 0, axis=1)
        return mask, (d.min(axis=1) - margin)

    def update(self, n, t):
        if not self.prims or n % self.every:
            return
        np = self.np
        poses = {}
        for gr in self.grippers:
            for part in ("palm", "finger_left", "finger_right"):
                poses[f"{gr.path}/{part}"] = self._pose(f"{gr.path}/{part}")
        lo = np.array([min(p[0][i] for p in poses.values() if p) - 0.15 for i in range(3)])
        hi = np.array([max(p[0][i] for p in poses.values() if p) + 0.15 for i in range(3)])
        for body, pp in self.prims.items():
            pts = self._world_points(pp)
            if pts is None:
                continue
            prev = self._prev_pts.get(pp)
            self._prev_pts[pp] = pts
            near = np.all((pts >= lo) & (pts <= hi), axis=1)
            if not near.any():
                continue
            for gr in self.grippers:
                palm = poses.get(f"{gr.path}/palm")
                if palm:
                    m, depth = self._inside(pts, palm, (0, 0, G.PALM_CENTER_Z), G.PALM_HALF, self.PALM_MARGIN)
                    if m.any():
                        self.palm["samples"] += 1
                        self.palm["first_t"] = self.palm["first_t"] or round(t, 4)
                        self.palm["bodies"][body] = self.palm["bodies"].get(body, 0) + 1
                        self.palm["max_depth_m"] = max(self.palm["max_depth_m"], float(depth[m].max()))
                for side, sgn in (("left", 1.0), ("right", -1.0)):
                    fpath = f"{gr.path}/finger_{side}"
                    fp = poses.get(fpath)
                    if not fp:
                        continue
                    m, depth = self._inside(pts, fp, (0, sgn * G.PAD_HALF[1], G.PAD_CENTER_Z), G.PAD_HALF,
                                            self.PAD_MARGIN)
                    key = (fpath, body)
                    closing = None
                    if m.any():
                        self.pads["samples"] += 1
                        self.pads["bodies"][body] = self.pads["bodies"].get(body, 0) + 1
                        self.pads["max_depth_m"] = max(self.pads["max_depth_m"], float(depth[m].max()))
                        fprev = self._prev_pose.get(fpath)
                        if prev is not None and prev.shape == pts.shape and fprev:
                            c = pts[m].mean(axis=0)
                            # pad material point at c: now c; before = prev pose applied to c's local coords
                            R1, R0 = self._R(fp[1]), self._R(fprev[1])
                            loc = (c - np.asarray(fp[0])) @ R1
                            c_before = np.asarray(fprev[0]) + R0 @ loc
                            v_pad = (c - c_before) / self.dt
                            v_pts = (pts[m] - prev[m]).mean(axis=0) / self.dt
                            n_in = R1 @ np.array([0.0, -sgn, 0.0])  # pad inner face normal (towards the jaw centre)
                            closing = float((v_pad - v_pts) @ n_in)
                            self.pads["max_closing_m_s"] = max(self.pads["max_closing_m_s"], closing)
                    fast = closing is not None and closing > self.V_MAX
                    self._fast[key] = self._fast.get(key, 0) + 1 if fast else 0
                    if self._fast[key] >= self.V_STEPS and key not in self._flagged:
                        self._flagged.add(key)
                        self.violations.append({"type": "finger_closing_speed_on_deformable", "t": round(t, 4),
                                                "finger": fpath, "body": body, "closing_m_s": round(closing, 3),
                                                "limit_m_s": self.V_MAX})
        self._prev_pose = {k: v for k, v in poses.items() if v}


STATIC_PEN_MAX = 0.002  # relaxed palm rule: deepest allowed palm overlap with static / kinematic / deformable bodies


# ------------------------------------------------------------------ Level 2 semantics for moved checks (L2g 2026-11-14)
# Keys doab_eval does not read in a moved check (task["level2_checks_*"]) used to be reported unscored. These are now
# MODELLED here, measured every physics step (or every L2SEM_TICK_S for pose measures) over the whole run:
#   observer   the twin's own evaluation.py DeviceObserver, fed joint positions every step. Its events
#              (support_seated, timer_started, opened ...) and history modes (maximum_since_reset,
#              maximum_after_timer_setting, current_after_events, support_joint/support_upper) are twin-defined,
#              so the twin's code is the definition. Entry i of a level2_checks_* list = measurements()[i] and
#              checks()[i] (both must hold; "in their written order").
#   maxhist    history maximum_since_reset alone: the running maximum of the base measure since the episode start.
#   mechcount  mechanism_state + min_breaks / min_snaps: break = the manifest's break.from_state -> to_state,
#              snap = a trigger's from_state -> to_state, counted at every physics step (robosimstudio m.breaks/snaps).
#   timescope  time_scope any_past_interval (held hold_s at some time = latched), any_past_interval_after_open
#              (latched counting only samples after every any_past_interval check of the list latched = "open"),
#              terminal (the final hold_s window); require_open_then_place: terminal samples count only once open and
#              place (the after_open checks) latched -- the TaskProgress semantics of EM1-0796's twin.
# Anything else (after, unknown history modes, require_event without a twin observer) stays pass None + unscored_keys.
L2SEM_TICK_S = 0.05
L2SEM_TIME_SCOPES = ("any_past_interval", "any_past_interval_after_open", "terminal")
L2SEM_LATCHED = ("any_past_interval", "ever_held")
L2SEM_TS_KEYS = {"time_scope", "require_open_then_place", "history:ever_held", "after"}
L2SEM_OBSERVER_KEYS = {"require_event", "require_events", "support_joint", "support_upper", "history:maximum_since_reset",
                       "history:maximum_after_timer_setting", "history:current_after_events"}


def _l2sem_observer_cls(twin):
    p = Path(twin) / "evaluation.py" if twin else None
    if not p or not p.exists() or "class DeviceObserver" not in p.read_text():
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("_l2sem_twin_evaluation", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.DeviceObserver


class L2Sem:
    def __init__(self, rows, scene, de, twin, dt):
        self.scene, self.de, self.dt = scene, de, dt
        self.tick = max(1, round(L2SEM_TICK_S / dt))
        self.rows = [r for r in rows if r["unscored"]]
        self.obs, self.obs_err, self.obs_joints = None, None, []
        bykey = {}
        for r in rows:
            bykey.setdefault(r["key"], []).append(r)
        self.bykey = bykey
        for rs in bykey.values():
            for i, r in enumerate(rs):
                r["idx"] = i
        Obs, n_meas = None, None
        try:
            Obs = _l2sem_observer_cls(twin)
            if Obs is not None:
                n_meas = len(Obs().measurements())
        except Exception as exc:  # noqa: BLE001
            self.obs_err = f"twin DeviceObserver did not load: {type(exc).__name__}: {exc}"
            Obs = None
        for r in self.rows:
            u, c = set(r["unscored"]), r["check"]
            ar, m = c.get("args") or {}, c.get("measure")
            r["mode"], r["samples"] = None, []
            if Obs is not None and u <= (L2SEM_OBSERVER_KEYS | {"history:maximum_since_reset"}) \
                    and len(bykey[r["key"]]) == n_meas and m == "joint_position":
                r["mode"] = "observer"
                for jk in ("joint", "support_joint"):
                    if ar.get(jk):
                        self.obs_joints.append((ar["a"], ar[jk]))
            elif u == {"history:maximum_since_reset"}:
                r["mode"], r["base"], r["run_max"] = "maxhist", {**c, "args": {k: v for k, v in ar.items() if k != "history"}}, None
            elif m == "mechanism_state" and u <= {"min_breaks", "min_snaps"}:
                d = scene.mech.get(ar.get("a")) or {}
                brk = d.get("break") or {}
                snaps = [(t.get("from_state"), t.get("to_state")) for t in (d.get("triggers") or {}).values()
                         if t.get("from_state") and t.get("to_state")]
                if brk.get("from_state") and brk.get("to_state") and snaps:
                    r.update(mode="mechcount", brk=(brk["from_state"], brk["to_state"]), snaps=snaps, prev=None,
                             nb=0, ns=0, base={**c, "args": {k: v for k, v in ar.items() if k not in ("min_breaks", "min_snaps")}})
                else:
                    r["why"] = f"mechanism {ar.get('a')!r}: manifest has no break + snap transition to count"
            elif u <= L2SEM_TS_KEYS and ar.get("time_scope", "terminal") in L2SEM_TIME_SCOPES:
                eh = ar.get("history") == "ever_held"
                scope = ar.get("time_scope") or ("ever_held" if eh else "terminal")
                if eh and scope != "any_past_interval":
                    scope = "ever_held"
                r.update(mode="timescope", scope=scope, rotp=bool(ar.get("require_open_then_place")), after=ar.get("after"),
                         base={**c, "args": {k: v for k, v in ar.items() if k not in ("time_scope", "require_open_then_place", "after")
                                             and not (k == "history" and eh)}})
            elif u & L2SEM_OBSERVER_KEYS and Obs is None:
                r["why"] = self.obs_err or "event / history keys are twin-defined and the twin has no evaluation.py DeviceObserver"
            elif Obs is not None and len(bykey[r["key"]]) != n_meas:
                r["why"] = f"twin DeviceObserver has {n_meas} measurements, {r['key']} has {len(bykey[r['key']])} entries"
        if any(r["mode"] == "observer" for r in self.rows):
            self.obs = Obs()
            self.obs_joints = sorted(set(self.obs_joints))
        self.scored = [r for r in self.rows if r["mode"]]
        self.t0 = None   # sim time the routine starts (set by main): anything met before it is the start state

    # every physics step
    def on_step(self, t, n):
        sc = self.scene
        if self.obs is not None:
            try:
                js = {j: float(sc.joint_position(a, j)[0]) for a, j in self.obs_joints}
                self.obs.update(self.dt, js)
                meas = list(self.obs.measurements())
                for r in self.rows:
                    if r["mode"] == "observer":
                        v = float(meas[r["idx"]])
                        r["samples"].append((t, v, self.de.compare(v, r["check"].get("op"), r["check"].get("value"))))
            except Exception as exc:  # noqa: BLE001
                self.obs_err = f"DeviceObserver.update failed: {type(exc).__name__}: {exc}"
                self.obs = None
                for r in self.rows:
                    if r["mode"] == "observer":
                        r["mode"], r["why"] = None, self.obs_err
        for r in self.rows:
            if r["mode"] == "mechcount":
                st = sc.measure(r["base"]).get("value")
                if r["prev"] is not None and st is not None and st != r["prev"]:
                    if (r["prev"], st) == r["brk"]:
                        r["nb"] += 1
                    if (r["prev"], st) in r["snaps"]:
                        r["ns"] += 1
                if st is not None:
                    r["prev"] = st
                ar = r["check"].get("args") or {}
                ok = None if st is None else (self.de.compare(st, r["check"].get("op"), r["check"].get("value"))
                                              and r["nb"] >= int(ar.get("min_breaks", 0)) and r["ns"] >= int(ar.get("min_snaps", 0)))
                r["samples"].append((t, st, ok))
        if n % self.tick:
            return
        for r in self.rows:
            if r["mode"] == "maxhist":
                v = sc.measure(r["base"]).get("value")
                if isinstance(v, (int, float)):
                    r["run_max"] = v if r["run_max"] is None else max(r["run_max"], v)
                v = r["run_max"]
                r["samples"].append((t, v, self.de.compare(v, r["check"].get("op"), r["check"].get("value"))))
            elif r["mode"] == "timescope":
                m = sc.measure(r["base"])
                r["samples"].append((t, m.get("value"), m.get("pass")))

    @staticmethod
    def _latch(samples, h, t_from=None, skip_start=False):
        """time the check first held continuously for h (samples at/after t_from), else None. skip_start: the
        initial run of passing samples is the start state (inherited), not something the run did"""
        run, armed = None, not skip_start
        for t, _, ok in samples:
            if t_from is not None and t < t_from - 1e-9:
                continue
            if not armed:
                if ok is False:
                    armed = True
                continue
            if ok:
                run = t if run is None else run
                if t - run >= h - 1e-9:
                    return t
            else:
                run = None
        return None

    @staticmethod
    def _window(samples, h, t_from=None):
        if not samples:
            return None, None, {"unmeasurable": "no samples"}
        te = samples[-1][0]
        win = [s for s in samples if s[0] >= te - h - 1e-9]
        det = {"window_s": [round(win[0][0], 3), round(te, 3)], "n_samples": len(win)}
        if t_from is not None and win[0][0] < t_from - 1e-9:
            return False, win[-1][1], {**det, "not_eligible_until": round(t_from, 3)}
        oks = [s[2] for s in win]
        ok = None if any(o is None for o in oks) else all(oks)
        bad = next((s for s in win if s[2] is False), None)
        return ok, (bad or win[-1])[1], det

    def verdicts(self):
        out = {}
        lat = {}
        for r in self.scored:   # latches first (open / place / ever_held events)
            if r["mode"] == "timescope" and r["scope"] in L2SEM_LATCHED:
                lat[id(r)] = self._latch(r["samples"], float(r["check"].get("hold_s") or 0.0), skip_start=True)
        for k, rs in self.bykey.items():
            opens = [r for r in rs if r.get("mode") == "timescope" and r["scope"] == "any_past_interval"]
            t_open = None if not opens or any(lat[id(r)] is None for r in opens) else max(lat[id(r)] for r in opens)
            for r in rs:
                if r.get("mode") == "timescope" and r["scope"] == "any_past_interval_after_open":
                    lat[id(r)] = None if t_open is None else self._latch(r["samples"], float(r["check"].get("hold_s") or 0.0), t_open, skip_start=True)
            places = [r for r in rs if r.get("mode") == "timescope" and r["scope"] == "any_past_interval_after_open"]
            t_place = None if t_open is None or not places or any(lat[id(r)] is None for r in places) \
                else max(lat[id(r)] for r in places)
            sc_ids = {id(x) for x in self.scored}
            for r in rs:
                if id(r) not in sc_ids:
                    continue
                c, h = r["check"], float(r["check"].get("hold_s") or 0.0)
                det = {"semantics": r["mode"], "keys_scored": r["unscored"]}
                t_after, after_why = None, None
                if r.get("after") is not None:   # event order: eligible once the latched check on that name latched
                    ev = [x for x in rs if x.get("mode") == "timescope" and x["scope"] in L2SEM_LATCHED
                          and r["after"] in ((x["check"].get("args") or {}).get("a"), (x["check"].get("args") or {}).get("b"))]
                    if not ev:
                        out[id(r)] = (None, None, {**det, "unmeasurable": f"after {r['after']!r}: no ever_held / any_past_interval check on it in {k}"})
                        continue
                    if any(lat.get(id(x)) is None for x in ev):
                        after_why = f"after {r['after']!r}: that event never happened"
                    else:
                        t_after = max(lat[id(x)] for x in ev)
                        det["after_t"] = round(t_after, 3)
                if after_why:
                    out[id(r)] = (False, r["samples"][-1][1] if r["samples"] else None, {**det, "not_eligible": after_why})
                    continue
                if r["mode"] == "timescope" and r["scope"] != "terminal":
                    tl = lat[id(r)]
                    best = [s[1] for s in r["samples"] if isinstance(s[1], (int, float))]
                    if not r["samples"] or all(s[2] is None for s in r["samples"]):
                        ok, val = None, None
                        det["unmeasurable"] = "no measurable sample"
                    else:
                        ok = tl is not None
                        val = r["samples"][-1][1] if not best else (max(best) if c.get("op") in (">=", ">") else min(best))
                    det.update(time_scope=r["scope"], latched_t=None if tl is None else round(tl, 3),
                               open_t=None if t_open is None else round(t_open, 3))
                    if r["scope"] == "any_past_interval_after_open" and t_open is None:
                        det["not_eligible"] = "never opened (an any_past_interval check of this list did not latch)"
                elif r["mode"] == "timescope":
                    t_el = None
                    if r["rotp"]:
                        if not opens or not places:
                            out[id(r)] = (None, None, {**det, "unmeasurable": "require_open_then_place without open / place checks in " + k})
                            continue
                        t_el = None if t_place is None else max(t_open, t_place, t_after or 0.0)
                        det.update(open_t=None if t_open is None else round(t_open, 3),
                                   place_t=None if t_place is None else round(t_place, 3))
                        if t_el is None:
                            out[id(r)] = (False, r["samples"][-1][1] if r["samples"] else None,
                                          {**det, "not_eligible": "open then place never happened"})
                            continue
                    if t_el is None and t_after is not None:
                        t_el = t_after
                    ok, val, d2 = self._window(r["samples"], h, t_el)
                    det.update(d2)
                else:
                    ok, val, d2 = self._window(r["samples"], h)
                    det.update(d2)
                    if r["mode"] == "observer":
                        ck = list(self.obs.checks().items()) if self.obs is not None else []
                        name, cv = ck[r["idx"]] if r["idx"] < len(ck) else (None, None)
                        det["observer_check"] = {name: cv}
                        if ok is True and cv is not True:
                            ok = False if cv is False else None
                        det["observer_counts"] = {k2: getattr(self.obs, k2) for k2 in
                                                  ("setting_presses", "start_presses", "opened", "propped", "ever_started")
                                                  if hasattr(self.obs, k2)}
                    if r["mode"] == "mechcount":
                        det.update(breaks=r["nb"], snaps=r["ns"])
                    first = next((s_ for s_ in r["samples"] if s_[2] is True), None)
                    t0 = self.t0 if self.t0 is not None else (r["samples"][0][0] if r["samples"] else 0.0)
                    if r["mode"] in ("observer", "maxhist") and first is not None and first[0] <= t0 + 1e-9 \
                            and not c.get("holds_at_start") and ok is not False:
                        # a history value already met before the routine began is the start state, not the operation
                        det["start_trivial"] = (f"met at t={first[0]:.3f} (value {first[1]}) before the routine started "
                                                f"(t={t0:.3f}) although holds_at_start is false")
                        ok = None
                if isinstance(val, float):
                    val = round(val, 6)
                out[id(r)] = (ok, val, det)
        # one observer carries shared state (ever_started, presses): if the start state met any of its checks, none
        # of its verdicts can be told apart from the start state -> no pass from it
        triv = [r for r in self.scored if r["mode"] == "observer" and "start_trivial" in out.get(id(r), (0, 0, {}))[2]]
        if triv:
            for r in self.scored:
                if r["mode"] == "observer" and id(r) in out and out[id(r)][0] is True:
                    ok_, val_, det_ = out[id(r)]
                    out[id(r)] = (None, val_, {**det_, "observer_start_contaminated":
                                               "the twin observer met " + ", ".join(str(x.get("predicate")) for x in triv)
                                               + " in the start state; its shared history cannot certify this check"})
        return out


class BudgetExceeded(BaseException):
    """--max-seconds / --max-wall ran out (BaseException so a routine's own `except Exception` cannot eat it)."""


class Sim:
    """Owns the PhysX stepping, the optional recorder and the optional eval hook."""

    def __init__(self, a, stage, physx, sim, hz, app=None):
        self.a, self.stage, self.physx, self.sim, self.app = a, stage, physx, sim, app
        self.dt, self.t, self.n = 1.0 / hz, 0.0, 0
        self.kin = []           # callables run before every physics step (gripper kinematic targets)
        self.ffmpeg = None
        self.annot = None
        self.render_every = max(1, round(hz / a.fps)) if a.record else 0
        self.frames = 0
        self.eval_mod, self.eval_log = None, []
        self.grippers = []    # for the palm-contact monitor
        self.finger_mon = None  # FingerForceMonitor
        self.deform_mon = None  # DeformableContactMonitor
        self.palm_every = int(getattr(a, "palm_check_every", 1) or 0)
        self.scene = None     # doab_eval.Scene (buttons/latches counted every step)
        self.l2_hist = []     # moved Level 2 checks with a history mode: measured every l2_every steps all run
        self.l2_every = 0
        self.l2sem = None     # L2Sem: moved checks' history / event keys, every physics step
        self.deadline = None  # (sim t, wall time) budget of the routine
        self.mech = None  # rss-mechanism runtime (seals/snaps re-form, latches), stepped with physics
        self.render_s = 0.0
        self._dbg = 0

    def step(self, n=1):
        for _ in range(int(n)):
            for f in self.kin:
                f(self.t + self.dt)
            self.sim.simulate(self.dt, self.t)
            self.sim.fetch_results()
            self.t += self.dt
            self.n += 1
            if self.finger_mon is not None:
                self.finger_mon.update(self.dt, self.t)
            if self.deform_mon is not None:
                self.deform_mon.update(self.n, self.t)
            if self.mech is not None and self.n % self.a.mech_every == 0:
                self.mech.step(self.t)
            if self.scene is not None:
                self.scene.on_step(self.t)
                if self.l2_hist and self.l2_every and self.n % self.l2_every == 0:
                    for _c in self.l2_hist:     # feeds doab_eval's history state (minimum_over_episode, ...)
                        try:
                            self.scene.measure(_c)
                        except Exception:  # noqa: BLE001
                            pass
                if self.l2sem is not None:
                    self.l2sem.on_step(self.t, self.n)
            if self.palm_every and self.n % self.palm_every == 0:
                for gr in self.grippers:
                    gr._monitor_palm(self.t)
            if self.deadline is not None and (self.t > self.deadline[0] or time.time() > self.deadline[1]):
                self.deadline = None
                raise BudgetExceeded()
            if self.render_every and self.n % self.render_every == 0:
                self.grab()
            if self.eval_mod and self.n % self.a.eval_every == 0:
                self.run_eval()

    # ---- recording ----
    def start_recording(self, cam_path, out_mp4):
        import carb
        import omni.replicator.core as rep
        # kit must never step physics itself (the harness owns stepping), even if replicator plays the timeline
        carb.settings.get_settings().set_bool("/app/player/playSimulations", False)
        w, h = self.a.res
        self.rp = rep.create.render_product(cam_path, (w, h))
        self.annot = rep.AnnotatorRegistry.get_annotator("rgb")
        self.annot.attach([self.rp])
        for _ in range(int(self.a.warmup)):
            self.app.update()
        self.ffmpeg = subprocess.Popen(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
             "-r", str(self.a.fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
             str(out_mp4)], stdin=subprocess.PIPE)
        self.grab()

    def grab(self):
        if self.ffmpeg is None:
            return
        t0 = time.time()
        if self.a.render_mode == "orchestrator":
            import omni.replicator.core as rep
            rep.orchestrator.step(rt_subframes=self.a.subframes, delta_time=0.0, pause_timeline=True)
        else:
            self.app.update()
        d = self.annot.get_data()
        if self._dbg < 3:
            self._dbg += 1
            print("[level2] frame data", type(d), getattr(d, "shape", None), flush=True)
        if d is not None and getattr(d, "size", 0):
            self.ffmpeg.stdin.write(d[:, :, :3].tobytes())
            self.frames += 1
        self.render_s += time.time() - t0

    def close(self):
        if self.ffmpeg:
            self.ffmpeg.stdin.close()
            self.ffmpeg.wait()

    # ---- eval hook (measures are someone else's module) ----
    def run_eval(self):
        f = getattr(self.eval_mod, "measure_all", None)
        if f is None:
            return
        ctx = dict(stage=self.stage, task=self.task, twin_dir=self.a.twin, bundle_dir=self.a.bundle, t=self.t,
                   physx=self.physx, manifest=self.manifest, world=self.world)
        try:
            params = inspect.signature(f).parameters
            if any(p.kind == p.VAR_KEYWORD for p in params.values()):
                kw = ctx
            else:
                kw = {k: v for k, v in ctx.items() if k in params}
            r = f(**kw)
        except Exception as e:  # never kill a run over a measure
            r = {"error": repr(e)}
        self.eval_log.append({"t": round(self.t, 4), "result": _jsonable(r)})


class World:
    """Read-only true state for planning, plus stepping."""

    def __init__(self, simobj, stage, physx, manifest, twin):
        self._s, self._stage, self._physx = simobj, stage, physx
        self.paths = {}
        names = set(manifest.get("objects") or [])
        from pxr import UsdPhysics
        for p in stage.Traverse():
            n = p.GetName()
            if n in names and str(p.GetPath()).startswith("/root") and n not in self.paths:
                self.paths[n] = str(p.GetPath())
        for n, prims in (manifest.get("_name_map") or {}).items():  # eval package: doab_info.json objects
            if prims and stage.GetPrimAtPath(prims[0]):
                self.paths[n] = prims[0]
        self.dynamic = {n for n, p in self.paths.items()
                        if stage.GetPrimAtPath(p).HasAPI(UsdPhysics.RigidBodyAPI)}
        self.regions = {}
        sp = Path(twin) / "scene.py" if twin else None
        if sp and sp.exists():
            for m in re.finditer(r"RegionSpec\(name='([^']+)',frame='([^']+)',xy_ranges=\(([^)]*)\),z_range=\(([^)]*)\)",
                                 sp.read_text()):
                xy = [float(v) for v in m.group(3).split(",")]
                z = [float(v) for v in m.group(4).split(",")]
                self.regions[m.group(1)] = {"frame": m.group(2), "lo": (xy[0], xy[1], z[0]), "hi": (xy[2], xy[3], z[1])}
        self._local_bounds = {}
        self._is_body = {}
        self.mechanisms = None
        self.scene = None

    def mechanism_state(self, name):
        """State of an rss mechanism (e.g. a seal 'open'/'closed') as the runtime tracks it."""
        return self.mechanisms.state(name) if self.mechanisms else None

    @property
    def t(self):
        return self._s.t

    def names(self):
        return sorted(self.paths)

    def step(self, n=1):
        self._s.step(n)

    def wait(self, seconds):
        self._s.step(max(1, round(seconds / self._s.dt)))

    def run_until_done(self, grippers=None, timeout=120.0):
        """Step physics until every given gripper (default: all) has finished its queued move/open/close."""
        gs = grippers if grippers is not None else self.grippers
        gs = [gs] if isinstance(gs, Gripper) else list(gs)
        n = 0
        while any(x.busy for x in gs) and n * self._s.dt < timeout:
            self._s.step(1)
            n += 1
        return not any(x.busy for x in gs)

    def points(self, name):
        """World collision points of an object (Nx3 numpy; a deformable's current simulated points) via doab_eval."""
        if self.scene is None:
            raise RuntimeError("world.points needs doab_eval (a twin with task checks)")
        return self.scene.points(name)

    def parallel(self, moves, timeout=120.0):
        """Run moves concurrently: [(gripper, pos, quat|None, speed|None), ...] -> steps until all are done."""
        for m in moves:
            gr, pos = m[0], m[1]
            gr.move_to(pos, m[2] if len(m) > 2 else None, m[3] if len(m) > 3 else None, wait=False)
        return self.run_until_done([m[0] for m in moves], timeout)

    def is_dynamic_collider(self, path):
        """A collider prim belongs to a dynamic (non-kinematic) rigid body."""
        c = self.__dict__.setdefault("_dyn_cache", {})
        if path not in c:
            from pxr import UsdPhysics
            prim, dyn = self._stage.GetPrimAtPath(path), False
            while prim and prim.GetPath() != prim.GetPath().absoluteRootPath:
                if prim.HasAPI(UsdPhysics.RigidBodyAPI):
                    dyn = not bool(UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get())
                    break
                prim = prim.GetParent()
            c[path] = dyn
        return c[path]

    def palm_clear(self, g, margin=0.001):
        """True when gripper g's palm touches no scene body (a palm contact invalidates the run)."""
        return not g.palm_contacts(margin)

    def overlap(self, center, half, quat=(0, 0, 0, 1), ignore=("/World/Doab",)):
        """Collider prim paths overlapping a box (read-only PhysX scene query), minus ``ignore`` prefixes."""
        from omni.physx import get_physx_scene_query_interface
        out = []
        get_physx_scene_query_interface().overlap_box(
            tuple(map(float, half)), tuple(map(float, center)), tuple(map(float, quat)),
            lambda h: (out.append(h.collision), True)[1], False)
        return sorted({c for c in out if not any(c.startswith(i) for i in ignore)})

    def path_clear(self, p0, p1, half=(0.06, 0.06, 0.06), ignore=("/World/Doab",), step=0.03):
        """True when a box of ``half`` extents swept from p0 to p1 touches nothing (bar ``ignore`` prefixes)."""
        n = max(1, math.ceil(math.dist(p0, p1) / step))
        for k in range(n + 1):
            c = tuple(a + (b - a) * k / n for a, b in zip(p0, p1))
            if self.overlap(c, half, ignore=ignore):
                return False
        return True

    def pose(self, name):
        """(pos xyz, quat xyzw) of an object's body frame, live from PhysX for dynamic bodies."""
        path = self.paths.get(name, name)
        if path not in self._is_body:
            from pxr import UsdPhysics
            pr = self._stage.GetPrimAtPath(path)
            self._is_body[path] = bool(pr) and pr.HasAPI(UsdPhysics.RigidBodyAPI)
        if self._is_body[path]:
            tf = self._physx.get_rigidbody_transformation(path)
            if tf and tf.get("ret_val"):
                return tuple(map(float, tf["position"])), tuple(map(float, tf["rotation"]))
        link = self._root_link(path)
        if link is not None:
            # an object named by its articulation root Xform (d40ab1d1 box_05 -> /root/Robots/Asset_5): the Xform is
            # never moved by PhysX, so follow its root link and carry the Xform frame along with it
            lpath, off = link
            tf = self._physx.get_rigidbody_transformation(lpath)
            if tf and tf.get("ret_val"):
                from pxr import Gf
                lq = tf["rotation"]
                lw = Gf.Matrix4d().SetRotate(Gf.Quatd(float(lq[3]), Gf.Vec3d(*map(float, lq[:3]))))
                lw.SetTranslateOnly(Gf.Vec3d(*map(float, tf["position"])))
                m = off * lw                       # X_world = X_in_link * L_world (row-vector convention)
                t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
                im = q.GetImaginary()
                return (t[0], t[1], t[2]), (im[0], im[1], im[2], q.GetReal())
        from pxr import UsdGeom
        m = UsdGeom.Xformable(self._stage.GetPrimAtPath(path)).ComputeLocalToWorldTransform(0)
        t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
        im = q.GetImaginary()
        return (t[0], t[1], t[2]), (im[0], im[1], im[2], q.GetReal())

    def _root_link(self, path):
        """For a non-rigid prim with ArticulationRootAPI: (root link path, Xform-in-link transform at rest) or None.
        Root link = the rigid descendant that is no internal joint's body1 (heaviest first on ties)."""
        c = self.__dict__.setdefault("_root_link_cache", {})
        if path in c:
            return c[path]
        c[path] = None
        try:
            from pxr import Usd, UsdGeom, UsdPhysics
            pr = self._stage.GetPrimAtPath(path)
            if not pr or pr.HasAPI(UsdPhysics.RigidBodyAPI) or not pr.HasAPI(UsdPhysics.ArticulationRootAPI):
                return None
            links, kids = [], set()
            for d in Usd.PrimRange(pr):
                if d.HasAPI(UsdPhysics.RigidBodyAPI):
                    ma = d.GetAttribute("physics:mass")
                    links.append((str(d.GetPath()), float(ma.Get() or 0.0) if ma and ma.HasAuthoredValue() else 0.0))
                if d.IsA(UsdPhysics.Joint):
                    kids.update(str(x) for x in UsdPhysics.Joint(d).GetBody1Rel().GetTargets())
            roots = sorted((x for x in links if x[0] not in kids), key=lambda x: -x[1]) or sorted(links, key=lambda x: -x[1])
            if not roots:
                return None
            lp = roots[0][0]
            xw = UsdGeom.Xformable(pr).ComputeLocalToWorldTransform(0)
            lw = UsdGeom.Xformable(self._stage.GetPrimAtPath(lp)).ComputeLocalToWorldTransform(0)
            c[path] = (lp, xw * lw.GetInverse())
        except Exception:  # noqa: BLE001
            c[path] = None
        return c[path]

    def bbox(self, name):
        """World AABB (lo, hi) of the object's geometry (colliders incl.) at its current pose."""
        from pxr import Usd, UsdGeom
        path = self.paths.get(name, name)
        if path not in self._local_bounds:
            prim = self._stage.GetPrimAtPath(path)
            cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
            r = cache.ComputeRelativeBound(prim, prim).ComputeAlignedRange()
            self._local_bounds[path] = (tuple(r.GetMin()), tuple(r.GetMax()))
        lo, hi = self._local_bounds[path]
        p, q = self.pose(name)
        pts = [G._add(p, G._rot(q, (x, y, z))) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        return tuple(min(c[i] for c in pts) for i in range(3)), tuple(max(c[i] for c in pts) for i in range(3))

    def local_extent(self, name):
        self.bbox(name)
        return self._local_bounds[self.paths.get(name, name)]

    def in_region(self, obj, region):
        """Centre-in-region test (as the task's containment predicate), True/False."""
        r = self.regions[region]
        fp, fq = self.pose(r["frame"])
        p, _ = self.pose(obj)
        rel = G._rot((-fq[0], -fq[1], -fq[2], fq[3]), tuple(a - b for a, b in zip(p, fp)))
        return all(r["lo"][i] <= rel[i] <= r["hi"][i] for i in range(3))

    def region_world(self, region):
        """Centre (world) and half extents of a named region (axis-aligned in its frame)."""
        r = self.regions[region]
        fp, fq = self.pose(r["frame"])
        c = tuple((a + b) / 2 for a, b in zip(r["lo"], r["hi"]))
        return G._add(fp, G._rot(fq, c)), tuple((b - a) / 2 for a, b in zip(r["lo"], r["hi"]))


class Gripper:
    def __init__(self, idx, path, simobj, physx, stage, pos, quat, cmdlog):
        self.idx, self.path, self._s, self._physx, self._stage = idx, path, simobj, physx, stage
        self.target_pos, self.target_quat = tuple(pos), tuple(quat)
        self._cmd = cmdlog
        from pxr import Gf, UsdPhysics
        self._Gf = Gf
        palm = stage.GetPrimAtPath(path + "/palm")
        self._tr, self._or = palm.GetAttribute("xformOp:translate"), palm.GetAttribute("xformOp:orient")
        self._drives = [UsdPhysics.DriveAPI(stage.GetPrimAtPath(f"{path}/joint_{s}"), "linear") for s in ("left", "right")]
        simobj.kin.append(self._apply)
        self._dirty = True
        self._plan = None          # iterator of per-step (pos, quat) targets; advanced on EVERY physics step
        self._plan_log = None
        self._hold_steps = 0       # open/close(wait=False): steps left before the gripper counts as done
        self.max_force = 80.0      # squeeze force (N per finger) used by close()
        self._closing = None       # ramped close target (half width) while closing / holding
        # grip mode: "hold" (default) = close at the ramp until the pads stop on something, then HOLD BY POSITION at
        # the contact half-width minus min(F/k, HOLD_MAX_IN): the pads press with up to ~F but can never creep deeper
        # (the old "squeeze" mode kept the target F/k inside the pads forever, so on light, depenetration-capped
        # bodies the pads sank in and could pass right through a small head or thin link)
        self._reg = None           # force-limited press/clamp regulator (press())
        self.grip_mode = "hold"
        self._held_at = None       # contact half-width when the hold engaged
        self.grip_events = []
        self.speed_default, self.ang_speed = 0.2, 1.5
        self.palm_stats = {"steps": 0, "first_t": None, "first_bodies": [], "bodies": {}, "max_penetration_m": 0.0,
                           "max_penetration_t": None, "static_bodies": {}, "static_max_penetration_m": 0.0,
                           "static_max_penetration_t": None}
        self._world = None

    @property
    def busy(self):
        return self._plan is not None or self._hold_steps > 0

    def _finger_half(self):
        tp, tq = self.tcp()
        a = self._physx.get_rigidbody_transformation(self.path + "/finger_left")["position"]
        b = self._physx.get_rigidbody_transformation(self.path + "/finger_right")["position"]
        ax = G._rot(tq, (0, 1, 0))
        return (sum((x - y) * z for x, y, z in zip(a, tp, ax)), -sum((x - y) * z for x, y, z in zip(b, tp, ax)))

    HOLD_MAX_IN = 0.003     # hold mode: the pads go at most this far past first contact
    HOLD_LAG = 0.003        # contact = the ramp target is this far inside both pads (they stopped following it)

    def _squeeze(self):
        # position-controlled close with a force limit: target never more than F/k inside the finger's position
        off = self.max_force / G.DRIVE_K
        if self.grip_mode == "hold" and self._held_at is not None:
            t = self._held_at - min(off, self.HOLD_MAX_IN)
            self._drives[0].GetTargetPositionAttr().Set(t)
            self._drives[1].GetTargetPositionAttr().Set(-t)
            return
        self._closing = max(-G.CLOSE_OVERTRAVEL, self._closing - G.CLOSE_SPEED * self._s.dt)
        hl, hr = self._finger_half()
        if (self.grip_mode == "hold" and hl - self._closing > self.HOLD_LAG and hr - self._closing > self.HOLD_LAG):
            self._held_at = (hl + hr) / 2
            self.grip_events.append({"t": round(self._s.t, 4), "contact_width": round(hl + hr, 5)})
            t = self._held_at - min(off, self.HOLD_MAX_IN)
            self._drives[0].GetTargetPositionAttr().Set(t)
            self._drives[1].GetTargetPositionAttr().Set(-t)
            return
        tl, tr = max(self._closing, hl - off), max(self._closing, hr - off)
        # the 2F-85's linkage keeps both fingers symmetric; two independent force drives would let the pair (and the
        # held object) float along the closing axis, so bias them back to centre (restoring 2*k*c, c = offset)
        c = (hl - hr) / 2
        tl, tr = tl - c, tr + c
        self._drives[0].GetTargetPositionAttr().Set(tl)
        self._drives[1].GetTargetPositionAttr().Set(-tr)

    def contact_force(self):
        """Total finger-pad contact force (N) on scene bodies in the last physics step (finger-force monitor)."""
        fm = getattr(self._s, "finger_mon", None)
        if fm is None:
            return 0.0
        lf = getattr(fm, "last_forces", {}) or {}
        return sum(lf.get(f"{self.path}/finger_{s}", 0.0) for s in ("left", "right"))

    def _regulate(self):
        r = self._reg
        F = self.contact_force()
        r["F_now"] = F
        dx = r["v"] * self._s.dt
        if F < 0.8 * r["F"]:
            if r["x"] < r["max"]:
                r["x"] = min(r["max"], r["x"] + dx)
            else:
                r["reached"] = True        # travel limit: nothing (stiff) there
        elif F > 1.2 * r["F"]:
            r["x"] = max(0.0, r["x"] - 2 * dx)
            r["over"] = r.get("over", 0) + 1
        else:
            r["reached"] = True
        self.target_pos = tuple(a + r["x"] * b for a, b in zip(r["p0"], r["d"]))
        self._dirty = True

    def press(self, direction, force, max_travel=0.01, speed=0.01, wait=True, timeout=4.0):
        """Force-limited fingertip press / clamp: from the current pose, advance the TCP along ``direction`` (world
        unit vector, e.g. the finger direction) at ``speed`` until the pads' contact force reaches ``force`` N
        (or ``max_travel`` m), then keep regulating the position so the contact force stays near ``force`` (backs off
        when it exceeds 1.2x). The clamp stays active, without making the gripper busy, until the next move_to /
        stop(). Close the fingers first for a fingertip press. Returns the contact force when wait=True."""
        n = math.sqrt(sum(c * c for c in direction)) or 1.0
        d = tuple(c / n for c in direction)
        self._plan = None
        self._reg = {"d": d, "p0": tuple(self.target_pos), "F": float(force), "x": 0.0, "max": float(max_travel),
                     "v": float(speed), "reached": False, "F_now": 0.0}
        self._cmd_issue("press", direction=d, force=force, max_travel=max_travel)
        if wait:
            k = 0
            while not self._reg["reached"] and k * self._s.dt < timeout:
                self._s.step(1)
                k += 1
            self._s.step(max(1, round(0.2 / self._s.dt)))
            self._log("press", force_n=round(self._reg["F_now"], 2), travel_m=round(self._reg["x"], 5),
                      reached=self._reg["reached"])
            return self._reg["F_now"]
        return None

    def _apply(self, _t):
        if self._closing is not None:
            self._squeeze()
        if self._reg is not None and self._plan is None:
            self._regulate()
        if self._hold_steps > 0:
            self._hold_steps -= 1
        if self._plan is not None:
            try:
                self.target_pos, self.target_quat = next(self._plan)
                self._dirty = True
            except StopIteration:
                self._plan = None
                if self._plan_log:
                    self._log(*self._plan_log[0], **self._plan_log[1], tcp=self.tcp()[0], width=self.width())
                    self._plan_log = None
        if not self._dirty:
            return
        p, q = self.target_pos, self.target_quat
        self._tr.Set(self._Gf.Vec3d(*p))
        self._or.Set(self._Gf.Quatd(q[3], q[0], q[1], q[2]))
        self._dirty = False

    def _log(self, cmd, **kw):
        self._cmd.append({"t": round(self._s.t, 4), "gripper": self.idx, "cmd": cmd, **_jsonable(kw)})

    def move_to(self, pos, quat=None, speed=None, wait=True):
        """Straight-line Cartesian move of the TCP. quat xyzw (None keeps orientation).
        wait=True blocks (stepping physics; other grippers' pending moves advance too); wait=False only queues it --
        then call world.run_until_done(...) / world.step(n)."""
        speed = speed or self.speed_default
        self._reg = None
        p0, q0 = self.target_pos, self.target_quat
        if self._plan is not None:  # replacing a running move: start from where it is now
            self._plan = None
        quat = G.qnorm(quat or q0)
        pos = tuple(float(v) for v in pos)
        L = math.dist(p0, pos)
        ang = G.qangle(q0, quat)
        # min-jerk timing: ``speed`` is the average speed (peak 1.9x); no step change in velocity, so a held
        # object is not shaken out of a friction grip when a move starts or stops
        n = max(1, math.ceil(L / (speed * self._s.dt)), math.ceil(ang / (self.ang_speed * self._s.dt)))

        def plan():
            for k in range(1, n + 1):
                v = k / n
                u = v * v * v * (10 - 15 * v + 6 * v * v)
                yield tuple(a + u * (b - a) for a, b in zip(p0, pos)), G.slerp(q0, quat, u)
        self._plan = plan()
        self._plan_log = (("move_to",), dict(pos=pos, quat=quat, speed=speed, wait=wait))
        self._cmd_issue("move_to", pos=pos, quat=quat, speed=speed, wait=wait)
        if wait:
            self.wait_done()

    def wait_done(self, timeout=120.0):
        n = 0
        while self.busy and n * self._s.dt < timeout:
            self._s.step(1)
            n += 1

    def stop(self):
        """Abort a running move or press/clamp (holds the current target)."""
        self._plan = None
        self._reg = None
        self._hold_steps = 0

    def _cmd_issue(self, cmd, **kw):
        self._cmd.append({"t": round(self._s.t, 4), "gripper": self.idx, "issue": cmd, **_jsonable(kw)})

    def _fingers(self, half):
        for d, sgn in zip(self._drives, (1, -1)):
            d.GetTargetPositionAttr().Set(sgn * half)

    def open(self, width=G.STROKE, wait=0.4):
        """Open to ``width`` (m). wait=seconds to block, or False/0 to return at once (busy for 0.5 s)."""
        self._closing = None
        self._held_at = None
        self._fingers(min(width, G.STROKE) / 2)
        self._finish_finger_cmd("open", wait)

    def close(self, wait=0.6, force=None, mode=None):
        """Close at 0.15 m/s per finger until the pads stall, then grip with ``force`` N per finger
        (default --max-force), held until open(). wait as for open().
        mode (default --grip-mode, "hold"): "hold" = hold by position at the contact width minus min(force/k, 3 mm)
        (no creep into the part); "squeeze" = the old constant-force squeeze (pads creep into light parts)."""
        if force is not None:
            self.max_force = float(force)
        if mode is not None:
            self.grip_mode = mode
        self._held_at = None
        self._closing = min(self._finger_half())
        self._finish_finger_cmd("close", wait)

    def _finish_finger_cmd(self, cmd, wait):
        if wait:
            self._s.step(round(float(wait) / self._s.dt))
            self._log(cmd, width=self.width())
        else:
            self._hold_steps = max(self._hold_steps, round(0.5 / self._s.dt))
            self._cmd_issue(cmd)

    def wait(self, seconds):
        self._s.step(max(1, round(seconds / self._s.dt)))

    # ---- palm-contact monitor: the palm is kinematic (unbounded force, passes through statics), so any palm
    # contact with a scene body makes the run invalid; finger contact is the legitimate channel ----
    PALM_SHRINK = (0.001, 0.002, 0.005, 0.01, 0.02)

    def _palm_box(self, inflate=0.0):
        tp, tq = self.tcp()
        c = G._add(tp, G._rot(tq, (0, 0, G.PALM_CENTER_Z)))
        return c, tuple(max(1e-4, h + inflate) for h in G.PALM_HALF), tq

    def palm_contacts(self, inflate=0.001):
        """Scene colliders (anything not under /World/Doab) touching this gripper's palm housing now."""
        c, h, q = self._palm_box(inflate)
        return self._world.overlap(c, h, q)

    def _monitor_palm(self, t):
        hits = self.palm_contacts()
        if not hits:
            return
        pm = self.palm_stats
        pm["steps"] += 1
        if pm["first_t"] is None:
            pm["first_t"] = round(t, 4)
            pm["first_bodies"] = hits[:8]
        for h in hits:
            pm["bodies"][h] = pm["bodies"].get(h, 0) + 1
        pen = 0.0  # lower bound: the deepest shrink of the housing box that still overlaps
        for d in self.PALM_SHRINK:
            c, hh, q = self._palm_box(-d)
            if self._world.overlap(c, hh, q):
                pen = d
            else:
                break
        if pen >= pm["max_penetration_m"]:
            pm["max_penetration_m"], pm["max_penetration_t"] = pen, round(t, 4)
        # static / kinematic colliders: PhysX reports no contact (no force) between them and the kinematic palm,
        # so the relaxed rule judges these by penetration depth instead
        static = [h for h in hits if not self._world.is_dynamic_collider(h)]
        if static:
            spen = 0.0
            for d in self.PALM_SHRINK:
                c, hh, q = self._palm_box(-d)
                if any(not self._world.is_dynamic_collider(x) for x in self._world.overlap(c, hh, q)):
                    spen = d
                else:
                    break
            for h in static:
                pm["static_bodies"][h] = max(pm["static_bodies"].get(h, 0.0), spen)
            if spen > pm["static_max_penetration_m"]:
                pm["static_max_penetration_m"], pm["static_max_penetration_t"] = spen, round(t, 4)

    def tcp(self):
        tf = self._physx.get_rigidbody_transformation(self.path + "/palm")
        return tuple(map(float, tf["position"])), tuple(map(float, tf["rotation"]))

    def width(self):
        """Current distance between the pad faces (m)."""
        a = self._physx.get_rigidbody_transformation(self.path + "/finger_left")["position"]
        b = self._physx.get_rigidbody_transformation(self.path + "/finger_right")["position"]
        return float(math.dist(a, b))

    def holding(self, min_width=0.004):
        """Closed on something: the pads stopped before meeting."""
        return self.width() > min_width


def _usd_children(stage, path):
    p = stage.GetPrimAtPath(path)
    return [str(c.GetPath()) for c in p.GetChildren()] if p else []


# volume_bind_pose: copied from level1.py 865888c0 (fixer 7d, level1_volbind.diff a5d62cb4) so old bundles get it here too
VOLUME_SIM_API = "OmniPhysicsVolumeDeformableSimAPI"
POSE_API = "OmniPhysicsDeformablePoseAPI"


def volume_bind_pose(stage, paths=None) -> dict:
    """Give each volume deformable (UsdGeom.TetMesh with OmniPhysicsVolumeDeformableSimAPI) a bind pose equal to its
    rest shape (OmniPhysicsDeformablePoseAPI, purposes ["bindPose"], points = omniphysics:restShapePoints), unless it
    already has one. Isaac 6.2 / omni.physx 110.4 embeds the rest shape in the bind pose; with none it uses the mesh's
    current points, i.e. the START shape, and rescales the rest shape uniformly by maxextent(points) / maxextent(rest)
    (fixer 7d repro, 2026-11-14: a folded wrist weight came back as its flat rest x0.549, J 0.16; a 0.8-scaled start
    kept 0.8 as its rest). With the bind pose = rest, the body keeps its own rest shape, size and mass and starts in
    the written shape. Rest shape, material and topology are not changed. Idempotent; paths=None: every volume body."""
    import numpy as np
    from pxr import Sdf

    done, skipped = [], {}
    prims = [stage.GetPrimAtPath(p) for p in paths] if paths is not None else list(stage.Traverse())
    for prim in prims:
        if not prim or not prim.IsValid() or VOLUME_SIM_API not in [str(s) for s in prim.GetAppliedSchemas()]:
            continue
        rest = prim.GetAttribute("omniphysics:restShapePoints")
        rest = rest.Get() if rest else None
        pts = prim.GetAttribute("points").Get() if prim.GetAttribute("points") else None
        if rest is None or pts is None or len(rest) != len(pts):
            skipped[str(prim.GetPath())] = "no rest shape with the points' count"
            continue
        names = [str(s)[len(POSE_API) + 1:] for s in prim.GetAppliedSchemas() if str(s).startswith(POSE_API + ":")]
        if any("bindPose" in (prim.GetAttribute(f"deformablePose:{n}:omniphysics:purposes").Get() or []) for n in names):
            continue
        # a graphics mesh under the body would need its own bind pose (the schema's rule): not ours to guess
        body = prim if "OmniPhysicsDeformableBodyAPI" in [str(s) for s in prim.GetAppliedSchemas()] else prim.GetParent()
        others = [c for c in _usd_children(stage, str(body.GetPath())) if c != str(prim.GetPath())
                  and stage.GetPrimAtPath(c).GetAttribute("points")]
        if others:
            skipped[str(prim.GetPath())] = f"other point-based meshes under the body: {others[:3]}"
            continue
        inst = "default" if "default" not in names else "rssbind"
        prim.AddAppliedSchema(f"{POSE_API}:{inst}")
        prim.CreateAttribute(f"deformablePose:{inst}:omniphysics:points", Sdf.ValueTypeNames.Point3fArray).Set(rest)
        prim.CreateAttribute(f"deformablePose:{inst}:omniphysics:purposes", Sdf.ValueTypeNames.TokenArray).Set(["bindPose"])
        r, q = np.asarray(rest, float), np.asarray(pts, float)
        done.append({"prim": str(prim.GetPath()), "parse_scale_avoided": round(
            float((q.max(0) - q.min(0)).max() / max((r.max(0) - r.min(0)).max(), 1e-12)), 4)})
    return {"bound": done, "skipped": skipped}


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, float):
        return round(x, 5) if math.isfinite(x) else str(x)
    if hasattr(x, "tolist"):
        return _jsonable(x.tolist())
    if isinstance(x, (int, str, bool)) or x is None:
        return x
    return repr(x)


YAM_HOME_REPORT = re.compile(r"\bYAM\b[^.\n]{0,120}?(?:\.\s+(?:It|They|The robot)\s+[^.\n]{0,20}?)?\breplac\w*\b[^.\n]{0,60}?"
                             r"\b(?:hands?|arms?|person|human|operator|worker|wearer|people)\b", re.I)


def yam_home(stage, sim_obj, world, twin, mode, log, target_deg=0.0, speed_dps=45.0, tol_deg=2.0, hold_s=3.0):
    """Scene setup (coordinator DECISION 2026-11-15, option A): in scenes where the YAM arm(s) stand in for the
    person's hands at the work site ('YAM replaces their hands' in the twin REPORT), move every YAM arm to its
    retracted joint pose (arm joints 1-6 at 0 deg, the folded pose at the j2/j3 lower limits) through its OWN joint
    drives before the floating gripper starts. Collisions stay on, nothing is teleported or removed; drive targets
    are ramped at speed_dps and the run then holds until every joint is within tol_deg. Fingers are not touched.
    Objects disturbed by the sweep are reported (yam_home.moved), not hidden."""
    from pxr import Gf, Usd, UsdGeom, UsdPhysics
    rep = {"mode": mode}
    txt = ""
    if twin and (Path(twin) / "REPORT.md").exists():
        txt = (Path(twin) / "REPORT.md").read_text(errors="replace")
    m = YAM_HOME_REPORT.search(txt)
    rep["report_match"] = m.group(0) if m else None
    if mode == "off" or (mode == "auto" and not m):
        rep["applied"] = False
        log["yam_home"] = rep
        return rep
    arms = {}
    rob = stage.GetPrimAtPath("/root/Robots")
    for root in (rob.GetChildren() if rob else []):
        if not root.HasAPI(UsdPhysics.ArticulationRootAPI):
            continue
        js = []
        for d in Usd.PrimRange(root):
            if d.IsA(UsdPhysics.RevoluteJoint) and re.search(r"joint[1-6]$", d.GetName()) \
                    and d.HasAPI(UsdPhysics.DriveAPI, "angular"):
                js.append(d)
        fingers = [d for d in Usd.PrimRange(root) if d.IsA(UsdPhysics.PrismaticJoint) and "finger" in d.GetName()]
        if len(js) >= 5 and fingers:
            arms[str(root.GetPath())] = sorted(js, key=lambda d: d.GetName())
    rep["arms"] = {a: [d.GetName() for d in js] for a, js in arms.items()}
    if not arms:
        rep["applied"] = False
        rep["why"] = "no YAM arm articulation (revolute joint1-6 with drives + fingers) under /root/Robots"
        log["yam_home"] = rep
        return rep

    def q_now(d):
        sc = sim_obj.scene
        if sc is not None:
            try:
                return math.degrees(sc.joint_position(None, str(d.GetPath()))[0])
            except Exception:  # noqa: BLE001
                pass
        return None

    p0 = {n: world.pose(n)[0] for n in sorted(world.dynamic)}
    drives, start = [], {}
    for a, js in arms.items():
        for d in js:
            dr = UsdPhysics.DriveAPI(d, "angular")
            t0 = dr.GetTargetPositionAttr().Get()
            q0 = q_now(d)
            if q0 is None:
                q0 = float(t0) if t0 is not None else 0.0
            lo_, hi_ = d.GetAttribute("physics:lowerLimit").Get(), d.GetAttribute("physics:upperLimit").Get()
            tgt = float(target_deg)
            if lo_ is not None and hi_ is not None:
                tgt = min(max(tgt, float(lo_)), float(hi_))
            drives.append((d, dr, q0, tgt))
            start[str(d.GetPath())] = {"q0_deg": round(q0, 2), "target_deg": round(tgt, 2),
                                       "authored_target": None if t0 is None else round(float(t0), 2)}
    span = max(abs(t - q) for _, _, q, t in drives)
    T = max(0.5, span / speed_dps)
    t_start = sim_obj.t
    n_ramp = max(1, round(T / sim_obj.dt))
    for i in range(1, n_ramp + 1):
        f = i / n_ramp
        for d, dr, q0, tgt in drives:
            dr.GetTargetPositionAttr().Set(float(q0 + (tgt - q0) * f))
        sim_obj.step(1)
    err = None
    n_hold = 0
    while n_hold * sim_obj.dt < hold_s:
        sim_obj.step(max(1, round(0.1 / sim_obj.dt)))
        n_hold += max(1, round(0.1 / sim_obj.dt))
        qs = [(q_now(d), tgt) for d, _, _, tgt in drives]
        if any(q is None for q, _ in qs):
            err = None
            continue
        err = max(abs(q - t) for q, t in qs)
        if err <= tol_deg:
            break
    for d, _, _, tgt in drives:
        start[str(d.GetPath())]["q_end_deg"] = None if q_now(d) is None else round(q_now(d), 2)
    # 2. the folded pose can still leave the wrist over the work site (bec580 g2: right wrist above the bag tray ->
    #    every bag_open_insert approach had no collision-free path). Turn joint1 (vertical base axis) to the yaw that
    #    puts the folded arm's links farthest from the scene objects; same ramp/hold, collisions on.
    rep["clear_yaw"] = {}
    yaw_drives = []
    boxes = []
    for n in sorted(world.dynamic):
        try:
            boxes.append((n, world.bbox(n)))
        except Exception:  # noqa: BLE001
            pass

    def link_pos(path):
        sc = sim_obj.scene
        try:
            return [float(v) for v in sc.pose(path)[0]]
        except Exception:  # noqa: BLE001
            return None

    def clear(pts):
        best = 9.0
        for _, (lo_, hi_) in boxes:
            for pt in pts:
                dd = math.sqrt(sum(max(lo_[i] - pt[i], pt[i] - hi_[i], 0.0) ** 2 for i in range(3)))
                best = min(best, dd)
        return best

    for a, js in arms.items():
        j1 = js[0]
        ax = (j1.GetAttribute("physics:axis").Get() or "Z") if j1.GetAttribute("physics:axis") else "Z"
        r = {"joint": str(j1.GetPath()), "axis": ax}
        rep["clear_yaw"][a] = r
        b1 = UsdPhysics.Joint(j1).GetBody1Rel().GetTargets()
        piv = link_pos(str(b1[0])) if b1 else None
        lk = []
        for d in list(js[2:]) + [f for f in Usd.PrimRange(stage.GetPrimAtPath(a))
                                  if f.IsA(UsdPhysics.PrismaticJoint) and "finger" in f.GetName()]:
            t1 = UsdPhysics.Joint(d).GetBody1Rel().GetTargets()
            lp = link_pos(str(t1[0])) if t1 else None
            if lp:
                lk.append(lp)
        q1 = q_now(j1)
        if piv is None or not lk or q1 is None or not boxes:
            r["why"] = "no pivot/link poses/joint state/objects"
            continue
        # joint1 axis is taken as world-vertical (local axis Z, base mounted upright); otherwise no yaw step
        lo_, hi_ = j1.GetAttribute("physics:lowerLimit").Get(), j1.GetAttribute("physics:upperLimit").Get()
        lo_ = -180.0 if lo_ is None else max(-180.0, float(lo_))
        hi_ = 180.0 if hi_ is None else min(180.0, float(hi_))
        c0 = clear(lk)
        best = (c0, 0.0)
        for dq in range(-180, 181, 10):
            qq = q1 + dq
            if dq == 0 or qq < lo_ + 2 or qq > hi_ - 2:
                continue
            c, sn = math.cos(math.radians(dq)), math.sin(math.radians(dq))
            pts = [[piv[0] + c * (x - piv[0]) - sn * (y - piv[1]), piv[1] + sn * (x - piv[0]) + c * (y - piv[1]), z]
                   for x, y, z in lk]
            cl = clear(pts)
            if cl > best[0] + 0.02 or (abs(cl - best[0]) <= 0.02 and best[1] != 0.0 and abs(dq) < abs(best[1])
                                       and cl >= best[0]):
                best = (cl, float(dq))
        r.update({"q1_deg": round(q1, 2), "clear_before_m": round(c0, 3), "dq_deg": best[1],
                  "clear_pred_m": round(best[0], 3)})
        # world direction of joint1 axis = body0 world rot * localRot0 * local axis
        sgn = None
        try:
            jj = UsdPhysics.Joint(j1)
            e = {"X": Gf.Vec3d(1, 0, 0), "Y": Gf.Vec3d(0, 1, 0), "Z": Gf.Vec3d(0, 0, 1)}[str(ax)]
            lr = jj.GetLocalRot0Attr().Get()
            if lr is not None:
                e = Gf.Rotation(Gf.Quatd(lr)).TransformDir(e)
            b0 = jj.GetBody0Rel().GetTargets()
            if b0:
                m0 = UsdGeom.Xformable(stage.GetPrimAtPath(b0[0])).ComputeLocalToWorldTransform(0)
                e = m0.TransformDir(e)
            e = e.GetNormalized()
            r["axis_world"] = [round(float(v), 3) for v in e]
            if abs(e[2]) > 0.95:
                sgn = 1.0 if e[2] > 0 else -1.0
        except Exception as ex:  # noqa: BLE001
            r["axis_err"] = str(ex)[:120]
        if sgn is None:
            r["why"] = "joint1 axis not world-vertical: yaw step skipped"
            continue
        if best[1] != 0.0:
            dr = UsdPhysics.DriveAPI(j1, "angular")
            yaw_drives.append((j1, dr, q1, q1 + sgn * best[1], r, lk))
    if yaw_drives:
        n_r = max(1, round(max(0.5, max(abs(t - q) for _, _, q, t, _, _ in yaw_drives) / speed_dps) / sim_obj.dt))
        for i in range(1, n_r + 1):
            f = i / n_r
            for d, dr, q0, tgt, _, _ in yaw_drives:
                dr.GetTargetPositionAttr().Set(float(q0 + (tgt - q0) * f))
            sim_obj.step(1)
        n_hold = 0
        while n_hold * sim_obj.dt < hold_s:
            sim_obj.step(max(1, round(0.1 / sim_obj.dt)))
            n_hold += max(1, round(0.1 / sim_obj.dt))
            qs = [(q_now(d), tgt) for d, _, _, tgt, _, _ in yaw_drives]
            if all(q is not None for q, _ in qs) and max(abs(q - t) for q, t in qs) <= tol_deg:
                break
        for d, _, _, tgt, r, _ in yaw_drives:
            qe = q_now(d)
            r["q1_end_deg"] = None if qe is None else round(qe, 2)
            start[str(d.GetPath())]["q_end_deg"] = r["q1_end_deg"]
            start[str(d.GetPath())]["target_deg"] = round(tgt, 2)
    p1 = {n: world.pose(n)[0] for n in p0}
    moved = {n: round(math.dist(p0[n], p1[n]), 4) for n in p0 if math.dist(p0[n], p1[n]) > 0.003}
    rep.update({"applied": True, "joints": start, "ramp_s": round(T, 2), "seconds": round(sim_obj.t - t_start, 2),
                "max_err_deg": None if err is None else round(err, 2),
                "reached": None if err is None else bool(err <= tol_deg), "moved": moved})
    log["yam_home"] = rep
    print(f"[level2] yam_home: {len(arms)} arm(s) -> {target_deg} deg in {rep['seconds']} s, max err "
          f"{rep['max_err_deg']} deg, objects moved >3 mm: {moved or 'none'}", flush=True)
    for a, r in rep["clear_yaw"].items():
        print(f"[level2] yam_home clear_yaw {a.rsplit('/', 1)[-1]}: joint1 {r.get('q1_deg')} + {r.get('dq_deg')} deg"
              f" -> {r.get('q1_end_deg')}; link clearance {r.get('clear_before_m')} -> {r.get('clear_pred_m')} m"
              f" (pred) {r.get('why') or ''}", flush=True)
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--twin", default=None)
    ap.add_argument("--task", default=None, help="eval package mode (no twin): task_rss.json")
    ap.add_argument("--info", default=None, help="eval package mode (no twin): doab_info.json")
    ap.add_argument("--routine", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--camera", default=None, help="manifest camera name (default: ego/first), or 'view34'")
    ap.add_argument("--grippers", type=int, default=1, choices=(1, 2, 3, 4))
    ap.add_argument("--max-force", type=float, default=15.0, help="squeeze force per finger (N); drive cap is 1.5x. Above ~25 N the pads creep into light exported bodies (depenetration-capped), see README")
    ap.add_argument("--pad-friction", type=float, default=1.0)
    ap.add_argument("--grip-mode", default="squeeze", choices=("hold", "squeeze"),
                    help="close(): hold = position-hold at contact width minus min(F/k, 3 mm) (default); "
                         "squeeze = old constant-force squeeze (pads creep into light exported bodies)")
    ap.add_argument("--fps", type=float, default=15.0)
    ap.add_argument("--res", type=lambda s: tuple(int(v) for v in s.split("x")), default=(640, 480))
    ap.add_argument("--warmup", type=int, default=30, help="render updates before the first frame")
    ap.add_argument("--render-mode", default="orchestrator", choices=("orchestrator", "update"))
    ap.add_argument("--subframes", type=int, default=1)
    ap.add_argument("--settle", type=float, default=0.3, help="seconds stepped before the routine starts")
    ap.add_argument("--eval", default=None, help="module with measure_all(); called every --eval-every steps")
    ap.add_argument("--eval-every", type=int, default=250)
    ap.add_argument("--gpu", type=int, default=None)
    ap.add_argument("--max-seconds", type=float, default=300.0, help="routine budget, simulated seconds")
    ap.add_argument("--max-wall", type=float, default=3600.0, help="routine budget, wall seconds")
    ap.add_argument("--doab-dir", default=str(HERE.parent), help="where doab_eval.py lives")
    ap.add_argument("--no-checks", action="store_true", help="skip the task.json success checks")
    ap.add_argument("--no-finger-monitor", action="store_true")
    ap.add_argument("--start-state", default=None,
                    help="level2op: JSON in Level 1 goal format (poses/joints/mechanisms) applied before the run")
    ap.add_argument("--judge-holding", action="store_true",
                    help="judge the checks while the grippers still hold (HOLD operations); park afterwards")
    ap.add_argument("--palm-rule", default="strict", choices=("strict", "relaxed"),
                    help="strict: no palm contact (default); relaxed: palm contact allowed within the finger force/speed caps")
    ap.add_argument("--deform-check-every", type=int, default=5, help="deformable contact monitor period (steps)")
    ap.add_argument("--palm-check-every", type=int, default=1, help="palm-contact monitor period (steps); 0 = off")
    ap.add_argument("--sample-dt", type=float, default=0.05, help="check sampling period in the hold window (s)")
    ap.add_argument("--mech-every", type=int, default=1, help="run the mechanism runtime every N physics steps")
    ap.add_argument("--no-mechanisms", action="store_true")
    ap.add_argument("--yam-home", choices=("auto", "on", "off"), default="auto",
                    help="retract YAM arms to joint pose 0 through their own drives before the routine (auto: when the twin REPORT says YAM replaces the hands)")
    ap.add_argument("--exporter", default=str(Path.home() / "rss/rss_real2sim_pipeline/rss_isaac_export"))
    a = ap.parse_args(argv)
    t_start = time.time()
    bundle = Path(a.bundle).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    eval_info = None
    if a.task or a.info:  # Isaac-native eval package: checks from task_rss.json, names from doab_info.json, 120 Hz
        if not (a.task and a.info):
            ap.error("--task and --info go together")
        sys.path.insert(0, a.doab_dir)
        import doab_eval as _de
        manifest, _checks, eval_info = _de.eval_package(bundle, Path(a.task), Path(a.info))
        manifest["_name_map"] = eval_info.get("pose_map") or {}
        task = {"success": {"checks": _checks}}
    else:
        manifest = json.loads((bundle / "manifest.json").read_text())
        task = json.loads((Path(a.twin) / "task.json").read_text()) if a.twin and (Path(a.twin) / "task.json").exists() else {}
    if a.gpu is not None:
        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)

    from isaacsim import SimulationApp
    app = SimulationApp({"headless": True, "width": a.res[0], "height": a.res[1]})
    log = {"bundle": str(bundle), "routine": str(Path(a.routine).resolve()), "grippers": a.grippers,
           "max_force_n": a.max_force, "pad_friction": a.pad_friction, "commands": [], "messages": []}
    rc = 0
    sim_obj = None
    try:
        from omni.physx import get_physx_interface, get_physx_simulation_interface
        from pxr import Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils

        stage_file = str(bundle / manifest["stage"])
        if a.record:
            import omni.usd
            ctx = omni.usd.get_context()
            ctx.open_stage(stage_file)
            for _ in range(5):
                app.update()
            stage = ctx.get_stage()
            stage_id = ctx.get_stage_id()
        else:
            stage = Usd.Stage.Open(stage_file)
            stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
        # gripper layer: an anonymous sublayer of the session layer (scene.usda is never edited or saved)
        glayer = Sdf.Layer.CreateAnonymous("doab_gripper")
        stage.GetSessionLayer().subLayerPaths.append(glayer.identifier)
        stage.SetEditTarget(Usd.EditTarget(stage.GetSessionLayer()))
        UsdGeom.Xform.Define(stage, "/World") if not stage.GetPrimAtPath("/World") else None
        start_applied = None
        info0 = None
        if a.start_state:  # level2op: a start state built from the scene's Level 1 goal (session layer only)
            sys.path.insert(0, a.doab_dir)
            import doab_eval as _de0
            import level1 as _l1
            info0 = eval_info if eval_info is not None else _de0.load_twin_info(Path(a.twin), bundle=bundle)
            pre0 = _de0.Scene(bundle, Path(a.twin) if a.twin else bundle, stage, twin_info=info0, physx=None,
                              manifest=manifest)
            start_goal = json.loads(Path(a.start_state).read_text())
            start_applied = _l1.apply_goal(stage, manifest, start_goal, pre0)
            log["start_state"] = {"file": str(Path(a.start_state).resolve()), "applied": start_applied}

        # parked poses: above the scene's dynamic objects, clear of everything
        lo, hi = [1e9] * 3, [-1e9] * 3
        bbc = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
        has_objects = bool(stage.GetPrimAtPath("/root/Objects"))
        for p in stage.Traverse():
            if not p.HasAPI(UsdPhysics.RigidBodyAPI):
                continue
            if has_objects and not str(p.GetPath()).startswith("/root/Objects"):
                continue
            if not has_objects and (str(p.GetPath()).startswith("/World/Doab")
                                    or UsdPhysics.RigidBodyAPI(p).GetKinematicEnabledAttr().Get()):
                continue
            r = bbc.ComputeWorldBound(p).ComputeAlignedRange()
            if r.IsEmpty():
                continue
            lo = [min(x, y) for x, y in zip(lo, r.GetMin())]
            hi = [max(x, y) for x, y in zip(hi, r.GetMax())]
        if hi[2] < -1e8:
            # park fix: no rigid body under /root/Objects (e.g. articulated objects under /root/Robots): use every
            # dynamic (non-kinematic) rigid body outside /World/Doab, else every collider -- the parks went to z=-1e9
            for only_dyn in (True, False):
                for p in stage.Traverse():
                    ps_ = str(p.GetPath())
                    if ps_.startswith("/World/Doab"):
                        continue
                    if only_dyn:
                        if not p.HasAPI(UsdPhysics.RigidBodyAPI) or UsdPhysics.RigidBodyAPI(p).GetKinematicEnabledAttr().Get():
                            continue
                    elif not p.HasAPI(UsdPhysics.CollisionAPI) or "ground" in ps_.lower():
                        continue
                    r = bbc.ComputeWorldBound(p).ComputeAlignedRange()
                    if r.IsEmpty():
                        continue
                    lo = [min(x, y) for x, y in zip(lo, r.GetMin())]
                    hi = [max(x, y) for x, y in zip(hi, r.GetMax())]
                if hi[2] > -1e8:
                    break
        cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
        ztop = hi[2] + 0.30
        offs = {1: [(0, 0)], 2: [(0, -0.25), (0, 0.25)], 3: [(0, -0.3), (0, 0), (0, 0.3)],
                4: [(-0.2, -0.25), (-0.2, 0.25), (0.2, -0.25), (0.2, 0.25)]}[a.grippers]
        parks = [(cx + dx, cy + dy, ztop) for dx, dy in offs]
        # park fix (2026-11-12, coordinator-approved; no guard change): a park pose whose gripper
        # footprint overlaps any collider (e.g. the scene's own robot arm above the objects) is raised above it
        from pxr import UsdPhysics as _UP
        _cols = []
        for p in stage.Traverse():
            if p.HasAPI(_UP.CollisionAPI) and not str(p.GetPath()).startswith("/World/Doab"):
                r = bbc.ComputeWorldBound(p).ComputeAlignedRange()
                if not r.IsEmpty():
                    _cols.append((list(r.GetMin()), list(r.GetMax())))
        _fix = []
        for i, (px, py, pz) in enumerate(parks):
            z = pz
            for _ in range(40):
                # gripper box around the TCP: fingers down to ~-0.06, palm up to ~+0.12; 0.1 m x 0.12 m footprint
                hit = [h for (l, h) in _cols if l[0] < px + 0.06 and h[0] > px - 0.06 and l[1] < py + 0.09
                       and h[1] > py - 0.09 and l[2] < z + 0.14 and h[2] > z - 0.07]
                if not hit:
                    break
                z = max(h[2] for h in hit) + 0.075
            if z != pz:
                _fix.append((i, round(pz, 3), round(z, 3)))
            parks[i] = (px, py, z)
        log["park_fix"] = _fix
        gpaths = []
        for i, pk in enumerate(parks):
            gp = f"/World/Doab/Gripper{i}"
            G.build(stage, glayer, gp, pk, (0, 0, 0, 1), max_force=a.max_force, pad_friction=a.pad_friction)
            gpaths.append(gp)
        glayer.Export(str(out / "doab_gripper_layer.usda"))

        try:  # crease (fixer 7b, user-approved 2026-11-14): a paper / cardboard sheet bent past its yield in the START
            # shape keeps the bend (rss_isaac_export/crease_runtime). PhysX takes a rest shape only when it parses the
            # stage, so this runs after the start pose is written and BEFORE attach_stage. Folds made live during the
            # run do not set (a live crease runtime is post-release). No-op until crease_runtime is deployed.
            sys.path.insert(0, str(Path.home() / "rss/rss_real2sim_pipeline"))
            from rss_isaac_export import crease_runtime as _crease
            _creased = _crease.apply_before_attach(stage)
            if _creased:
                log["creased"] = _creased
        except ImportError:
            pass
        try:  # volume deformables (fixer 7d / evaluator 2, 2026-11-14): with no bindPose Isaac rescales the rest shape to
            # the START shape; bind pose = rest keeps each body's own rest shape, size and mass. After the crease (which may
            # set rest shapes), BEFORE attach_stage. Authored on the session layer (edit target); idempotent.
            _vbp = volume_bind_pose(stage)
            log["volume_bind_pose"] = {"n": len(_vbp["bound"]), "rescale_avoided": {d["prim"]: d["parse_scale_avoided"]
                                       for d in _vbp["bound"] if abs(d["parse_scale_avoided"] - 1.0) > 1e-3},
                                       "skipped": _vbp["skipped"] or None}
        except Exception as exc:  # noqa: BLE001
            log.setdefault("errors", []).append(f"volume_bind_pose: {type(exc).__name__}: {exc}")
        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        sim.attach_stage(stage_id)
        hz = float(manifest.get("physics_hz") or 120)
        sim_obj = Sim(a, stage, physx, sim, hz, app)
        world = World(sim_obj, stage, physx, manifest, a.twin)
        sim_obj.world, sim_obj.task, sim_obj.manifest = world, task, manifest
        grippers = [Gripper(i, gp, sim_obj, physx, stage, pk, (0, 0, 0, 1), log["commands"])
                    for i, (gp, pk) in enumerate(zip(gpaths, parks))]
        for gr in grippers:
            gr.max_force = a.max_force
            gr.grip_mode = a.grip_mode
        world.grippers = grippers
        for gr in grippers:
            gr._world = world
        sim_obj.grippers = grippers
        if not a.no_finger_monitor:
            sim_obj.finger_mon = FingerForceMonitor(stage, physx, sim, grippers, sim_obj.dt)
            sim_obj.deform_mon = DeformableContactMonitor(stage, physx, grippers, sim_obj.dt, a.deform_check_every)
        if manifest.get("mechanisms") and not a.no_mechanisms:
            import mech_runtime
            sim_obj.mech = mech_runtime.MechanismRuntime(stage, manifest, physx, a.exporter, bundle)
            world.mechanisms = sim_obj.mech
            log["mechanisms_start"] = sim_obj.mech.report()
        checks = (task.get("success") or {}).get("checks") or []
        # checks moved out of Level 1 into task["level2_checks_<fixer>"] (held / history / event clauses): Level 2
        # measures and reports them (coordinator 2026-11-14: moved clauses must be scored, never dropped)
        moved = []
        for k in sorted(task):
            if not (k.startswith("level2_checks") and isinstance(task[k], list)):
                continue
            for e in task[k]:
                if not isinstance(e, dict):
                    continue
                if isinstance(e.get("check"), dict):
                    moved.append((k, e))
                elif isinstance(e.get("checks"), list):   # one predicate, several checks (fixer6b schema)
                    cs = [c for c in e["checks"] if isinstance(c, dict)]
                    for i, c in enumerate(cs):
                        moved.append((k, {**e, "check": c, "predicate": e.get("predicate") if len(cs) == 1
                                          else f"{e.get('predicate')}[{i}]", "predicate_base": e.get("predicate")}))
                else:   # reported, never dropped
                    moved.append((k, {**e, "check": {"measure": None, "args": {}, "unreadable_entry": True}}))
        de = scene = breaks = None
        l2_moved = []
        if (checks or moved) and (a.twin or eval_info) and not a.no_checks:
            sys.path.insert(0, a.doab_dir)
            import doab_eval as de
            if eval_info is not None:
                scene = de.Scene(bundle, bundle, stage, twin_info=eval_info, physx=physx, manifest=manifest)
            else:
                # the bundle-keyed twin info (its pose-matched name map), as doab_eval's Level 1 uses: without the
                # bundle there is no pose map and task names whose prims were renamed on export (pencil_box_1,
                # blue_box_1) did not resolve; it also overwrote the cache the start-state load had just written
                if info0 is None:
                    info0 = de.load_twin_info(Path(a.twin), bundle=bundle)
                scene = de.Scene(bundle, Path(a.twin), stage, twin_info=info0, physx=physx)
            sim_obj.scene = scene
            world.scene = scene  # world.scene.points(name) etc. (read-only)
            # moved checks: measurable now = every arg is read by doab_eval and any history mode is one it keeps
            # over the run; anything else (require_event, after, time_scope, min_breaks, ...) is reported unscored
            for k_, e_ in moved:
                c_ = e_["check"]
                m_, ar_ = c_.get("measure"), c_.get("args") or {}
                unread = list(de.unknown_args(m_, ar_)) + sorted(x for x in ar_ if x in de.HISTORY_ARGS)
                for x in ("min_breaks", "min_snaps"):          # mechanism_state extras doab_eval does not read
                    if (x in c_ or x in ar_) and x not in unread:
                        unread.append(x)
                if c_.get("unreadable_entry"):
                    unread.append("entry has no check / checks")
                h_ = ar_.get("history")
                if h_ and h_ not in ("minimum_over_episode", "minimum_while_near"):
                    unread.append(f"history:{h_}")
                l2_moved.append({"key": k_, "predicate": e_.get("predicate"), "clause": e_.get("clause"),
                                 "check": c_, "unscored": sorted(set(unread))})
            sim_obj.l2_hist = [r["check"] for r in l2_moved if not r["unscored"] and (r["check"].get("args") or {}).get("history")]
            sim_obj.l2_every = max(1, round(0.1 / sim_obj.dt))
            if any(r["unscored"] for r in l2_moved):
                try:
                    sim_obj.l2sem = L2Sem(l2_moved, scene, de, a.twin, sim_obj.dt)
                except Exception as exc:  # noqa: BLE001
                    log["l2sem_error"] = f"{type(exc).__name__}: {exc}"
                    sim_obj.l2sem = None
                if sim_obj.l2sem is not None:
                    log["l2sem"] = {"modes": {f"{r['key']}[{r.get('predicate')}]": r.get("mode") or ("unscored: " + r.get("why", ""))
                                              for r in sim_obj.l2sem.rows}, "observer_joints": sim_obj.l2sem.obs_joints}
            for name, state in ((start_applied or {}).get("device_states") or {}).items():
                if not scene.set_device_state(name, state):
                    log.setdefault("start_state_not_applied", []).append(name)
            if sim_obj.mech is not None:  # a seal/snap the runtime re-formed is no longer broken
                sim_obj.mech.set_on_form(lambda j: scene.broken_joints.discard(j))
        # PhysX joint breaks (breakForce / breakTorque): to the evaluator and to the mechanism runtime
        breaks = []
        try:
            from omni.physx.bindings._physx import SimulationEvent
            from pxr import PhysicsSchemaTools

            def _on(ev):
                if ev.type != int(SimulationEvent.JOINT_BREAK):
                    return
                try:
                    jp = ev.payload["jointPath"]
                    path = str(PhysicsSchemaTools.decodeSdfPath(jp[0], jp[1]))
                except Exception:  # noqa: BLE001
                    path = None
                breaks.append({"t": round(sim_obj.t, 4), "joint": path})
                if path and scene is not None:
                    scene.broken_joints.add(path)
                if path and sim_obj.mech is not None:
                    sim_obj.mech.joint_broken(path)
            _break_sub = physx.get_simulation_event_stream_v2().create_subscription_to_pop(_on)  # noqa: F841
        except Exception as exc:  # noqa: BLE001
            log["joint_break_events"] = f"unavailable: {exc}"
        log["parked"] = parks
        log["initial_poses"] = {n: world.pose(n) for n in sorted(world.dynamic)}
        if a.eval:
            import importlib.util
            spec = importlib.util.spec_from_file_location("doab_eval_hook", a.eval)
            sim_obj.eval_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(sim_obj.eval_mod)

        if a.record:
            cams = manifest.get("cameras") or []
            cam = a.camera or ("ego" if "ego" in cams else (cams[0] if cams else "view34"))
            cam_path = None
            if cam != "view34":
                for p in stage.Traverse():
                    if p.GetTypeName() == "Camera" and p.GetName() == cam:
                        cam_path = str(p.GetPath())
                        break
            if cam_path is None:  # a 3/4 view at the objects
                from pxr import Gf
                cam_path = "/World/Doab/view34"
                c = UsdGeom.Camera.Define(stage, cam_path)
                c.CreateFocalLengthAttr(18.0)
                c.CreateClippingRangeAttr(Gf.Vec2f(0.01, 100))
                tgt = Gf.Vec3d(cx, cy, (lo[2] + hi[2]) / 2)
                span = max(hi[0] - lo[0], hi[1] - lo[1], 1.0)
                eye = tgt + Gf.Vec3d(-0.9 * span, -0.9 * span, 0.9 * span)
                m = Gf.Matrix4d().SetLookAt(eye, tgt, Gf.Vec3d(0, 0, 1)).GetInverse()
                UsdGeom.Xformable(c).AddTransformOp().Set(m)
            log["camera"] = cam_path
            sim_obj.start_recording(cam_path, out / "take.mp4")

        try:
            _yh = yam_home(stage, sim_obj, world, a.twin, a.yam_home, log)
            if _yh.get("applied"):     # the start the routine sees is the one after the retract
                log["initial_poses_before_yam_home"] = log["initial_poses"]
                log["initial_poses"] = {n: world.pose(n) for n in sorted(world.dynamic)}
        except BudgetExceeded:
            raise
        except Exception as exc:  # noqa: BLE001
            log.setdefault("errors", []).append(f"yam_home: {type(exc).__name__}: {exc}")
            log["yam_home"] = {"applied": False, "error": f"{type(exc).__name__}: {exc}"}
        sim_obj.step(round(a.settle / sim_obj.dt))
        t_routine = time.time()
        if sim_obj.l2sem is not None:
            sim_obj.l2sem.t0 = sim_obj.t     # the start state ends here (after settle, before the routine)
        env = {"grippers": grippers, "g": grippers[0], "world": world, "run_until_done": world.run_until_done,
               "parallel": world.parallel, "yaw_quat": G.yaw_quat,
               "quat_yaw_deg": G.quat_yaw_deg, "math": math, "STROKE": G.STROKE,
               "log": lambda *m: (log["messages"].append(" ".join(map(str, m))), print("[routine]", *m, flush=True)),
               "__name__": "__routine__"}
        sim_obj.deadline = (sim_obj.t + a.max_seconds, time.time() + a.max_wall)
        log["budget_exceeded"] = False
        try:
            exec(compile(Path(a.routine).read_text(), str(a.routine), "exec"), env)
            log["routine_ok"] = True
        except BudgetExceeded:
            log["routine_ok"] = False
            log["budget_exceeded"] = True
            print(f"[level2] routine budget exceeded at t={sim_obj.t:.2f}s", flush=True)
        except Exception:
            log["routine_ok"] = False
            log["routine_error"] = traceback.format_exc()
            print(log["routine_error"], flush=True)
            rc = 2
        sim_obj.deadline = None
        log["routine_end_t"] = round(sim_obj.t, 4)
        # ---- judge: grippers open and park clear, then sample every check over max(hold_s) + 0.5 s ----
        result = {"embodiment": f"floating_parallel_gripper_2f85x{a.grippers}", "grippers": a.grippers,
                  "routine_ok": log["routine_ok"], "budget_exceeded": log["budget_exceeded"]}
        # --judge-holding (2026-11-13, level2gap HOLD operations: the task's final state is a held object): the
        # grippers keep what they hold through the judge window and park only afterwards. Guards are unchanged.
        _park_after = bool(getattr(a, "judge_holding", False))
        log["judge_holding"] = _park_after
        if not _park_after:
            for gr in grippers:
                gr.stop()
                gr.open(wait=False)
            sim_obj.step(round(0.4 / sim_obj.dt))
            # park fix: the way up / over to the park pose is collision-checked (palm + pads box); a gripper whose way
            # is blocked (e.g. a robot arm overhead) stays where it is, open, instead of driving through it
            _stay = []
            for gr, pk in zip(grippers, parks):
                cur = gr.target_pos
                up = (cur[0], cur[1], max(cur[2], pk[2]))
                if world.path_clear(cur, up, half=(0.05, 0.08, 0.06)) and world.path_clear(up, pk, half=(0.05, 0.08, 0.06)):
                    gr.move_to(up, speed=0.5, wait=False)
                else:
                    _stay.append(gr)
            world.run_until_done(timeout=10)
            for gr, pk in zip(grippers, parks):
                if gr not in _stay:
                    gr.move_to(pk, (0, 0, 0, 1), speed=0.5, wait=False)
            world.run_until_done(timeout=15)
            log["park_stayed"] = [grippers.index(g_) for g_ in _stay]

        _l2m = l2_moved or [{"key": k_, "predicate": e_.get("predicate"), "clause": e_.get("clause"), "check": e_["check"],
                              "unscored": ["no doab_eval scene in this run"]} for k_, e_ in moved]
        l2_meas = [r["check"] for r in _l2m if not r["unscored"]]
        hold = max([float(c.get("hold_s") or 0.0) for c in checks + l2_meas] or [0.0]) + 0.5
        every = max(1, round(a.sample_dt / sim_obj.dt))
        tracker = de.HoldTracker(checks) if scene is not None and checks else None
        tracker2 = de.HoldTracker(l2_meas) if scene is not None and l2_meas else None
        finite = True
        t_judge0 = sim_obj.t
        for k in range(round(hold / sim_obj.dt) + 1):
            if k:
                sim_obj.step(1)
            if k % every == 0:
                if tracker is not None or tracker2 is not None:
                    scene.sample(sim_obj.t)
                if tracker is not None:
                    tracker.add(sim_obj.t, scene.measure_all(checks))
                if tracker2 is not None:
                    tracker2.add(sim_obj.t, scene.measure_all(l2_meas))
                for nme in world.dynamic:
                    p_, q_ = world.pose(nme)
                    if not all(math.isfinite(v) for v in (*p_, *q_)):
                        finite = False
        recs = tracker.verdict() if tracker is not None else []
        if _park_after:                       # judged while holding: now open and lift clear (no more sampling)
            for gr in grippers:
                gr.stop()
                gr.open(wait=False)
            sim_obj.step(round(0.4 / sim_obj.dt))
            for gr in grippers:
                cur = gr.target_pos
                if world.path_clear(cur, (cur[0], cur[1], cur[2] + 0.1), half=(0.05, 0.08, 0.06)):
                    gr.move_to((cur[0], cur[1], cur[2] + 0.1), speed=0.3, wait=False)
            world.run_until_done(timeout=10)
        result["checks"] = [{"check": r["check"], "value": r["value"], "pass": r["pass"], "detail": r.get("detail"),
                             **{k: r[k] for k in ("window_min", "window_max", "unmeasurable") if k in r}}
                            for r in recs]
        result["checks_pass"] = all(r["pass"] is True for r in recs) if recs else None
        result["finite"] = finite
        result["pass"] = bool(result["checks_pass"]) and finite
        result["judge_window_s"] = [round(t_judge0, 3), round(sim_obj.t, 3)]
        if _l2m:
            v2 = iter(tracker2.verdict() if tracker2 is not None else [])
            sem = sim_obj.l2sem.verdicts() if sim_obj.l2sem is not None else {}
            rows = []
            for r in _l2m:
                if id(r) in sem:
                    ok_, val_, det_ = sem[id(r)]
                    rows.append({**{k: r[k] for k in ("key", "predicate", "clause", "check")}, "pass": ok_,
                                 "value": val_, "detail": det_, "semantics": det_.get("semantics")})
                elif r["unscored"]:
                    rows.append({**{k: r[k] for k in ("key", "predicate", "clause", "check")}, "pass": None,
                                 "value": None, "unscored_keys": r["unscored"],
                                 "detail": "not scored: " + (r.get("why") or "Level 2 has no semantics for these keys") + " (never assumed passed)"})
                else:
                    vr = next(v2)
                    rows.append({**{k: r[k] for k in ("key", "predicate", "clause", "check")}, "pass": vr["pass"],
                                 "value": vr["value"], "detail": vr.get("detail"),
                                 **{k: vr[k] for k in ("window_min", "window_max") if k in vr}})
            result["level2_checks"] = rows
            result["level2_checks_summary"] = {"n": len(rows), "pass": sum(x["pass"] is True for x in rows),
                                               "fail": sum(x["pass"] is False for x in rows),
                                               "unscored": sum(x["pass"] is None for x in rows)}
        result["joint_breaks"] = breaks
        if log.get("yam_home"):
            result["yam_home"] = log["yam_home"]
        if sim_obj.mech is not None:
            result["mechanisms"] = sim_obj.mech.report()
        log["routine_wall_s"] = round(time.time() - t_routine, 2)
        log["sim_s"] = round(sim_obj.t, 4)
        log["steps"] = sim_obj.n
        log["final_poses"] = {n: world.pose(n) for n in sorted(world.dynamic)}
        log["moved_m"] = {n: round(math.dist(log["initial_poses"][n][0], log["final_poses"][n][0]), 4)
                          for n in log["final_poses"]}
        log["regions"] = world.regions
        if sim_obj.mech is not None:
            log["mechanisms_end"] = sim_obj.mech.report()
        log["final_in_regions"] = {r: sorted(n for n in world.dynamic if world.in_region(n, r)) for r in world.regions}
        if sim_obj.eval_mod:
            sim_obj.run_eval()
            log["eval"] = sim_obj.eval_log
    except Exception:
        log["error"] = traceback.format_exc()
        print(log["error"], flush=True)
        rc = 1
    finally:
        if sim_obj:
            sim_obj.close()
            log["frames"] = sim_obj.frames
            log["render_wall_s"] = round(sim_obj.render_s, 2)
        log["total_wall_s"] = round(time.time() - t_start, 2)
        try:
            result  # noqa: B018
        except NameError:
            result = {"pass": False, "embodiment": f"floating_parallel_gripper_2f85x{a.grippers}",
                      "grippers": a.grippers, "checks": []}
        # ---- validity under both palm rules (strict: no palm contact at all; relaxed: palm contact allowed with
        # force <= max(60 N, 5x weight) for >0.1 s, closing <= 0.3 m/s, and < STATIC_PEN_MAX into static/deformable)
        strict, relaxed = [], []
        if sim_obj and sim_obj.grippers:
            pcs = {f"gripper{gr.idx}": gr.palm_stats for gr in sim_obj.grippers}
            touched = {k: v for k, v in pcs.items() if v["steps"]}
            first = min((v["first_t"] for v in touched.values()), default=None)
            result["palm_contacts"] = {
                "count_steps": sum(v["steps"] for v in pcs.values()), "first_t": first,
                "bodies": sorted({b for v in pcs.values() for b in v["bodies"]}),
                "max_penetration_m_lower_bound": max((v["max_penetration_m"] for v in pcs.values()), default=0.0),
                "static_max_penetration_m_lower_bound": max((v["static_max_penetration_m"] for v in pcs.values()),
                                                            default=0.0),
                "check_every_steps": sim_obj.palm_every, "per_gripper": pcs}
            if touched:
                strict.append(f"palm (kinematic) touched scene bodies at t={first}s: "
                              + ", ".join(result["palm_contacts"]["bodies"][:5]))
            for k, v in pcs.items():
                if v["static_max_penetration_m"] >= STATIC_PEN_MAX:
                    deep = sorted(b for b, d in v["static_bodies"].items() if d >= STATIC_PEN_MAX)
                    relaxed.append(f"t={v['static_max_penetration_t']}s: palm of {k} went >= "
                                   f"{v['static_max_penetration_m']} m into static/kinematic {', '.join(deep[:4])}")
        if sim_obj and sim_obj.finger_mon is not None:
            fm = sim_obj.finger_mon
            result["finger_force_peak_n"] = fm.sustained_peak["force_n"]  # held over 0.1 s (what is judged)
            result["finger_force_peak"] = fm.sustained_peak
            result["finger_force_raw_peak"] = fm.raw_peak                  # single-step contact-report maximum
            result["finger_force_raw_peak_series"] = fm.peak_series
            result["finger_violations"] = fm.violations
            result["finger_contact_steps"] = fm.steps_with_contact
            result["palm_force_peak_n"] = fm.palm_sustained_peak["force_n"]
            result["palm_force_peak"] = fm.palm_sustained_peak
            result["palm_force_raw_peak"] = fm.palm_raw_peak
            result["palm_force_violations"] = fm.palm_violations
            for v in fm.violations:
                r = (f"t={v['t']}s: finger {v['finger'].rsplit('/', 1)[-1]} pushed {v['body']} with >= "
                     f"{v['force_n_min_over_window']} N for {v['window_s']} s (limit {v['limit_n']} N)"
                     if v["type"] == "finger_force" else
                     f"t={v['t']}s: finger {v['finger'].rsplit('/', 1)[-1]} closed on {v['body']} at "
                     f"{v['closing_m_s']} m/s (limit {v['limit_m_s']} m/s) while in contact")
                strict.append(r)
                relaxed.append(r)
            for v in fm.palm_violations:
                relaxed.append(
                    f"t={v['t']}s: palm pushed {v['body']} with >= {v['force_n_min_over_window']} N for "
                    f"{v['window_s']} s (limit {v['limit_n']} N)" if v["type"] == "palm_force" else
                    f"t={v['t']}s: palm closed on {v['body']} at {v['closing_m_s']} m/s (limit {v['limit_m_s']} m/s)")
        dm = sim_obj.deform_mon if sim_obj else None
        if dm is not None:
            result["deformable_contact_monitoring"] = bool(dm.readable)
            result["deformables_monitored"] = sorted(dm.prims)
            result["deformable_contacts"] = {"palm": dm.palm, "pads": dm.pads, "violations": dm.violations,
                                             "check_every_steps": dm.every,
                                             "pad_force_measured": False}
            if dm.palm["samples"]:
                r = (f"t={dm.palm['first_t']}s: palm (kinematic) touched deformable(s) "
                     + ", ".join(sorted(dm.palm["bodies"])) + f" (max depth {round(dm.palm['max_depth_m'], 4)} m)")
                strict.append(r)
                if dm.palm["max_depth_m"] >= STATIC_PEN_MAX:
                    relaxed.append(r)
            for v in dm.violations:
                r = (f"t={v['t']}s: finger {v['finger'].rsplit('/', 1)[-1]} closed on deformable "
                     f"{v['body']} at {v['closing_m_s']} m/s (limit {v['limit_m_s']} m/s)")
                strict.append(r)
                relaxed.append(r)
        else:
            result["deformable_contact_monitoring"] = False
        monitored = bool(sim_obj and sim_obj.grippers and sim_obj.palm_every)
        result["valid_strict"] = (not strict) if monitored else None
        result["valid_relaxed"] = (not relaxed) if (monitored and sim_obj.finger_mon is not None) else None
        result["invalid_reasons_strict"], result["invalid_reasons_relaxed"] = strict, relaxed
        result["palm_rule"] = a.palm_rule
        result["grip_mode"] = a.grip_mode
        result["grip_holds"] = [len(gr.grip_events) for gr in ((sim_obj.grippers if sim_obj else None) or [])]
        reasons = strict if a.palm_rule == "strict" else relaxed
        result["valid"] = result["valid_strict"] if a.palm_rule == "strict" else result["valid_relaxed"]
        result["valid_reason"] = ("; ".join(reasons[:3]) + (f" (+{len(reasons) - 3} more)" if len(reasons) > 3 else "")
                                  if reasons else f"no violations ({a.palm_rule} palm rule)")
        result["invalid_reasons"] = reasons
        if log.get("error"):
            result["valid"], result["valid_reason"] = None, "run error"
            result.setdefault("invalid_reasons", []).append("run error")
            result["error"] = log["error"][-3000:]
            result["pass"] = False
        if log.get("start_state"):
            result["start_state"] = {"file": log["start_state"]["file"],
                                     "meta": (json.loads(Path(log["start_state"]["file"]).read_text()).get("_meta"))}
        result["wall_s"] = log["total_wall_s"]
        result["sim_s"] = round(sim_obj.t, 4) if sim_obj else None
        (out / "level2_result.json").write_text(json.dumps(_jsonable(result), indent=1))
        print("[level2] RESULT " + json.dumps({k: result.get(k) for k in ("pass", "checks_pass", "finite", "wall_s",
                                                                           "level2_checks_summary") if k in result or k != "level2_checks_summary"}
              | {"checks": [(c["check"].get("measure"), (c["check"].get("args") or {}).get("a"), c["value"], c["pass"])
                            for c in result.get("checks", [])]}, default=str), flush=True)
        (out / "level2_log.json").write_text(json.dumps(_jsonable(log), indent=1))
        print(f"[level2] wrote {out / 'level2_log.json'} rc={rc} wall={log['total_wall_s']}s", flush=True)
        app.close()
    return rc


if __name__ == "__main__":
    sys.exit(main())
