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

Latches use the exporter's own ``latch_runtime.LatchController`` (loaded if present). Not handled (reported):
``stick`` (bonds are deformable attachments), ``screw``, and soft (deformable) attachment toggles.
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


class MechanismRuntime:
    def __init__(self, stage, manifest, physx, exporter_dir=None, bundle_dir=None):
        self.stage, self.physx = stage, physx
        self.mechs, self.unsupported, self.latches = {}, {}, None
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
            if typ in ("stick", "screw") or (params.get("soft") or {}).get("attachment"):
                self.unsupported[name] = f"type {typ}: not handled by this runtime (soft attachment / screw)"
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

    def set_on_form(self, fn):
        """fn(joint_path) when a unit re-forms (e.g. to clear doab_eval's broken-joint record)."""
        for m in self.mechs.values():
            for u in m["units"]:
                u.on_form = fn

    def _pose(self, path):
        got = self.physx.get_rigidbody_transformation(path)
        if got and got.get("ret_val"):
            return tuple(map(float, got["position"])), tuple(map(float, got["rotation"]))
        m = self._UsdGeom.Xformable(self.stage.GetPrimAtPath(path)).ComputeLocalToWorldTransform(0)
        t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
        return (t[0], t[1], t[2]), (*q.GetImaginary(), q.GetReal())

    def step(self, t):
        for m in self.mechs.values():
            for u in m["units"]:
                if m["has_trigger"] or u.joined:
                    u.step(self._pose, t)
        if self.latches:
            self.latches.step(self._latch_pose, t)

    def state(self, name):
        if self.latches and name in getattr(self.latches, "items", {}):
            return self.latches.state(name)
        m = self.mechs[name]
        return m["joined"] if all(u.joined for u in m["units"]) else m["free"]

    def report(self):
        out = {n: {"type": m["type"], "state": self.state(n), "units_joined": sum(u.joined for u in m["units"]),
                   "units": len(m["units"]), "events": [e for u in m["units"] for e in u.events]}
               for n, m in self.mechs.items()}
        if self.latches:
            for n in self.latches.items:
                out[n] = {"type": "latch", "state": self.latches.state(n)}
        return {"mechanisms": out, "unsupported": self.unsupported}
