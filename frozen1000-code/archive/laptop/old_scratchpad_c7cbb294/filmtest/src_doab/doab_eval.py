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

* containment(a, b) [fraction]  -- RSS regions.py ``containment``; a FRAME-ATTACHED region's box is placed with the
  frame's full current pose (rotation included): identical to RSS ``region_bounds`` (translation only) while the
  frame has no rotation, physically right when it has (019fdeed's flipped keyboard). An object's cavity is such a
  box in the object's frame. A region without a frame (work surface) stays a world-axis box; an object without a
  cavity is the world AABB of its current collision points (fcf71's yawed boxes). b is a region
  (scene.py RegionSpec: xy_ranges / z_range relative to its frame object's origin; empty frame = the work-surface
  frame), an object (its cavity, else its local collision AABB, both offset from its origin the same way), or an
  inline ``{"ranges"|"xy_ranges", "z_range", "frame"?}``. A RIGID a tests its ORIGIN POINT only (0.0 or 1.0, as
  domains/rigid/measures/regions.py does); a deformable a gives the fraction of its points inside.
  ``detail.vertex_fraction`` also reports the fraction of a's collision points inside (extra, not judged).
* height(a[, b]) [m]  -- RSS motion.py ``body_height`` (z of a's origin; mean z of a deformable's points), stated
  in the WORK-SURFACE frame like every RSS ``at=`` / region: world z minus the cell's surface_frame z (0 on cell
  'void', 0.75 on bench cells). Calibrated: GX011176 (cell exercise_desk) heights "<= 0.07" hold at start only so.
  With b (not in RSS; the builders' stated readings): z of a's origin minus b's ORIGIN z when b is an object
  (rss.body / articulated, static or free: caryx EM1-0586 "signed world z(a)-z(b)" between origins, a bottle in a
  dish's recessed well), minus b's TOP when b is a support (rss.slab / StaticSpec: EM1-0721 "above the tabletop")
  or a deformable.
* speed(a) [m/s]  -- RSS motion.py ``linear_speed``: |linear velocity| of a (mean over a deformable's points);
  here a finite difference of a's origin (or point mean) between the two latest samples. Angular excluded.
* distance(a, b) [m]  -- not in RSS's vocabulary; the twin builders measured ``holds_at_start`` as the distance
  between the two things' positions (``sim[a].position``: body origin, a deformable's point mean -- e.g. the stool
  twin's run/initial_checks.json "frame_to_seat_origin_distance_m"), so: ORIGIN-TO-ORIGIN distance. With a_points /
  b_points (indices into a's / b's full point arrays) and reduction centroid_distance: those points' centroids.
  b a region (scene.py RegionSpec name or inline ranges): distance from a's origin to the region's CENTRE, the box
  taken in its frame's FULL pose (RegionSpec: "in the frame of whatever it is attached to"; containment keeps RSS's
  translation-only region_bounds, which the builders ran); ``detail.distance_to_box`` is 0 inside it.
  ``detail`` also reports the AABB-centre distance and the closest collision-point gap.
* upright(a) [cos]  -- not in RSS: dot(a's local +z axis in world, world +z). Variants: ``axis`` / ``local_axis``
  (which local axis), ``world_axis`` (against which world axis), ``unsigned`` (absolute value). With units
  "rad"/"deg" (or a b): the ANGLE between a's local +z and b's local +z (world +z without b), in those units.
  ``axis: "sewn_bottom_to_mouth"`` (a bag): cos between world up and (mouth-end centroid - sewn-end centroid) of
  its particles (rss.bag's local +x runs sewn end -> mouth; the builders' stated definition).
* containment in a THIN object (< 3 cm tall: a floor slab, tray, plate) with no cavity/region: its footprint with
  RSS's default region window: from its bottom to 0.15 m above its top (RegionSpec.z_range default, BDDL
  "resting on it is in it").
* containment extras: ``region`` {ranges, z_range} with b an object (``frame: "b"``): that box offset from b's
  origin; ``mode: "full_object"``: the share of a's collision points inside instead of its origin.
* ``history``: "minimum_over_episode" (least value sampled so far) or "minimum_while_near" (joint_position: least
  value while ``part`` is within ``near_m`` of ``region``; +inf before).
* joint_position(a, joint) [rad | m]  -- not in RSS's vocabulary as such: the joint's coordinate, frame 1 in frame 0
  about (revolute, radians) or along (prismatic, metres) its axis, from the two bodies' current poses.
* hands_clear(a[, b]) [m]  -- RSS jaws.py ``hands_clear``: distance from a's origin to the NEAREST tool-centre point
  of any arm. TCP here = midpoint of the arm's two finger bodies (else its last link's origin): RSS's ee_offset is
  not in the bundle, so this is an approximation. If a is the embodiment itself (no part named): the minimum over
  every dynamic object under /root/Objects.
* mechanism_state(a) [state]  -- from the manifest descriptor of mechanism a:
  - snap / join (states[0] joined, states[-1] free): joined iff the joined state's joints are enabled, no break
    event was seen for them, and b's pose in a's frame is within 5 mm and 5 deg of ``params.rel_pose``; else free.
  - screw (seated / threaded / loose): seated iff seated joints enabled, within 5 mm of rel_pose and its axis tilted
    <= 5 deg (rotation ABOUT the screw axis is free: a seated screw stops at any angle);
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
THIN_M = 0.03  # a container thinner than this is a floor/tray: its footprint + RSS's 0.15 m region window
FILM_SUPPORT_TOL_M = 1e-3  # an item resting on film sits restOffset (0.4-0.5 mm) above it; through it, every film point is above it
FILM_FOOTPRINT_SHRINK = 0.8  # the film points counted as "under" the item: its xy footprint shrunk to this share
FILM_FOOTPRINT_MIN_HALF_M = 0.015  # ...but at least this half-width: sim meshes have ~1-2 cm edges (a charm, a band)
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
def _scene_sha(twin_dir: Path) -> str:
    import hashlib

    return hashlib.sha1((Path(twin_dir) / "scene.py").read_bytes()).hexdigest()


TWIN_INFO_VERSION = 5
POSE_MAP_TIMEOUT_S = int(os.environ.get("DOAB_POSE_MAP_TIMEOUT_S", "240"))


def load_twin_info(twin_dir: Path, cache: Path | None = None, bundle: Path | None = None) -> dict:
    """The twin's regions / cavities / aliases (twin_info.py under RoboSimStudio's venv), cached PER TWIN.

    The cache is ``<twin>/twin_info.json`` (else /tmp/doab_twin_info/<sha>.json when the twin is read-only) and is
    used only when its ``scene_py_sha1`` matches this twin's scene.py -- never a file from a parent folder (twins
    under one ``twins/`` folder used to share, and so mix up, one twin_info.json).
    """
    twin_dir = Path(twin_dir).resolve()
    sha = _scene_sha(twin_dir)
    if bundle is not None:
        import hashlib

        sha = hashlib.sha1((sha + hashlib.sha1((Path(bundle) / "manifest.json").read_bytes()).hexdigest()).encode()).hexdigest()
    cands = [Path(cache)] if cache else [twin_dir / "twin_info.json", Path("/tmp/doab_twin_info") / f"{sha}.json"]
    for p in cands:
        try:
            if p.exists():
                info = json.loads(p.read_text())
                if info.get("key_sha1") == sha and info.get("version") == TWIN_INFO_VERSION:
                    return info
        except Exception:  # noqa: BLE001
            pass
    out = cands[0]
    if not cache and not os.access(twin_dir, os.W_OK):
        out = cands[1]
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + f".{os.getpid()}.tmp")
    tool = Path(__file__).resolve().parent / "twin_info.py"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "CARB", "EXP_PATH", "ISAAC", "LD_PRELOAD"))}
    # pass 1 (seconds): regions, cavities, surface frame, aliases -- no build
    r = subprocess.run([RSS_PYTHON, str(tool), str(twin_dir), str(tmp)], capture_output=True, text=True, env=env,
                       timeout=300, cwd=str(twin_dir))
    if r.returncode != 0 or not tmp.exists():
        raise RuntimeError(f"twin_info.py failed: {r.stderr[-2000:]}")
    info = json.loads(tmp.read_text())
    if bundle:
        # pass 2 (builds the scene): the pose-matched name map, time-limited -- some scenes build for many minutes
        tmp2 = out.with_name(out.name + f".{os.getpid()}.pm.tmp")
        log = out.with_name(out.name + f".{os.getpid()}.pm.log")
        # its own process group, output to a file: on timeout the whole group is killed (a build's worker processes
        # keep inherited pipes open, so subprocess.run(timeout=) waited on them forever -- 8435c)
        with open(log, "w") as fh:
            proc = subprocess.Popen([RSS_PYTHON, str(tool), str(twin_dir), str(tmp2), str(Path(bundle).resolve())],
                                    stdout=fh, stderr=subprocess.STDOUT, cwd=str(twin_dir),
                                    env={**env, "DOAB_TWIN_INFO_ALARM_S": str(POSE_MAP_TIMEOUT_S + 20)},
                                    start_new_session=True)
            try:
                rc = proc.wait(timeout=POSE_MAP_TIMEOUT_S)
                if rc == 0 and tmp2.exists():
                    info = json.loads(tmp2.read_text())
                else:
                    info["pose_map_error"] = f"twin_info.py (pose map) failed: {log.read_text()[-800:]}"
            except subprocess.TimeoutExpired:
                import signal

                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except Exception:  # noqa: BLE001
                    proc.kill()
                proc.wait(timeout=30)
                info["pose_map_error"] = (f"pose map: scene build over {POSE_MAP_TIMEOUT_S} s, skipped "
                                          "(exact / _N / alias / family names only)")
        for f in (tmp2, log):
            if f.exists():
                f.unlink()
    info["key_sha1"] = sha
    tmp.write_text(json.dumps(info, indent=1))
    os.replace(tmp, out)
    return info


def eval_package(bundle: Path, task_file: Path, info_file: Path):
    """An Isaac-native eval package (no RoboSimStudio twin): (manifest, checks, twin_info) for Scene / level1.

    task_rss.json: our check format, objects named by prim path, regions {frame: <prim path>, xy_ranges, z_range}
    (RSS region_bounds convention). doab_info.json: stage file and objects {name: {body_prim, asset_root}}, which
    become the name map. Physics at 120 Hz (the eval pipeline's step); work surface = world (heights are world z).
    """
    task = json.loads(Path(task_file).read_text())
    info_in = json.loads(Path(info_file).read_text())
    stage = str(info_in.get("stage_file") or "scene.usda").split()[0]
    manifest = {"stage": stage, "physics_hz": 120, "mechanisms": [], "articulations": [], "joints": {},
                "body_poses_xyz_xyzw": {}, "cameras": [c for c in info_in.get("cameras") or [] if isinstance(c, str)]}
    pm = {n: [o["body_prim"]] for n, o in (info_in.get("objects") or {}).items() if o.get("body_prim")}
    info = {"cell": "", "surface_frame": [0, 0, 0, 0, 0, 0, 1], "regions": {}, "bodies": {}, "mechanisms": {},
            "robot": None, "pose_map": pm, "aliases": {}, "eval_package": True}
    return manifest, (task.get("success") or {}).get("checks") or [], info


# ----------------------------------------------------------------------------------------------- the scene
class Scene:
    def __init__(self, bundle_dir, twin_dir, stage, twin_info: dict | None = None, physx=None, manifest=None):
        from pxr import Usd, UsdGeom, UsdPhysics

        self.bundle, self.twin = Path(bundle_dir), Path(twin_dir or bundle_dir)
        self.stage = stage
        self.manifest = manifest if manifest is not None else json.loads((self.bundle / "manifest.json").read_text())
        self.info = twin_info if twin_info is not None else load_twin_info(self.twin, bundle=self.bundle)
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
        self._kind: dict[str, str] = {}
        self._units = None
        self.all_paths = [str(p.GetPath()) for p in stage.Traverse()]
        self._devices = None
        self.deform_ref = {}
        for pts_prim in self.deformables.values():
            try:
                self.deform_ref[pts_prim] = self.deform_points(pts_prim)
            except Exception:  # noqa: BLE001
                pass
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
            # the scene name -> exported prims map, matched by start pose (twin_info.py pose_map)
            out = [p for p in (self.info.get("pose_map") or {}).get(name) or [] if self.stage.GetPrimAtPath(p)]
            if out:
                self._kind[name] = "pose_map"
        if not out and not (self.info.get("pose_map") or {}) and (self.manifest.get("articulations") or []):
            # no pose map (the rebuild failed or timed out): an articulated thing is the exported articulation root
            # whose start pose is nearest its scene.py at= (work-surface frame), within 5 cm and unambiguous
            spec = (self.info.get("bodies") or {}).get(name) or {}
            if spec.get("pose") and not spec.get("static"):  # any spec kind (ArticulatedSpec, a twin's CaseSpec...)
                want = self.surface + np.asarray(spec["pose"][:3], float)
                start = self.manifest.get("body_poses_xyz_xyzw") or {}

                def _d(r):  # its first link's START pose (manifest: a goal may have moved it), or the root's xform
                    link = self._body_of_path(r)
                    cands = [np.asarray(start[link][:3], float)] if link in start else []
                    cands += [self.usd_pose(r)[0]] + ([self.usd_pose(link)[0]] if link and link not in start else [])
                    return min(float(np.linalg.norm(c - want)) for c in cands)

                ds = sorted((_d(r), r) for r in self.manifest["articulations"] if not r.rsplit("/", 1)[-1].endswith("_arm"))
                if ds and ds[0][0] <= 0.05 and (len(ds) == 1 or ds[1][0] > ds[0][0] + 0.02):
                    out = [ds[0][1]]
                    self._kind[name] = "articulation_by_at"
        if not out and not (self.info.get("pose_map") or {}):
            hit = self._articulation_order_map().get(name)
            if hit:
                out = [hit]
                self._kind[name] = "articulation_by_order"
        if not out:
            out = [self.index[a] for a in (self.info.get("aliases") or {}).get(name) or [] if a in self.index]
            # an articulated asset's links (base, lid) sit under one exported root (/root/Robots/<Asset>): use it
            roots = [r for r in (self.manifest.get("articulations") or []) if out and all(p.startswith(r + "/") for p in out)]
            if roots:
                out = [roots[0]]
            elif out:
                self._kind[name] = "alias"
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
            # a family of loose links (a rope / chain exported as <name>_edge_body_<i>): every prim at the shallowest
            # level whose name is <name>_<more>, excluding names that are another known thing's own family
            pre = name + "_"
            others = [n for n in ((self.info.get("bodies") or {}).keys()) if n != name and n.startswith(pre)]
            hits = [p for p in self.all_paths if p.rsplit("/", 1)[-1].startswith(pre)
                    and not any(p.rsplit("/", 1)[-1] == o or p.rsplit("/", 1)[-1].startswith(o + "_") for o in others)]
            if hits:
                depth = min(p.count("/") for p in hits)
                import re

                def _nat(p):
                    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p)]

                out = sorted((p for p in hits if p.count("/") == depth), key=_nat)
                self._kind[name] = "family"
        if not out:
            raise Unmeasurable(f"no prim named {name!r} in the stage (nor {name}_N parts, aliases or manifest paths)")
        self._parts[name] = out
        return out

    def region_frame(self, reg):
        """(local lo, local hi, frame position, frame quat) of a frame-attached region, else None."""
        if not isinstance(reg, dict) or not reg.get("frame"):
            return None
        xy = reg.get("xy_ranges") or reg.get("ranges")
        if not xy:
            return None
        z = reg.get("z_range", (0.0, 0.15))
        frame = reg["frame"]
        llo = np.array([min(xy[0], xy[2]), min(xy[1], xy[3]), min(z)], float)
        lhi = np.array([max(xy[0], xy[2]), max(xy[1], xy[3]), max(z)], float)
        fb = self.body_of(frame) if not self.is_family(frame) else None
        if fb:
            fp, fq = self.pose(fb)
        else:
            try:
                fp, fq = self.pose(self.prim_of(frame))
            except Unmeasurable:
                vs = self._virtual_static(frame)
                if vs is None:
                    raise
                spec = (self.info.get("bodies") or {}).get(frame) or {}
                q = spec.get("pose", [0] * 7)[3:7] if len(spec.get("pose", [])) >= 7 else [0, 0, 0, 1]
                fp, fq = vs[0], np.asarray(q, float)
            if self.is_family(frame):
                fp = self.origin(frame)
        return llo, lhi, np.asarray(fp, float), np.asarray(fq, float)

    def _articulation_order_map(self) -> dict:
        """Without a pose map: articulated scene things matched to exported articulation roots by ORDER of creation.

        The exporter names an articulated asset's root after the asset (``articulation``, ``articulation_2``, ...
        -- fcf71's plastic_box_0..2, built in a loop so no ``at=`` is readable). Unresolved articulated specs are
        grouped by asset path (scene.py order); unclaimed non-arm roots by family (name less its ``_N``, numeric
        order). A group and a family pair up only when theirs are the only sizes that match -- else nothing."""
        if getattr(self, "_order_map", None) is not None:
            return self._order_map
        import re

        self._order_map = {}
        bodies = self.info.get("bodies") or {}
        roots = [r for r in (self.manifest.get("articulations") or []) if not r.rsplit("/", 1)[-1].endswith("_arm")]
        claimed = {self.index[n] for n in bodies if n in self.index}
        groups: dict = {}
        for n, b in bodies.items():  # insertion order = scene.py order
            if "rticulat" in str(b.get("kind", "")) and n not in self.index:
                groups.setdefault(b.get("asset") or "?", []).append(n)
        fams: dict = {}
        for r in roots:
            if r in claimed:
                continue
            leaf = r.rsplit("/", 1)[-1]
            m = re.match(r"^(.*?)(?:_(\d+))?$", leaf)
            fams.setdefault(m.group(1), []).append((int(m.group(2) or 1), r))
        for g, names in groups.items():
            fit = [f for f, rs in fams.items() if len(rs) == len(names)]
            others = [gg for gg, nn in groups.items() if gg != g and len(nn) == len(names)]
            if len(fit) == 1 and not others:
                for n, (_, r) in zip(names, sorted(fams[fit[0]])):
                    self._order_map[n] = r
        return self._order_map

    def prim_of(self, name: str) -> str:
        return self.parts_of(name)[0]

    def is_family(self, name) -> bool:
        """Several loose rigid links read as one thing (a chain): its origin is their mean, containment their share."""
        parts = self.parts_of(name)
        return self._kind.get(name) == "family" and len(parts) > 1

    def link_origins(self, name):
        return np.array([self.pose(self._body_of_path(p) or p)[0] for p in self.parts_of(name)])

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

    def _virtual_static(self, name):
        """A static thing the export left out of the stage (a marker slab with no collision, e.g. GX011603's
        press_slot): its scene.py pose (work-surface frame) and half extents, from twin_info -- it never moves."""
        spec = (self.info.get("bodies") or {}).get(name) if isinstance(name, str) else None
        if not spec or not spec.get("pose") or not (spec.get("static") or "Static" in str(spec.get("kind", ""))
                                                    or spec.get("half")):
            return None
        return self.surface + np.asarray(spec["pose"][:3], float), np.asarray(spec.get("half") or [0, 0, 0], float)

    def origin(self, name):
        try:
            self.parts_of(name)
        except Unmeasurable:
            vs = self._virtual_static(name)
            if vs is None:
                raise
            return vs[0]
        d = self.deformable_of(name)
        if d is not None:
            return self.deform_points(d).mean(axis=0)
        if self.is_family(name):
            return self.link_origins(name).mean(axis=0)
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
        try:
            self.parts_of(name)
        except Unmeasurable:
            vs = self._virtual_static(name)
            if vs is None:
                raise
            return vs[0] - vs[1], vs[0] + vs[1]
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
        elif isinstance(b, str) and (self.deformable_of(b) is not None or self.is_family(b)):
            # a deformable (its points are world points) or a chain: the world AABB of its current points
            pts = self.points(b, full=True)
            return pts.min(axis=0), pts.max(axis=0), "deformable_points_aabb" if self.deformable_of(b) else "family_aabb"
        elif isinstance(b, str):
            cav = ((self.info.get("bodies") or {}).get(b) or {}).get("cavity")
            org = self.origin(b)
            if cav:
                lo, hi = np.asarray(cav[:3], float), np.asarray(cav[3:], float)
                return org + np.minimum(lo, hi), org + np.maximum(lo, hi), "cavity"
            # the world AABB of its CURRENT collision points: right for a yawed / turned container (fcf71's
            # boxes at 2.75 rad), where frame-local extents added to the origin are not
            pts = self.points(b, full=True)
            n = len(self.parts_of(b))
            lo, hi, how = pts.min(axis=0), pts.max(axis=0), (f"union_aabb_of_{n}_parts" if n > 1 else "world_aabb")
            if hi[2] - lo[2] < THIN_M:
                # a thin thing (a floor slab, a tray, a plate) as a container: its footprint with RSS's default
                # region window, 0 to 0.15 m above it (specs/asset.py RegionSpec.z_range / regions.py region_bounds:
                # BDDL's "resting on the bin floor is in it")
                # from its BOTTOM (floor): a dustpan's 20 mm walls must not lift the box over what lies on its floor
                # (58def560's crumpled tissues); up to 0.15 m above its top
                lo = np.array([lo[0], lo[1], lo[2]])
                hi = np.array([hi[0], hi[1], hi[2] + 0.15])
                how += f"+footprint_window_0.15(thin<{THIN_M})"
            return lo, hi, how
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
            brk = d.get("break") or {}
            if soft:
                # the attachment IS the joint (019fea0b's membrane_seat: no state has joints): on -> the mated
                # state (break.from_state), off -> the state it breaks to
                if det.get("soft_attachment_enabled") is None:
                    raise Unmeasurable(f"mechanism {name}: soft attachment {soft} has no attachmentEnabled")
                mated = brk.get("from_state") or states[0]
                other = brk.get("to_state") or next((x for x in states if x != mated), None)
                det["mode"] = "soft_attachment_enabled"
                return (mated if det["soft_attachment_enabled"] else other), det
            free = [s for s, info in (d.get("states") or {}).items() if not info.get("joints")]
            if len(free) != 1:
                # several joint-free states: which one holds cannot be read from joints (no guessing)
                raise Unmeasurable(f"mechanism {name}: no state enabled and {len(free)} joint-free states {free}")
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
            if on.get("seated") and err_p <= POS_TOL_M and tilt <= ROT_TOL_RAD:  # spin about the screw axis is free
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
        """A joint's prim path from a full prim path, a manifest ``joints`` key, or a short name.

        A short name must be unique -- within thing ``a`` when given (joints under a's prims / their common
        articulation root) -- else this refuses (Unmeasurable) rather than pick one: several articulations often
        share a joint name (base/hinge, base_2/hinge, base_3/hinge).
        """
        from pxr import UsdPhysics

        joints = self.manifest.get("joints") or {}
        if isinstance(joint, str) and joint.startswith("/") and self.stage.GetPrimAtPath(joint):
            return joint
        if joint in joints:
            return joints[joint]
        cands = sorted({v for k, v in joints.items() if k.split("/")[-1] == joint})
        cands += sorted({str(p.GetPath()) for p in self.stage.Traverse()
                         if p.GetName() == joint and p.IsA(UsdPhysics.Joint)} - set(cands))
        if a and len(cands) > 1:
            try:
                parts = self.parts_of(a)
                # the most specific scope that holds any of them: a's own prim(s), else their common parent
                for scope in ([os.path.commonpath(parts)] if len(parts) > 1 else [parts[0], parts[0].rsplit("/", 1)[0]]):
                    mine = [c for c in cands if c.startswith(scope + "/")]
                    if mine:
                        cands = mine
                        break
            except Unmeasurable:
                pass
        if not cands and a and isinstance(joint, str):
            # a scene-local joint name: the export prefixes it with its owner (Video_pitchshift: hinge ->
            # electrical_door_hinge / tool_lid_hinge). <a>_<joint> anywhere, else a joint ending in _<joint> under
            # a's prims / articulation, else a manifest joints key ending in <a>/<joint> or <a>_<joint>.
            alljoints = [str(p.GetPath()) for p in self.stage.Traverse() if p.IsA(UsdPhysics.Joint)]
            cands = [j for j in alljoints if j.rsplit("/", 1)[-1] == f"{a}_{joint}"]
            if not cands:
                try:
                    parts = self.parts_of(a)
                    scopes = [os.path.commonpath(parts)] if len(parts) > 1 else [parts[0], parts[0].rsplit("/", 1)[0]]
                except Unmeasurable:
                    scopes = []
                for scope in scopes:
                    cands = [j for j in alljoints if j.startswith(scope + "/") and j.rsplit("/", 1)[-1].endswith("_" + joint)]
                    if cands:
                        break
            if not cands:
                cands = sorted({v for k, v in joints.items() if k.endswith(f"{a}/{joint}") or k.endswith(f"{a}_{joint}")})
        if not cands:
            raise Unmeasurable(f"joint {joint!r} not found")
        if len(cands) > 1:
            raise Unmeasurable(f"joint name {joint!r} is ambiguous ({cands}); give its full prim path")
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
            if not fingers and "arm" not in arm.rsplit("/", 1)[-1]:
                continue  # an articulated OBJECT (a box, a leg exerciser) exported as an articulation: not a hand
            if len(fingers) >= 2:
                out[arm] = np.mean([self.pose(f)[0] for f in fingers[:2]], axis=0)
            elif links:
                out[arm] = self.pose(links[-1])[0]
        return out

    # -------------------------------------------------------------------------------- measure
    def measure(self, check: dict) -> dict:
        m, args = check.get("measure"), check.get("args") or {}
        op, target = check.get("op"), check.get("value")
        self._units = check.get("units")
        try:
            value, detail = self._value(m, args)
            hist = args.get("history")
            if hist and value is not None and not isinstance(value, str):
                value, detail = self._history(check, hist, float(value), detail)
        except Unmeasurable as exc:
            return {"value": None, "pass": None, "detail": {"unmeasurable": str(exc)}}
        except Exception as exc:  # noqa: BLE001
            return {"value": None, "pass": None, "detail": {"unmeasurable": f"{type(exc).__name__}: {exc}"}}
        if value is None:
            return {"value": None, "pass": None, "detail": detail}
        return {"value": value if isinstance(value, str) else round(float(value), 6), "pass": compare(value, op, target),
                "detail": detail}

    def _history(self, check, hist, value, detail):
        """``history``: "minimum_over_episode" -- the least value sampled since the run began (each sample);
        "minimum_while_near" -- the least value over samples while ``part`` was within ``near_m`` of ``region``
        (origin to region centre); +inf until it has been near."""
        key = json.dumps(check, sort_keys=True, default=str)
        self._hist = getattr(self, "_hist", {})
        args = check.get("args") or {}
        if hist == "minimum_over_episode":
            best = min(self._hist.get(key, float("inf")), value)
        elif hist == "minimum_while_near":
            d, _ = self._value("distance", {"a": args.get("part"), "b": args.get("region")})
            near = d <= float(args.get("near_m") or 0.0)
            best = min(self._hist.get(key, float("inf")), value) if near else self._hist.get(key, float("inf"))
            detail = {**detail, "part_distance": round(d, 5), "near_now": near}
        else:
            raise Unmeasurable(f"history {hist!r} not implemented")
        self._hist[key] = best
        return best, {**detail, "history": hist, "current": round(value, 6)}

    def measure_all(self, checks):
        return [self.measure(c) for c in checks]

    def _value(self, m, args):
        a, b = args.get("a"), args.get("b")
        if m == "containment":
            if isinstance(args.get("region"), dict):
                # a region given relative to object b (frame "b")
                reg = dict(args["region"])
                reg.setdefault("frame", b if isinstance(b, str) else "")
                lo, hi, how = self.box(reg)
                how = f"region_rel:{reg['frame']}"
            else:
                reg = b if isinstance(b, dict) else (self.info.get("regions") or {}).get(b) if isinstance(b, str) else None
                cav = ((self.info.get("bodies") or {}).get(b) or {}).get("cavity") if isinstance(b, str) and reg is None \
                    else None
                if cav:  # an object's cavity: a box in its body frame, placed with the body's full pose
                    reg = {"frame": b, "xy_ranges": [cav[0], cav[1], cav[3], cav[4]], "z_range": [cav[2], cav[5]]}
                lo, hi, how = self.box(b)
            rf = self.region_frame(reg) if reg else None
            if rf is not None:
                # a frame-attached region: the box in its frame's FULL current pose (rotation included) --
                # identical to RSS's translation-only region_bounds while the frame has no rotation, and right
                # when it has turned (019fdeed's flipped keyboard, its scene.py site_contains); the same
                # convention as distance-to-region
                llo, lhi, fp, fq = rf

                def inside(X):
                    L = (np.atleast_2d(X) - fp) @ qmat(fq)
                    return np.all((L >= llo) & (L <= lhi), axis=1)
                how += "(frame pose)"
            else:
                def inside(X):
                    return np.all((np.atleast_2d(X) >= lo) & (np.atleast_2d(X) <= hi), axis=1)
            if args.get("mode") == "full_object" and self.deformable_of(a) is None:
                # the whole thing inside: the share of its collision points (not its origin)
                vp = self.points(a, full=True)
                frac = float(inside(vp).mean())
                return frac, {"box_lo": [round(v, 4) for v in lo], "box_hi": [round(v, 4) for v in hi], "box": how,
                              "substrate": "full_object_points", "n_points": len(vp)}
            d = self.deformable_of(a)
            det = {"box_lo": [round(v, 4) for v in lo], "box_hi": [round(v, 4) for v in hi], "box": how}
            if d is not None:
                frac = float(inside(self.deform_points(d)).mean())
                det["substrate"] = "deformable_points"
                return frac, det
            if self.is_family(a):
                lo_ = self.link_origins(a)
                det["substrate"] = f"link_origins({len(lo_)})"
                return float(inside(lo_).mean()), det
            o = self.origin(a)
            frac = float(inside(o)[0])
            vp = self.points(a)
            det.update(substrate="rigid_origin", origin=[round(v, 4) for v in o],
                       vertex_fraction=round(float(inside(vp).mean()), 4))
            if frac > 0 and isinstance(b, str) and self.deformable_of(b) is not None:
                # In a bag / sleeve / on film: the AABB of the film's points also holds an item that went THROUGH
                # the film and lies on the table under it (2026-11-12, ~/rss/filmtest/patch_eval: cb12 wallets,
                # 26d5 ring box, d678/fcf71 boxes passed this check at the table). Also require film under the item:
                # some of the bag's points inside the item's (shrunk) xy footprint at or below its lowest point.
                film = self.deform_points(self.deformable_of(b))
                full = self.points(a, full=True)
                c = 0.5 * (full.min(axis=0) + full.max(axis=0))
                half = np.maximum(0.5 * FILM_FOOTPRINT_SHRINK * (full.max(axis=0) - full.min(axis=0)),
                                  FILM_FOOTPRINT_MIN_HALF_M)
                under = film[(np.abs(film[:, 0] - c[0]) <= half[0]) & (np.abs(film[:, 1] - c[1]) <= half[1])]
                bottom = float(full[:, 2].min())
                lowest = float(under[:, 2].min()) if len(under) else None
                supported = lowest is not None and lowest <= bottom + FILM_SUPPORT_TOL_M
                det.update(film_points_under=int(len(under)), item_bottom=round(bottom, 5),
                           film_under_min=round(lowest, 5) if lowest is not None else None,
                           film_under_max=round(float(under[:, 2].max()), 5) if len(under) else None,
                           film_supports_item=bool(supported))
                if not supported:
                    frac = 0.0  # no film under it (beside the bag) or all of it above it (under the bag's film)
            return frac, det
            if self.is_family(a):
                lo_ = self.link_origins(a)
                det["substrate"] = f"link_origins({len(lo_)})"
                return float(np.all((lo_ >= lo) & (lo_ <= hi), axis=1).mean()), det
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
            if isinstance(b, dict) and "point" in b:
                v = float(np.linalg.norm(self.origin(a) - (self.surface + np.asarray(b["point"], float))))
                return v, {"mode": "origin_to_point(work_surface frame)"}
            if isinstance(b, dict) or (isinstance(b, str) and b in (self.info.get("regions") or {})):
                # a region (scene.py RegionSpec, or inline ranges): its CENTRE -- frame origin + box centre, the
                # world-axis box containment uses; detail also gives the distance to the box (0 inside)
                # RegionSpec's own words: ranges "in the frame of whatever it is attached to" -- for a distance (no RSS
                # implementation to match) the box is taken in the frame's full pose, rotation included
                # (calibrated: openaoe 019fda26's sockets on a yawed housing match their plugs only so)
                reg = b if isinstance(b, dict) else self.info["regions"][b]
                xy = reg.get("xy_ranges") or reg.get("ranges")
                z = reg.get("z_range", (0.0, 0.15))
                frame = reg.get("frame", "")
                llo = np.array([min(xy[0], xy[2]), min(xy[1], xy[3]), min(z)], float)
                lhi = np.array([max(xy[0], xy[2]), max(xy[1], xy[3]), max(z)], float)
                if frame:
                    fb = self.body_of(frame) or self.prim_of(frame)
                    fp, fq = self.pose(fb)
                    fp = self.origin(frame) if self.is_family(frame) else fp
                else:
                    fp, fq = self.surface, np.array([0, 0, 0, 1.0])
                oa = self.origin(a)
                local = (oa - fp) @ qmat(fq)  # a's origin in the frame
                cl = (llo + lhi) / 2
                v = float(np.linalg.norm(local - cl))
                gap = float(np.linalg.norm(np.maximum(0.0, np.maximum(llo - local, local - lhi))))
                return v, {"mode": "origin_to_region_centre(frame pose)", "frame": frame or "work_surface",
                           "distance_to_box": round(gap, 5), "centre": [round(x, 4) for x in fp + qmat(fq) @ cl]}
            oa, ob = self.origin(a), self.origin(b)
            v = float(np.linalg.norm(oa - ob))
            det = {"mode": "origin_distance"}
            try:
                la, ha = self.aabb(a)
                lb, hb = self.aabb(b)
                det["aabb_centre_distance"] = round(float(np.linalg.norm((la + ha) / 2 - (lb + hb) / 2)), 5)
                pa, pb = self.points(a), self.points(b)
                det["closest_point_gap"] = round(float(np.sqrt(((pa[:, None, :] - pb[None]) ** 2).sum(-1).min())), 5)
            except Exception:  # noqa: BLE001
                pass
            return v, det
        if m == "height":
            o = self.origin(a)
            det = {"origin_z": round(float(o[2]), 5), "work_surface_z": float(self.surface[2])}
            if b:
                # above b: an object's ORIGIN (the builders' "signed world z(a) - z(b)" between body origins,
                # caryx EM1-0586 -- a bottle in a dish's recessed well), a support slab's TOP face ("above the
                # tabletop", EM1-0721; 6172fe's dustpan on its table)
                kind = str(((self.info.get("bodies") or {}).get(b) or {}).get("kind", ""))
                support = "Static" in kind if kind else not self.body_of(b)
                if not support and self.deformable_of(b) is None:
                    ref = float(self.origin(b)[2])
                    det["b_ref"] = "origin"
                else:
                    ref = float(self.aabb(b)[1][2])
                    det["b_ref"] = "top"
                det["b_ref_z"] = round(ref, 5)
                return float(o[2]) - ref, det
            return float(o[2]) - float(self.surface[2]), det
        if m == "speed":
            v, why = self._speed(a)
            return v, ({"note": why} if why else {"mode": "finite_difference_of_origin"})
        if m == "upright":
            d = self.deformable_of(a)
            axis_name = args.get("axis") if isinstance(args.get("axis"), str) else None
            if axis_name:
                if d is None or "mouth" not in axis_name:
                    raise Unmeasurable(f"upright axis {axis_name!r} not defined for {a!r}")
                # rss.bag's own frame: local +x runs from the sewn (closed) end to the mouth
                # (robosimstudio_materials/bag.py). The builders' definition: dot(normalize(mouth centroid - sewn
                # bottom centroid), world up), on the same particles as they move.
                ref = self.deform_ref.get(d)
                cur = self.deform_points(d)
                if ref is None or len(cur) != len(ref):
                    raise Unmeasurable(f"upright of {a!r}: no start shape to find its sewn end and mouth")
                q0 = ((self.info.get("bodies") or {}).get(a) or {}).get("quat") or [0, 0, 0, 1]
                d0 = qmat(q0) @ np.array([1.0, 0.0, 0.0])
                proj = (ref - ref.mean(axis=0)) @ d0
                lo_q, hi_q = np.quantile(proj, [0.1, 0.9])
                bottom, mouth = proj <= lo_q, proj >= hi_q
                v = cur[mouth].mean(axis=0) - cur[bottom].mean(axis=0)
                val = float(v[2] / (np.linalg.norm(v) or 1.0))
                return val, {"mode": "bag sewn_bottom->mouth (10% end bands)", "n_bottom": int(bottom.sum()),
                             "n_mouth": int(mouth.sum())}
            if d is not None:
                ref = self.deform_ref.get(d)
                if ref is None:
                    raise Unmeasurable(f"upright of deformable {a!r}: no start shape captured")
                cur = self.deform_points(d)
                if len(cur) != len(ref):
                    raise Unmeasurable(f"upright of deformable {a!r}: point count changed")
                # best-fit rotation of its points since the start (Kabsch), times its spec's start orientation
                A, B = ref - ref.mean(axis=0), cur - cur.mean(axis=0)
                U, _, Vt = np.linalg.svd(A.T @ B)
                D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
                Rfit = Vt.T @ D @ U.T
                q0 = ((self.info.get("bodies") or {}).get(a) or {}).get("quat") or [0, 0, 0, 1]
                R = Rfit @ qmat(q0)
                return float(R[2, 2]), {"mode": "deformable_kabsch_x_spec_quat", "spec_quat": q0,
                                        "fit_rotation_deg": round(math.degrees(math.acos(max(-1, min(1, (np.trace(Rfit) - 1) / 2)))), 2)}
            body = self.body_of(a) or self.prim_of(a)
            R = qmat(self.pose(body)[1])
            units = str(self._units or "").lower()
            if units in ("rad", "deg", "degree", "degrees") or (isinstance(b, str) and b):
                # an ANGLE between a's local +z and b's local +z (world +z without b), in the check's units
                ref = qmat(self.pose(self.body_of(b) or self.prim_of(b))[1]) @ [0, 0, 1.0] if isinstance(b, str) and b \
                    else np.array([0, 0, 1.0])
                ang = math.acos(float(np.clip((R @ [0, 0, 1.0]) @ ref, -1, 1)))
                if units.startswith("deg"):
                    ang = math.degrees(ang)
                return ang, {"body": body, "mode": f"angle_between_local_z({'deg' if units.startswith('deg') else 'rad'})",
                             "relative_to": b or "world +z"}
            la = np.asarray(args.get("local_axis") or (args.get("axis") if not isinstance(args.get("axis"), str) else None)
                            or [0, 0, 1], float)
            wa = np.asarray(args.get("world_axis") or [0, 0, 1], float)
            v = float((R @ (la / np.linalg.norm(la))) @ (wa / np.linalg.norm(wa)))
            if args.get("unsigned"):
                v = abs(v)
            return v, {"body": body, "local_axis": la.tolist(), "world_axis": wa.tolist()}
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
