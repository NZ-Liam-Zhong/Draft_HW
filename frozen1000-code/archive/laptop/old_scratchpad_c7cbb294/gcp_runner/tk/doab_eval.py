"""Measure a RoboSimStudio task.json's success checks on an exported Isaac bundle (PhysX attached).

Import inside Isaac Sim's python after the bundle's stage is open (and, for a live run, attached to PhysX with
``get_physx_simulation_interface().attach_stage``)::

    scene = Scene(bundle_dir, twin_dir, stage)
    scene.on_step(t)            # every physics step: buttons / latches count presses (cheap)
    scene.sample(t)             # every sample: caches origins for speed
    scene.measure(check) -> {"value", "pass", "detail"};  scene.measure_all(checks)
    HoldTracker(checks)         # hold_s windows over many samples

Names: an object name is the shallowest prim with that name under the stage (``/root/Objects``, ``/root/Static``
first); the embodiment name (twin_info ``robot``) is ``/root/Robots``; regions and cavities come from the twin's
scene.py via ``twin_info.json`` (written by twin_info.py with RoboSimStudio's venv); mechanisms come from the
manifest's rss-mechanism/1 descriptors.

A thing's *origin* is its rigid body's frame (PhysX pose); for an object prim that is not itself a rigid body, its
shallowest rigid-body descendant, else its USD world transform (static). Its *points* are its world collision
geometry (mesh vertices subsampled to <= 400; a Cube/other gprim collider gives its 8 bound corners), or, for a
deformable, its current simulated points.

MEASURE DEFINITIONS -- RoboSimStudio's own where it defines the measure
(robosimstudio/assetlib/vocabulary/regions.py, motion.py; domains/rigid/measures/regions.py, jaws.py):

* containment(a, b) [fraction]  -- RSS regions.py ``region_bounds`` + ``containment``: b's box is AXIS-ALIGNED IN
  WORLD AXES and translated by its frame's current origin (it does not rotate with the frame). b is a region
  (scene.py RegionSpec: xy_ranges / z_range relative to its frame object's origin; empty frame = the work-surface
  frame), an object (its cavity, else its local collision AABB, both offset from its origin the same way), or an
  inline ``{"ranges"|"xy_ranges", "z_range", "frame"?}``. A RIGID a tests its ORIGIN POINT only (0.0 or 1.0, as
  domains/rigid/measures/regions.py does); a deformable a gives the fraction of its points inside.
  ``detail.vertex_fraction`` also reports the fraction of a's collision points inside (extra, not judged).
* height(a[, b]) [m]  -- RSS motion.py ``body_height``: world z of a's origin (mean z of a deformable's points).
  With b (not in RSS): a's origin z minus the top z of b's points. The work-surface frame z is reported in detail
  (it is the cell's surface_frame: 0 for cell 'void', 0.75 for bench cells) -- RSS heights are WORLD z, so it is not
  subtracted.
* speed(a) [m/s]  -- RSS motion.py ``linear_speed``: |linear velocity| of a (mean over a deformable's points);
  here a finite difference of a's origin (or point mean) between the two latest samples. Angular excluded.
* distance(a, b) [m]  -- not in RSS's vocabulary: distance between the centres of a's and b's world collision
  AABBs. With a_points / b_points (indices into a's / b's full point arrays) and reduction centroid_distance: the
  distance between those points' centroids. ``detail.origin_distance`` reports origin-to-origin.
* upright(a) [cos]  -- not in RSS: dot(a's local +z axis in world, world +z).
* joint_position(a, joint) [rad | m]  -- not in RSS's vocabulary as such: the joint's coordinate, frame 1 in frame 0
  about (revolute, radians) or along (prismatic, metres) its axis, from the two bodies' current poses.
* hands_clear(a[, b]) [m]  -- RSS jaws.py ``hands_clear``: distance from a's origin to the NEAREST tool-centre point
  of any arm. TCP here = midpoint of the arm's two finger bodies (else its last link's origin): RSS's ee_offset is
  not in the bundle, so this is an approximation. If a is the embodiment itself (no part named): the minimum over
  every dynamic object under /root/Objects.
* mechanism_state(a) [state]  -- from the manifest descriptor of mechanism a:
  - snap / join (states[0] joined, states[-1] free): joined iff the joined state's joints are enabled, no break
    event was seen for them, and b's pose in a's frame is within 5 mm and 5 deg of ``params.rel_pose``; else free.
  - screw (seated / threaded / loose): seated iff seated joints enabled and pose within 5 mm / 5 deg of rel_pose;
    threaded iff threaded joints enabled, lateral offset <= 5 mm, tilt <= 5 deg, axial offset <= thread_len + 5 mm;
    else loose.
  - button / switch: from its key joint (rss_isaac_export/latch_runtime.py ``_Key``): momentary -> pressed while
    the key is past trigger_m, else released; ``params.latch`` true -> toggles through its states per press,
    counted every physics step from the run's start.
  - latch (awake / asleep): latch_runtime.py ``LatchController`` stepped every physics step; with args.sequence /
    min_presses its ``reading`` (``pending`` until met).
  - seal / stick (hold a deformable: no rigid mated pose) or any descriptor without rel_pose: the state whose
    joints are all enabled and unbroken, else the joint-free state (soft attachment flag reported in detail).
  No exporter controller implements snap/seal/screw ``triggers`` in Isaac (only latch_runtime.py exists), so
  those states change only by joint enables / PhysX breaks, never by parts coming within pos_tol_m.
  Anything else -> ``pass: null`` with the reason (never guessed).
* hold_s: a check passes only if it passes at every sample in its last hold_s window (``HoldTracker``).
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

POS_TOL_M = 5e-3
ROT_TOL_RAD = math.radians(5.0)
MAX_POINTS = 400
EXPORT_DIR_CANDIDATES = [os.path.expanduser("~/rss/rss_real2sim_pipeline/rss_isaac_export"),
                         str(Path(__file__).resolve().parent)]
RSS_PYTHON = os.path.expanduser("~/rss/robosimstudio/.venv/bin/python")


# ----------------------------------------------------------------------------------------------- small math
def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])


def qconj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]])


def qmat(q):
    x, y, z, w = np.asarray(q, float) / (np.linalg.norm(q) or 1.0)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def qangle(q0, q1):
    d = min(1.0, abs(float(np.dot(np.asarray(q0, float) / np.linalg.norm(q0), np.asarray(q1, float) / np.linalg.norm(q1)))))
    return 2.0 * math.acos(d)


def pose_inv(p, q):
    qi = qconj(q)
    return -qmat(qi) @ np.asarray(p, float), qi


def pose_mul(a, b):
    (pa, qa), (pb, qb) = a, b
    return np.asarray(pa, float) + qmat(qa) @ np.asarray(pb, float), qmul(qa, qb)


def gf_to_np(m):
    """A Gf.Matrix4d (row-vector convention) as a 4x4 column-vector numpy matrix."""
    return np.array([[m[i][j] for j in range(4)] for i in range(4)], float).T


def subsample(pts, n=MAX_POINTS):
    pts = np.asarray(pts, float).reshape(-1, 3)
    if len(pts) <= n:
        return pts
    return pts[np.linspace(0, len(pts) - 1, n).astype(int)]


OPS = {">=": lambda x, y: x >= y, "<=": lambda x, y: x <= y, ">": lambda x, y: x > y, "<": lambda x, y: x < y,
       "==": lambda x, y: x == y, "!=": lambda x, y: x != y}


def compare(value, op, target):
    if value is None:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return False
    try:
        return bool(OPS[op](value, target))
    except Exception:  # noqa: BLE001
        return None


class Unmeasurable(Exception):
    pass


# ----------------------------------------------------------------------------------------------- twin info
def load_twin_info(twin_dir: Path, cache: Path | None = None) -> dict:
    """twin_info.json beside the twin (or ``cache``), written by twin_info.py under RoboSimStudio's venv."""
    twin_dir = Path(twin_dir)
    for p in [cache, twin_dir / "twin_info.json", twin_dir.parent / "twin_info.json"]:
        if p and Path(p).exists():
            return json.loads(Path(p).read_text())
    out = cache or (twin_dir.parent / "twin_info.json")
    tool = Path(__file__).resolve().parent / "twin_info.py"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "CARB", "EXP_PATH", "ISAAC", "LD_PRELOAD"))}
    r = subprocess.run([RSS_PYTHON, str(tool), str(twin_dir), str(out)], capture_output=True, text=True, env=env,
                       timeout=300)
    if r.returncode != 0 or not Path(out).exists():
        raise RuntimeError(f"twin_info.py failed: {r.stderr[-2000:]}")
    return json.loads(Path(out).read_text())


# ----------------------------------------------------------------------------------------------- the scene
class Scene:
    def __init__(self, bundle_dir, twin_dir, stage, twin_info: dict | None = None, physx=None):
        from pxr import Usd, UsdGeom, UsdPhysics

        self.bundle, self.twin = Path(bundle_dir), Path(twin_dir)
        self.stage = stage
        self.manifest = json.loads((self.bundle / "manifest.json").read_text())
        self.info = twin_info if twin_info is not None else load_twin_info(self.twin)
        if physx is None:
            try:
                from omni.physx import get_physx_interface
                physx = get_physx_interface()
            except Exception:  # noqa: BLE001
                physx = None
        self.physx = physx
        self.t = 0.0
        self.prev, self.last = None, None  # (t, {name: origin}) samples for speed
        self.broken_joints: set[str] = set()
        # name index: shallowest prim per name, /root/Objects and /root/Static first
        self.index: dict[str, str] = {}
        rank = {}
        self.rigid: set[str] = set()
        self.deformables: dict[str, str] = {}  # body prim -> points prim
        self.colliders: list[str] = []
        for p in stage.Traverse():
            path = str(p.GetPath())
            depth = path.count("/") - (0 if path.startswith(("/root/Objects/", "/root/Static/")) else 0.5)
            name = p.GetName()
            if name not in self.index or depth < rank[name]:
                self.index[name], rank[name] = path, depth
            if p.HasAPI(UsdPhysics.RigidBodyAPI):
                self.rigid.add(path)
            if p.HasAPI(UsdPhysics.CollisionAPI):
                self.colliders.append(path)
            if "OmniPhysicsDeformableBodyAPI" in p.GetAppliedSchemas():
                if p.GetAttribute("points"):
                    self.deformables[path] = path
                else:
                    kids = [c for c in p.GetChildren() if any(a in c.GetAppliedSchemas() for a in (
                        "OmniPhysicsSurfaceDeformableSimAPI", "OmniPhysicsVolumeDeformableSimAPI"))]
                    self.deformables[path] = str((kids[:1] or [p])[0].GetPath())
        self.robot = self.info.get("robot")
        self.mech = {d["name"]: d for d in (self.manifest.get("mechanisms") or [])}
        self.surface = np.asarray((self.info.get("surface_frame") or [0, 0, 0])[:3], float)
        self._local_pts: dict[str, list] = {}
        self._parts: dict[str, list] = {}
        self.all_paths = [str(p.GetPath()) for p in stage.Traverse()]
        self._devices = None
        self._bbcache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), ["default", "render", "proxy", "guide"])

    # -------------------------------------------------------------------------------- poses / points
    def usd_pose(self, path):
        from pxr import UsdGeom

        prim = self.stage.GetPrimAtPath(path) if path and path != "/" else None
        if not prim:
            return np.zeros(3), np.array([0.0, 0.0, 0.0, 1.0])
        m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
        t, q = m.ExtractTranslation(), m.RemoveScaleShear().ExtractRotationQuat()
        return np.array([float(v) for v in t]), np.array([*map(float, q.GetImaginary()), float(q.GetReal())])

    def pose(self, path):
        """World (p, q xyzw): PhysX for a simulated rigid body / link, the USD xform otherwise."""
        if self.physx is not None and path in self.rigid:
            got = self.physx.get_rigidbody_transformation(path)
            if got and got.get("ret_val"):
                return np.array(got["position"], float), np.array(got["rotation"], float)
        return self.usd_pose(path)

    def parts_of(self, name: str) -> list:
        """Every prim that makes up a named thing, first = its frame.

        The prim named exactly so; else its asset's own body names (twin_info aliases); else the prims a flattened
        static compound became (``<name>_0 .. <name>_N``, numeric order); else manifest objects /
        body_poses_xyz_xyzw paths ending in the name. Several parts are treated as one object.
        """
        if not isinstance(name, str):
            raise Unmeasurable(f"name {name!r} is not a string")
        if name in self._parts:
            return self._parts[name]
        out = []
        if self.robot and name == self.robot:
            out = ["/root/Robots"]
        elif name.startswith("/"):
            out = [name] if self.stage.GetPrimAtPath(name) else []
        elif name in self.index:
            out = [self.index[name]]
        if not out:
            out = [self.index[a] for a in (self.info.get("aliases") or {}).get(name) or [] if a in self.index]
        if not out:
            import re

            pat = re.compile(r"^" + re.escape(name) + r"_(\d+)$")
            hits = [(int(m.group(1)), p) for p in self.all_paths for m in [pat.match(p.rsplit("/", 1)[-1])] if m]
            # only the shallowest level that has them (a compound's own parts, not a namesake's children)
            if hits:
                depth = min(p.count("/") for _, p in hits)
                out = [p for _, p in sorted(h for h in hits if h[1].count("/") == depth)]
        if not out:
            keys = list((self.manifest.get("body_poses_xyz_xyzw") or {}).keys())
            out = [k for k in keys if k.rsplit("/", 1)[-1] == name and self.stage.GetPrimAtPath(k)]
        if not out:
            raise Unmeasurable(f"no prim named {name!r} in the stage (nor {name}_N parts, aliases or manifest paths)")
        self._parts[name] = out
        return out

    def prim_of(self, name: str) -> str:
        return self.parts_of(name)[0]

    def body_of(self, name):
        """The rigid body that carries a named thing (itself, else its shallowest rigid descendant), or None."""
        path = self.prim_of(name)
        if path in self.rigid:
            return path
        kids = sorted((b for b in self.rigid if b.startswith(path + "/")), key=lambda b: (b.count("/"), b))
        return kids[0] if kids else None

    def deformable_of(self, name):
        for path in self.parts_of(name):
            for body, pts in self.deformables.items():
                if body == path or body.startswith(path + "/") or pts == path:
                    return pts
        return None

    def deform_points(self, pts_prim):
        prim = self.stage.GetPrimAtPath(pts_prim)
        pts = prim.GetAttribute("points").Get()
        if pts is None:
            raise Unmeasurable(f"{pts_prim}: points unreadable")
        from pxr import UsdGeom

        m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
        a = np.asarray(pts, float).reshape(-1, 3)
        return a @ m[:3, :3].T + m[:3, 3]

    def origin(self, name):
        d = self.deformable_of(name)
        if d is not None:
            return self.deform_points(d).mean(axis=0)
        b = self.body_of(name)
        parts = self.parts_of(name)
        if not b and len(parts) > 1:
            # a flattened static compound: its declared pose (twin_info), else its union box's bottom centre
            pose = ((self.info.get("bodies") or {}).get(name) or {}).get("pose")
            if pose:
                return np.asarray(pose[:3], float)
            lo, hi = self.aabb(name)
            return np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])
        return self.pose(b if b else parts[0])[0]

    def _body_of_path(self, path):
        if path in self.rigid:
            return path
        kids = sorted((b for b in self.rigid if b.startswith(path + "/")), key=lambda b: (b.count("/"), b))
        return kids[0] if kids else None

    def _collider_points_local(self, name):
        """Collision points of a single-part thing (``name``) or one prim path, in its carrying frame."""
        path = name if name.startswith("/") else self.prim_of(name)
        if path in self._local_pts:
            return self._local_pts[path]
        from pxr import UsdGeom

        frame = self._body_of_path(path) or path
        fp, fq = self.usd_pose(frame)
        inv = pose_inv(fp, fq)
        pts = []
        for c in self.colliders:
            if not (c == path or c.startswith(path + "/")):
                continue
            prim = self.stage.GetPrimAtPath(c)
            m = gf_to_np(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
            if prim.IsA(UsdGeom.Mesh) and prim.GetAttribute("points").Get() is not None:
                local = np.asarray(prim.GetAttribute("points").Get(), float).reshape(-1, 3)
            else:
                ext = UsdGeom.Boundable(prim).ComputeExtent(0) if prim.IsA(UsdGeom.Boundable) else None
                if not ext:
                    continue
                lo, hi = np.asarray(ext[0], float), np.asarray(ext[1], float)
                local = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            world = local @ m[:3, :3].T + m[:3, 3]
            pts.append((world - fp) @ qmat(fq))  # world -> frame-local: R^T (x - p)
        if not pts:  # no collider: the prim's bound corners
            rng = self._bbcache.ComputeWorldBound(self.stage.GetPrimAtPath(path)).ComputeAlignedRange()
            if rng.IsEmpty():
                raise Unmeasurable(f"{name}: no collision geometry and an empty bound")
            lo, hi = np.asarray(rng.GetMin(), float), np.asarray(rng.GetMax(), float)
            world = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
            pts.append((world - fp) @ qmat(fq))
        full = np.concatenate(pts)
        self._local_pts[path] = [frame, full, subsample(full)]
        return self._local_pts[path]

    def points(self, name, full=False):
        """World points: a deformable's current points, else its collision points at its current pose."""
        d = self.deformable_of(name)
        if d is not None:
            pts = self.deform_points(d)
            return pts if full else subsample(pts)
        out = []
        parts = self.parts_of(name)
        for path in parts:
            frame, allp, sub = self._collider_points_local(path)
            p, q = self.pose(frame)
            out.append((allp if full or len(parts) > 1 else sub) @ qmat(q).T + p)
        pts = np.concatenate(out)
        return pts if full or len(parts) == 1 else subsample(pts)

    def aabb(self, name):
        pts = self.points(name)
        return pts.min(axis=0), pts.max(axis=0)

    # -------------------------------------------------------------------------------- regions
    def box(self, b):
        """(lo, hi, how) world box of containment target b, RSS's region convention (world axes, origin offset)."""
        if isinstance(b, dict):
            xy = b.get("xy_ranges") or b.get("ranges")
            z = b.get("z_range", (0.0, 0.15))
            frame = b.get("frame", "")
            how = "inline"
        elif isinstance(b, str) and b in (self.info.get("regions") or {}):
            r = self.info["regions"][b]
            xy, z, frame, how = r["xy_ranges"], r.get("z_range", (0.0, 0.15)), r.get("frame", ""), "region"
        elif isinstance(b, str):
            cav = ((self.info.get("bodies") or {}).get(b) or {}).get("cavity")
            org = self.origin(b)
            if cav:
                lo, hi = np.asarray(cav[:3], float), np.asarray(cav[3:], float)
                return org + np.minimum(lo, hi), org + np.maximum(lo, hi), "cavity"
            if len(self.parts_of(b)) > 1:
                pts = self.points(b, full=True)
                return pts.min(axis=0), pts.max(axis=0), f"union_aabb_of_{len(self.parts_of(b))}_parts"
            frame, allp, _ = self._collider_points_local(b)
            return org + allp.min(axis=0), org + allp.max(axis=0), "local_aabb"
        else:
            raise Unmeasurable(f"containment target {b!r} not understood")
        origin = self.origin(frame) if frame else self.surface
        x0, y0, x1, y1 = (float(v) for v in xy)
        z0, z1 = (float(v) for v in z)
        lo = origin + np.array([min(x0, x1), min(y0, y1), min(z0, z1)])
        hi = origin + np.array([max(x0, x1), max(y0, y1), max(z0, z1)])
        return lo, hi, f"{how}:{frame or 'work_surface'}"

    # -------------------------------------------------------------------------------- devices (buttons, latches)
    def _export_mod(self, name):
        for d in [str(self.bundle)] + EXPORT_DIR_CANDIDATES:
            for fn in (f"{name}.py", f"rss_{name}.py"):
                if (Path(d) / fn).exists():
                    import importlib.util

                    spec = importlib.util.spec_from_file_location(f"_doab_{name}", Path(d) / fn)
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    return mod
        raise Unmeasurable(f"{name}.py not found")

    def devices(self):
        if self._devices is not None:
            return self._devices
        dev = {"latches": None, "buttons": {}, "errors": {}}
        if not any(d.get("type") in ("latch", "button", "switch") for d in self.mech.values()):
            self._devices = dev
            return dev
        try:
            lr = self._export_mod("latch_runtime")
        except Unmeasurable as exc:
            dev["errors"]["*"] = str(exc)
            self._devices = dev
            return dev
        self._lr = lr
        self._pose_of = lambda path: tuple(map(lambda a: [float(v) for v in a], self.pose(path)))
        if any(d.get("type") == "latch" for d in self.mech.values()):
            try:
                dev["latches"] = lr.LatchController(self.stage)
            except Exception as exc:  # noqa: BLE001
                dev["errors"]["latch"] = f"{type(exc).__name__}: {exc}"
        for name, d in self.mech.items():
            if d.get("type") not in ("button", "switch"):
                continue
            joints = (d.get("params") or {}).get("joint") or []
            try:
                key = lr._button_key(self.stage, name, joints[0])
                dev["buttons"][name] = {"key": key, "state": d.get("initial_state"), "presses": 0,
                                        "toggle": bool((d.get("params") or {}).get("latch")),
                                        "states": list(d.get("states") or {})}
            except Exception as exc:  # noqa: BLE001
                dev["errors"][name] = f"{type(exc).__name__}: {exc}"
        self._devices = dev
        return dev

    def set_device_state(self, name, state):
        dev = self.devices()
        if dev["latches"] is not None and name in dev["latches"].items:
            latch = dev["latches"].items[name]
            latch.state = state
            latch.write()
            return True
        if name in dev["buttons"]:
            dev["buttons"][name]["state"] = state
            return True
        return False

    def on_step(self, t):
        """Call every physics step: buttons and latches count presses as the stage's own controller would."""
        self.t = t
        dev = self.devices()
        if dev["latches"] is not None:
            dev["latches"].step(self._pose_of, t)
        for name, b in dev["buttons"].items():
            if b["key"].pressed(self._pose_of):
                b["presses"] += 1
                if b["toggle"] and len(b["states"]) >= 2:
                    st = b["states"]
                    b["state"] = st[(st.index(b["state"]) + 1) % len(st)] if b["state"] in st else st[0]

    def sample(self, t):
        """Call at every sample time (before measure_all): keeps the two latest origins for speed."""
        self.t = t
        self.prev = self.last
        self.last = (t, {})

    def _speed(self, name):
        cur = self.origin(name)
        self.last[1][name] = cur
        if self.prev is None or name not in self.prev[1] or self.last[0] <= self.prev[0]:
            return None, "needs two samples"
        return float(np.linalg.norm(cur - self.prev[1][name]) / (self.last[0] - self.prev[0])), None

    # -------------------------------------------------------------------------------- mechanisms
    def _joint_enabled(self, path):
        from pxr import UsdPhysics

        prim = self.stage.GetPrimAtPath(path)
        if not prim or not prim.IsA(UsdPhysics.Joint):
            return None
        attr = UsdPhysics.Joint(prim).GetJointEnabledAttr()
        return bool(attr.Get()) if attr and attr.HasAuthoredValue() else True

    def _rel(self, d):
        a, b = (d.get("bodies") or [None, None])[:2]
        pa, qa = self.pose(a) if a and a != "/root" else (np.zeros(3), np.array([0, 0, 0, 1.0]))
        pb, qb = self.pose(b)
        return pose_mul(pose_inv(pa, qa), (pb, qb))

    def mechanism_state(self, name, args):
        d = self.mech.get(name)
        if d is None:
            raise Unmeasurable(f"no mechanism {name!r} in the manifest")
        typ = d.get("type")
        states = list(d.get("states") or {})
        if typ == "latch":
            dev = self.devices()
            if dev["latches"] is None or name not in dev["latches"].items:
                raise Unmeasurable(f"latch {name}: controller unavailable ({dev['errors']})")
            latch = dev["latches"].items[name]
            extra = {k: args[k] for k in ("sequence", "min_presses", "history") if k in args}
            st = latch.reading(**extra) if extra else latch.state
            return st, {"type": typ, "state_now": latch.state, "presses": latch.presses, "events": latch.events[-6:]}
        if typ in ("button", "switch"):
            dev = self.devices()
            if name not in dev["buttons"]:
                raise Unmeasurable(f"button {name}: key unavailable ({dev['errors'].get(name) or dev['errors']})")
            b = dev["buttons"][name]
            q = b["key"].coordinate(self._pose_of)
            if b["toggle"]:
                return b["state"], {"type": typ, "toggle": True, "presses": b["presses"], "key_m": q}
            pressed_state = next((tr["to_state"] for tr in (d.get("triggers") or {}).values()
                                  if tr.get("from_state") == d.get("initial_state")), states[-1])
            p = (d.get("params") or {}).get("trigger_m", 0.0)
            sign = 1.0 if p > 0 else -1.0
            st = pressed_state if sign * q >= sign * p else d.get("initial_state")
            return st, {"type": typ, "key_m": q, "trigger_m": p}
        params = d.get("params") or {}
        rp = params.get("rel_pose")
        soft = (params.get("soft") or {}).get("attachment")
        if soft or not rp or len(d.get("bodies") or []) < 2:
            # no rigid mated pose to test (a seal / stick holding a deformable, or no rel_pose): the state is the one
            # whose joints are all enabled and unbroken (a joined state also needs its soft attachment on); else
            # the state with no joints.
            joined = [s for s, info in (d.get("states") or {}).items() if info.get("joints")
                      and all(self._joint_enabled(j) is True and j not in self.broken_joints for j in info["joints"])]
            det = {"type": typ, "mode": "enabled_joints", "enabled_states": joined}
            if soft:
                att = self.stage.GetPrimAtPath(soft)
                on = att.GetAttribute("omniphysics:attachmentEnabled") if att else None
                det["soft_attachment_enabled"] = bool(on.Get()) if on else None
            if len(joined) > 1:
                raise Unmeasurable(f"mechanism {name}: several states enabled at once {joined}")
            if joined:
                return joined[0], det
            free = [s for s, info in (d.get("states") or {}).items() if not info.get("joints")]
            if not free:
                raise Unmeasurable(f"mechanism {name}: no state enabled and no joint-free state")
            return free[0], det
        p, q = self._rel(d)
        p_ref, q_ref = np.asarray(rp["p"], float), np.asarray(rp["q"], float)
        err_p, err_r = float(np.linalg.norm(p - p_ref)), qangle(q, q_ref)
        enabled = {s: [self._joint_enabled(j) for j in (info.get("joints") or [])] for s, info in (d.get("states") or {}).items()}
        on = {s: bool(v) and all(x is True for x in v) and not any(j in self.broken_joints for j in d["states"][s]["joints"])
              for s, v in enabled.items()}
        det = {"type": typ, "pos_err_m": round(err_p, 5), "rot_err_deg": round(math.degrees(err_r), 3),
               "joints_enabled": {s: v for s, v in enabled.items() if v}}
        if typ == "screw":
            axis = np.asarray(params.get("axis") or [0, 0, 1], float)
            axis /= np.linalg.norm(axis)
            off = p - p_ref
            ax = float(off @ axis)
            lateral = float(np.linalg.norm(off - ax * axis))
            tilt = math.acos(max(-1.0, min(1.0, float((qmat(qmul(q, qconj(q_ref))) @ axis) @ axis))))
            det.update(axial_m=round(ax, 5), lateral_m=round(lateral, 5), tilt_deg=round(math.degrees(tilt), 3))
            tl = float(params.get("thread_len_m") or 0.0)
            if on.get("seated") and err_p <= POS_TOL_M and err_r <= ROT_TOL_RAD:
                return "seated", det
            if on.get("threaded") and lateral <= POS_TOL_M and tilt <= ROT_TOL_RAD and abs(ax) <= tl + POS_TOL_M:
                return "threaded", det
            return ("loose" if "loose" in states else states[-1]), det
        if len(states) != 2:
            raise Unmeasurable(f"mechanism {name}: type {typ!r} with states {states} not handled")
        joined, free = states[0], states[-1]
        if not (d["states"][joined].get("joints")):
            joined, free = free, joined
        ok = on.get(joined) and err_p <= POS_TOL_M and err_r <= ROT_TOL_RAD
        return (joined if ok else free), det

    # -------------------------------------------------------------------------------- joints / robot
    def joint_prim(self, a, joint):
        from pxr import UsdPhysics

        joints = self.manifest.get("joints") or {}
        cands = [v for k, v in joints.items() if k.split("/")[-1] == joint]
        if len(cands) > 1 and a:
            cands = [v for k, v in joints.items() if k.split("/")[-1] == joint and a in k] or cands
        if not cands:
            base = self.prim_of(a) if a else "/root"
            cands = [str(p.GetPath()) for p in self.stage.Traverse()
                     if p.GetName() == joint and p.IsA(UsdPhysics.Joint) and str(p.GetPath()).startswith(base)]
            if not cands:
                cands = [str(p.GetPath()) for p in self.stage.Traverse() if p.GetName() == joint and p.IsA(UsdPhysics.Joint)]
        if not cands:
            raise Unmeasurable(f"joint {joint!r} not found")
        return cands[0]

    def joint_key(self, path):
        lr = self._export_mod("latch_runtime")
        return lr._Key(self.stage, path, 0.0, 0.0)

    def joint_position(self, a, joint):
        path = self.joint_prim(a, joint)
        key = self.joint_key(path)
        q = key.coordinate(lambda p: tuple(map(lambda x: [float(v) for v in x], self.pose(p))))
        return (math.radians(q) if key.revolute else q), {"joint": path, "kind": "revolute" if key.revolute else "prismatic"}

    def tcps(self):
        out = {}
        for arm in self.manifest.get("articulations") or []:
            links = sorted(b for b in self.rigid if b.startswith(arm + "/"))
            fingers = [b for b in links if "finger" in b.rsplit("/", 1)[-1]]
            if len(fingers) >= 2:
                out[arm] = np.mean([self.pose(f)[0] for f in fingers[:2]], axis=0)
            elif links:
                out[arm] = self.pose(links[-1])[0]
        return out

    # -------------------------------------------------------------------------------- measure
    def measure(self, check: dict) -> dict:
        m, args = check.get("measure"), check.get("args") or {}
        op, target = check.get("op"), check.get("value")
        try:
            value, detail = self._value(m, args)
        except Unmeasurable as exc:
            return {"value": None, "pass": None, "detail": {"unmeasurable": str(exc)}}
        except Exception as exc:  # noqa: BLE001
            return {"value": None, "pass": None, "detail": {"unmeasurable": f"{type(exc).__name__}: {exc}"}}
        if value is None:
            return {"value": None, "pass": None, "detail": detail}
        return {"value": value if isinstance(value, str) else round(float(value), 6), "pass": compare(value, op, target),
                "detail": detail}

    def measure_all(self, checks):
        return [self.measure(c) for c in checks]

    def _value(self, m, args):
        a, b = args.get("a"), args.get("b")
        if m == "containment":
            lo, hi, how = self.box(b)
            d = self.deformable_of(a)
            det = {"box_lo": [round(v, 4) for v in lo], "box_hi": [round(v, 4) for v in hi], "box": how}
            if d is not None:
                pts = self.deform_points(d)
                frac = float(np.all((pts >= lo) & (pts <= hi), axis=1).mean())
                det["substrate"] = "deformable_points"
                return frac, det
            o = self.origin(a)
            frac = float(np.all((o >= lo) & (o <= hi)))
            vp = self.points(a)
            det.update(substrate="rigid_origin", origin=[round(v, 4) for v in o],
                       vertex_fraction=round(float(np.all((vp >= lo) & (vp <= hi), axis=1).mean()), 4))
            return frac, det
        if m == "distance":
            if "a_points" in args or "b_points" in args:
                pa, pb = self.points(a, full=True), self.points(b, full=True)
                ia, ib = args.get("a_points"), args.get("b_points")
                ca = pa[ia].mean(axis=0) if ia else pa.mean(axis=0)
                cb = pb[ib].mean(axis=0) if ib else pb.mean(axis=0)
                red = args.get("reduction", "centroid_distance")
                if red not in ("centroid_distance", None):
                    raise Unmeasurable(f"distance reduction {red!r} not implemented")
                return float(np.linalg.norm(ca - cb)), {"mode": "point_centroids", "n_a": len(pa), "n_b": len(pb)}
            la, ha = self.aabb(a)
            lb, hb = self.aabb(b)
            v = float(np.linalg.norm((la + ha) / 2 - (lb + hb) / 2))
            return v, {"mode": "aabb_centres", "origin_distance": round(float(np.linalg.norm(self.origin(a) - self.origin(b))), 5)}
        if m == "height":
            o = self.origin(a)
            det = {"origin_z": round(float(o[2]), 5), "work_surface_z": float(self.surface[2])}
            if b:
                top = float(self.points(b)[:, 2].max())
                det["b_top_z"] = round(top, 5)
                return float(o[2]) - top, det
            return float(o[2]), det
        if m == "speed":
            v, why = self._speed(a)
            return v, ({"note": why} if why else {"mode": "finite_difference_of_origin"})
        if m == "upright":
            if self.deformable_of(a) is not None:
                raise Unmeasurable(f"upright of deformable {a!r}: no orientation")
            body = self.body_of(a) or self.prim_of(a)
            q = self.pose(body)[1]
            return float(qmat(q)[2, 2]), {"body": body}
        if m == "joint_position":
            return self.joint_position(a, args.get("joint"))
        if m == "hands_clear":
            emb = {self.robot, "robot", "embodiment"}
            tcps = self.tcps()
            if not tcps:
                return float("inf"), {"note": "no arm articulation: no hands"}
            parts = [a] if a and a not in emb else []
            if not parts:  # the embodiment itself: every dynamic object
                parts = [p.rsplit("/", 1)[-1] for p in self.rigid if p.startswith("/root/Objects/") and p.count("/") == 3]
            best, who = float("inf"), None
            for name in parts:
                o = self.origin(name)
                for arm, tcp in tcps.items():
                    dd = float(np.linalg.norm(o - tcp))
                    if dd < best:
                        best, who = dd, (name, arm)
            return best, {"nearest": who, "tcp": "finger midpoint (approx.)"}
        if m == "mechanism_state":
            return self.mechanism_state(a, args)
        raise Unmeasurable(f"measure {m!r} not implemented")


# ----------------------------------------------------------------------------------------------- holds
class HoldTracker:
    """Per check, every sample's (t, result); ``verdict(t_end)`` judges each check over its last hold_s window."""

    def __init__(self, checks):
        self.checks = checks
        self.samples: list[list] = [[] for _ in checks]

    def add(self, t, results):
        for i, r in enumerate(results):
            self.samples[i].append((t, r))

    def verdict(self, t_end=None, window_from=None):
        out = []
        for c, ss in zip(self.checks, self.samples):
            if not ss:
                out.append({"check": c, "value": None, "pass": None, "detail": {"unmeasurable": "no samples"}})
                continue
            h = float(c.get("hold_s") or 0.0)
            te = ss[-1][0] if t_end is None else t_end
            if window_from is not None:
                win = [r for t, r in ss if window_from - 1e-9 <= t <= window_from + h + 1e-9]
            else:
                win = [r for t, r in ss if t >= te - h - 1e-9]
            win = [r for r in win if not (r["value"] is None and "two samples" in json.dumps(r["detail"]))] or win
            passes = [r["pass"] for r in win]
            ok = None if any(p is None for p in passes) else all(passes)
            last = win[-1]
            vals = [r["value"] for r in win if isinstance(r["value"], (int, float))]
            rec = {"check": c, "value": last["value"], "pass": ok, "n_samples": len(win), "detail": last["detail"]}
            if vals:
                rec["window_min"], rec["window_max"] = round(min(vals), 6), round(max(vals), 6)
            else:
                rec["window_values"] = sorted({str(r["value"]) for r in win})
            if ok is None:
                rec["unmeasurable"] = next((r["detail"].get("unmeasurable") for r in win if r["pass"] is None
                                            and isinstance(r["detail"], dict) and r["detail"].get("unmeasurable")),
                                           "a sample could not be judged")
            out.append(rec)
        return out
