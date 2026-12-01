"""Export a built RoboSimStudio ``rss.Sim`` to a self-contained USD stage that Isaac Sim loads.

RoboSimStudio runs on Newton and can *import* USD but not write a physics stage.
This walks the compiled ``newton.Model`` -- the one thing every scene, cell,
robot and asset compiles down to -- at the sim's current state, and authors:

* UsdPhysics rigid bodies (mass, centre of mass, principal inertia), colliders
  (analytic prims where PhysX has them, meshes with a collision approximation
  otherwise) and physics materials (friction, restitution);
* articulations (``ArticulationRootAPI``) with revolute / prismatic / fixed /
  spherical / D6 joints, their limits, PD drives held at the current pose, and
  the current joint positions (``PhysicsJointStateAPI``);
* the look: RoboSimStudio's own ``UsdPreviewSurface`` finishes and textures,
  the twin's scenery and lights, and every scene camera with its exact
  intrinsics;
* deformables as visual-only meshes / points (PhysX deformables are a different
  model; this is said in the manifest, never silently).

Everything a stage references is copied beside it, so the folder can be moved
to the NAS or a GPU host as is. ``manifest.json`` records what was exported and
every approximation made.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

SCHEMA = "rss-isaac-export/1"
ROOT = "/root"


def _spec_is(spec, cls_name: str) -> bool:
    """Whether a spec is (a subclass of) the RoboSimStudio spec class named cls_name (PaperSpec, TapeSpec): by
    type, since twins rename entity (rss.paper(entity="card_paper") with an EntityPaper subclass)."""
    return any(c.__name__ == cls_name for c in type(spec).__mro__)


# newton.GeoType / JointType / ShapeFlags values (checked against newton 1.7 at import).
_GEO = dict(PLANE=1, HFIELD=2, SPHERE=3, CAPSULE=4, ELLIPSOID=5, CYLINDER=6, BOX=7, MESH=8, CONE=9, CONVEX_MESH=10, GAUSSIAN=11)
_JOINT = dict(PRISMATIC=0, REVOLUTE=1, BALL=2, FIXED=3, FREE=4, DISTANCE=5, D6=6, CABLE=7)
_VISIBLE, _COLLIDE, _SITE = 1, 2, 8
_INF_LIMIT = 1e5  # Newton writes +-1e6 (or inf) for "no limit".
RSS_BEND_PER_EDGE = 0.0216
"""Newton VBD: a membrane's plate bending rigidity B [N m] ~= RSS_BEND_PER_EDGE x edge_ke x (median edge length of
its mesh), measured by cantilever: 3.15e-4 m per unit edge_ke on a 14.6 mm mesh; VBD bending softens on a finer
mesh (on 4.9 mm the same edge_ke drooped out of the measurable band), so the twin's own mesh is the reference."""
PHYSX_BEND_H3 = 0.6
"""PhysX 110.4 surface deformable: B [N m] ~= PHYSX_BEND_H3 x surfaceBendStiffness x thickness^3 (cantilever fit,
0.53 at 4 mm, 0.77 at 2 mm, 14.6 mm mesh, 960 Hz, 16 iterations; stiffer settings are solver-limited)."""
PHYSX_SHELL_BEND_H3 = 0.42
"""PhysX 110.4 surface deformable at SHELL_SOLVER_ITERATIONS (fx7c, 2026-11-14, ~/rss/fixes/f7c/cal on l4k): plate bending
rigidity B [N m] ~= PHYSX_SHELL_BEND_H3 x surfaceBendStiffness x h^3, clamped-strip cantilevers (elastica fit, sleep and
settling damping off), 0.05-1 mm, E 1e6-2e8, 4-12 mm meshes with >= 10 elements along the strip, 500 Hz (cases and
spread in fx7c/STATE_7c.md); at PhysX's default 16 iterations a stiff sheet stays far softer whatever is written."""
SHELL_SOLVER_ITERATIONS = 64
"""Solver position iterations of a SuperDex shell's PhysX sheet, the count PHYSX_SHELL_BEND_H3 was fitted at. PhysX's
surface bending is iteration-dependent (fx7c/cal, 1 mm E 1e7 strip, 4 mm mesh, same surfaceBendStiffness: 12 % of
the target rigidity at PhysX's default 16, 47 % at 32, 100 % at 64, 143 % at 128): the two are a pair."""
STICK_FILM_CONV_C0, STICK_FILM_CONV_ALPHA0, STICK_FILM_CONV_P = 2176.0, 620.0, 0.78
"""Convergence of a PhysX 110.4 surface deformable's membrane (fx7c, 2026-11-15, hanging sheet under a known load, the
film's pull on its top-row bonds vs the weight below them; ~/rss/fixes/f7c/rt/cal/cal7-11): at n solver iterations the
sheet is s = 1 + C / n^2 times softer than its E h (PhysX's default 16: 9.5x for 3696's tape at 960 Hz, 70x for
019fd9b5's at 500 Hz, 335x for GX011526's liner), with C = C0 (alpha / alpha0)^P, alpha = E h dt^2 / (rhoA s^2) the
sheet's stiffness per node and step (s its median edge). Fitted on 3696 tape (alpha 620: 16 -> 9.5x, 64 -> 1.2-1.4x,
128 -> 0.92-1.10x), 019fd9b5 tape (5400: 16 -> 70x, 64 -> 4.7x, 128 -> 1.8x) and GX011526 liner (53000: 16 -> 335x,
128 -> 5.2x, 255 -> 1.4-1.8x); conservative between the fit points."""
STICK_FILM_SOFTNESS_TOL = 0.15
"""A stick/tape film gets the iterations that bring its residual softness C / n^2 under this (the readout gate's bar is 20 %)."""
PHYSX_MAX_ITERATIONS = 255
"""PhysX's largest solver position iteration count."""
BAG_REST_OFFSET_M = 1.0e-3  # where SuperDex rests a bag on a collider: its penalty stand-off (see _surface_deformable)


def _check_newton_enums() -> None:
    import newton

    for name, value in _GEO.items():
        if hasattr(newton.GeoType, name) and int(getattr(newton.GeoType, name)) != value:
            raise RuntimeError(f"newton.GeoType.{name} changed; update rss_isaac_export")
    for name, value in _JOINT.items():
        if hasattr(newton.JointType, name) and int(getattr(newton.JointType, name)) != value:
            raise RuntimeError(f"newton.JointType.{name} changed; update rss_isaac_export")


SCREW_MIN_DAMPING = 2e-4
"""The least angular damping [N m s/rad] a threaded screw's turn joint gets: PhysX's rack-and-pinion creeps
without one (an undamped 20 g screw on a 2 mm pitch wound itself 7 mm out in 0.5 s at rest; at 5.7e-4 it
crept 0.02 mm)."""
SCREW_SLIDE_HOLD_S = 0.05   # the carrier slide's velocity hold while the thread is off (time constant, s)


SCREW_LIGHT_INERTIA = 1e-7
"""A screw lighter than this about its axis [kg m^2] (a few grams of terminal screw) gets a stiffer threaded
chain: PhysX's slide/turn/gear around a 1.5 g, 0.5 mm-pitch screw (I = 7.7e-9) leaves micron errors on the slide
that the gear (-720000 deg/m) turns into rotation -- 0.029 rad at rest in 1.5 s (2026-11-07, 019fd4de; the same
with the screw's joint deleted from the asset by hand), over the gate's 0.02 rad; damping x100 changed nothing."""

SCREW_LIGHT_ITERATIONS = 64
"""solverPositionIterationCount on such a screw and its carrier (alone: 0.014 rad; the island's default is 32)."""

SCREW_CARRIER_MIN_INERTIA = 1e-6
SCREW_CLAMP_SLIP_DEG_S = 0.05
"""A clamping screw's clamp joint (rss.screw clamps=): its turn about the axis is a velocity-0 angular drive capped
at the clamp's friction torque (Coulomb friction, as the threaded turn's in mech_runtime), saturating from this slip
speed up: a part pushed with less than the clamp torque creeps at most this fast times torque / clamp torque
(0.05 deg/s: < 1 deg in 20 s); one pushed harder slips against the full clamp torque."""
"""Such a carrier's rotational inertia floor [kg m^2]. The carrier is fictitious (no collider, no gravity, its
rotation locked to the hole by the slide); its inertia only conditions the chain. With the iterations: 0.008 rad."""


# ----------------------------------------------------------------- small math
def _quat_xyzw_to_gf(q) -> Any:
    from pxr import Gf

    x, y, z, w = (float(v) for v in q)
    return Gf.Quatf(w, x, y, z)


def _quat_mul(a, b) -> np.ndarray:
    """Hamilton product of xyzw quaternions."""
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return np.array(
        [
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw,
            aw * bw - ax * bx - ay * by - az * bz,
        ]
    )


def _quat_from_two(u, v) -> np.ndarray:
    """Shortest rotation (xyzw) taking unit vector u onto unit vector v."""
    u = np.asarray(u, float) / np.linalg.norm(u)
    v = np.asarray(v, float) / np.linalg.norm(v)
    d = float(np.dot(u, v))
    if d > 1 - 1e-9:
        return np.array([0.0, 0.0, 0.0, 1.0])
    if d < -1 + 1e-9:
        axis = np.cross(u, [1.0, 0.0, 0.0])
        if np.linalg.norm(axis) < 1e-6:
            axis = np.cross(u, [0.0, 1.0, 0.0])
        axis /= np.linalg.norm(axis)
        return np.array([*axis, 0.0])
    c = np.cross(u, v)
    q = np.array([*c, 1.0 + d])
    return q / np.linalg.norm(q)



def _is_heap(spec) -> bool:
    """rss.heap returns a ParticleBodySpec with entity "heap"; agents often rename the entity (e.g. "oat_heap")."""
    return spec is not None and (type(spec).__name__ == "ParticleBodySpec" or "heap" in str(getattr(spec, "entity", "")))

def _quat_conj(q) -> np.ndarray:
    """Inverse rotation of a unit quaternion, xyzw."""
    q = np.asarray(q, float)
    return np.array([-q[0], -q[1], -q[2], q[3]])


def _quat_rotate(q, v) -> np.ndarray:
    x, y, z, w = q
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return r @ np.asarray(v, float)


def _mat_to_quat_xyzw(r: np.ndarray) -> np.ndarray:
    t = np.trace(r)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [(r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s, 0.25 * s]
    elif r[0, 0] > r[1, 1] and r[0, 0] > r[2, 2]:
        s = math.sqrt(1.0 + r[0, 0] - r[1, 1] - r[2, 2]) * 2
        q = [0.25 * s, (r[0, 1] + r[1, 0]) / s, (r[0, 2] + r[2, 0]) / s, (r[2, 1] - r[1, 2]) / s]
    elif r[1, 1] > r[2, 2]:
        s = math.sqrt(1.0 + r[1, 1] - r[0, 0] - r[2, 2]) * 2
        q = [(r[0, 1] + r[1, 0]) / s, 0.25 * s, (r[1, 2] + r[2, 1]) / s, (r[0, 2] - r[2, 0]) / s]
    else:
        s = math.sqrt(1.0 + r[2, 2] - r[0, 0] - r[1, 1]) * 2
        q = [(r[0, 2] + r[2, 0]) / s, (r[1, 2] + r[2, 1]) / s, 0.25 * s, (r[1, 0] - r[0, 1]) / s]
    q = np.asarray(q, float)
    return q / np.linalg.norm(q)


def _finite_limit(v: float) -> bool:
    return math.isfinite(v) and abs(v) < _INF_LIMIT


# ----------------------------------------------------------------- naming
class _Names:
    def __init__(self) -> None:
        self._used: set[str] = set()

    def __call__(self, parent: str, label: str, fallback: str) -> str:
        tail = (label or fallback).rstrip("/").split("/")[-1] or fallback
        safe = re.sub(r"[^A-Za-z0-9_]", "_", tail)
        if not safe or safe[0].isdigit():
            safe = f"_{safe}"
        path, n = f"{parent}/{safe}", 1
        while path in self._used:
            n += 1
            path = f"{parent}/{safe}_{n}"
        self._used.add(path)
        return path


# ----------------------------------------------------------------- exporter
def _segment_distance(p1, q1, p2, q2) -> float:
    """Closest distance between segments p1-q1 and p2-q2."""
    d1, d2, w = q1 - p1, q2 - p2, p1 - p2
    a, e, f = float(d1 @ d1), float(d2 @ d2), float(d2 @ w)
    if a < 1e-18 and e < 1e-18:
        return float(np.linalg.norm(w))
    if a < 1e-18:
        s, t = 0.0, float(np.clip(f / e, 0.0, 1.0))
    else:
        c = float(d1 @ w)
        if e < 1e-18:
            s, t = float(np.clip(-c / a, 0.0, 1.0)), 0.0
        else:
            bb = float(d1 @ d2)
            den = a * e - bb * bb
            s = float(np.clip((bb * f - c * e) / den, 0.0, 1.0)) if den > 1e-18 else 0.0
            t = (bb * s + f) / e
            if t < 0.0:
                t, s = 0.0, float(np.clip(-c / a, 0.0, 1.0))
            elif t > 1.0:
                t, s = 1.0, float(np.clip((bb - c) / a, 0.0, 1.0))
    return float(np.linalg.norm(p1 + d1 * s - (p2 + d2 * t)))


@dataclasses.dataclass
class ExportOptions:
    world: int = 0
    """Which Newton world to export (shapes/bodies in world -1 are always included)."""
    dynamic_mesh_approximation: str = "convexHull"
    """PhysX collision approximation for a triangle mesh on a moving body: convexHull (default: MuJoCo, which steps
    RoboSimStudio's rigid bodies, collides every mesh as its convex hull; convexDecomposition tipped a stool's
    stacked leg frames 13 cm) | convexDecomposition | sdf."""
    sdf_resolution: int = 256
    hold_start_pose: bool = True
    """Drive targets = the exported joint positions (the stage starts at rest); the sim's targets go to the manifest."""
    max_depenetration_velocity: float | None = 0.05
    """Cap [m/s] on how fast PhysX pushes overlapping bodies apart (physxRigidBody:maxDepenetrationVelocity, PhysX
    default 3). RoboSimStudio's MuJoCo rests piles and chainmail with sub-millimetre overlaps it tolerates; PhysX
    resolved them at 3 m/s and threw parts (chainmail 2.4 m, stock parts 15 cm). At 0.05 they separate over a few
    frames: 5 of 13 failing pile scenes passed, 14 passing scenes unchanged or better. None leaves PhysX's default."""
    soft_uncap: str = __import__("os").environ.get("RSS_SOFT_UNCAP", "all")
    """Where a stage has deformables, which rigid bodies lose the maxDepenetrationVelocity cap: "all" (default),
    "near" (robot links + bodies within ``soft_uncap_margin`` of a deformable's start bounds) or "off" (old
    behaviour). PhysX GPU deformable<->rigid contacts are resolved as depenetration of the rigid body, so the cap also
    caps the contact: at 0.05 m/s a 0.15 kg wallet dropped 3 cm fell straight through a film sleeve onto the table,
    and so did a harness finger pad given the cap (2026-11-12, ~/rss/filmtest/repro_drop.py); uncapped, both rest on
    the film. "all" because the bodies that must push on film (wallets packed into sleeves, robot fingers) usually
    start away from it."""
    soft_uncap_margin: float = float(__import__("os").environ.get("RSS_SOFT_UNCAP_MARGIN", "0.05"))
    soft_uncap_min_mass: float = float(__import__("os").environ.get("RSS_SOFT_UNCAP_MIN_KG", "0.005"))
    """Bodies lighter than this [kg] keep the depenetration cap even in film stages: small parts (clasps, pins,
    buckles) that start nested in piles or on bags were pushed 37-48 mm at rest when uncapped (8be6936c); light
    items need little film force anyway. 0 uncaps everything."""
    soft_pile_min: int = int(__import__("os").environ.get("RSS_SOFT_PILE_MIN", "5"))
    """A light body keeps a cap only in a cluster of at least this many light bodies in mutual contact."""
    soft_light_cap: float | None = float(__import__("os").environ.get("RSS_SOFT_LIGHT_CAP", "0.2")) or None
    """Bodies under soft_uncap_min_mass get this cap [m/s] instead of keeping the exporter's 0.05 (None keeps it)."""
    soft_cap: float | None = float(__import__("os").environ["RSS_SOFT_CAP"]) if __import__("os").environ.get("RSS_SOFT_CAP") else None
    """Instead of removing the cap where soft_uncap selects a body, set it to this [m/s] (e.g. 0.2 or 0.5: film
    contact holds, starts that overlap are still pushed apart gently). None = remove it (PhysX default 3 m/s)."""
    physics_hz: float | None = None
    """PhysX steps per second; None takes the sim's own step rate."""
    file_name: str = "scene.usda"
    rod_max_segments: int = 24
    """SuperDex rods (cables, cords, bands) become chains of at most this many rigid capsules: a rod with more
    centerline elements has consecutive elements merged into one capsule each (drawn element by element still)."""
    rods: str = "physical"
    """SuperDex rods: "physical" (capsule chains, ``_rod_chain``) or "visual" (frozen visual-only snapshots, as
    before capsule chains)."""
    solver_type: str = "TGS"
    """PhysX solver (``physxScene:solverType``): TGS, or PGS for a scene whose delivered export was switched to PGS
    because it fails the Isaac rest check under GPU TGS (the switch is recorded in its manifest as ``"solver"``; a
    re-export must keep it, ``--solver``)."""
    include_lights: bool = True
    include_scenery: bool = True
    deformable_rigid_material_api: bool = False
    """Also apply UsdPhysics.MaterialAPI to deformable materials (as before). It makes PhysX ignore the deformable
    material (Young's modulus, thickness, bend stiffness, density): keep False."""
    cloth_sim_edge_m: float | None = None
    """Cloth (surface deformables): split each triangle so the simulation mesh's median edge is about this long
    [m] (uniform conforming split, k = round(median / target) parts per edge; the rest shape and the RoboSimStudio
    state map on exactly). None keeps RoboSimStudio's own triangles."""
    cloth_solver_iterations: int | None = None
    """physxDeformableBody:solverPositionIterationCount for cloth; None: PhysX's 16, or 32 when cloth_sim_edge_m split
    the sheet."""
    cloth_render: str = "sim"
    """Cloth render geometry: "sim" (the simulation mesh is drawn, as before), "skinned" (a Loop-subdivided mesh
    embedded on the simulation mesh with OmniPhysics' bind pose: Xform root with the body API, ``simMesh`` child
    with purpose guide, ``skinMesh`` child; PhysX moves the skin) or "subdiv" (the simulation mesh is drawn with
    ``subdivisionScheme = loop`` and a refinement level: the renderer smooths it every frame)."""
    cloth_render_levels: int = 2
    """Loop levels for cloth_render "skinned" / refinement level for "subdiv"."""
    cloth_rest_bend: str = "auto"
    """``omniphysics:restBendAnglesDefault``: "flat" (unauthored, as before: PhysX's flatDefault, every rest dihedral
    0: a folded case springs open once it has bending), "rest" (restShapeDefault: the rest shape's own dihedrals) or
    "auto" (rest unless the RoboSimStudio material has zero_rest_angle, as RoboSimStudio does). A sheet RoboSimStudio
    steps on SuperDex is a Koiter shell whose rest curvature is its built shape (zero_rest_angle only zeroes Newton's edge
    angles); its exact counterpart, restShapeDefault, is written for them (RSS_SUPERDEX_SHELL_REST=0 opts out, see _surface_deformable)."""
    cloth_fold_rest_deg: float = 90.0
    """With cloth_rest_bend "auto", a zero_rest_angle sheet whose rest shape has a crease sharper than this [deg]
    (folded, a flattened sleeve) keeps its rest dihedrals instead of PhysX's flat ones."""
    cloth_bend: str | float = "calibrated"
    """surfaceBendStiffness: "calibrated" (the RoboSimStudio sheet's measured bending rigidity, see
    RSS_BEND_PER_EDGE / PHYSX_BEND_H3) | "capped" (before: 12(1-nu^2) edge_ke / h^3 capped at E, ~400x too stiff once
    PhysX reads the material) | "none" (unauthored: PhysX then bends next to nothing) | a number (written as is)."""


class _Exporter:
    def __init__(self, sim, out_dir: Path, opts: ExportOptions) -> None:
        from pxr import Usd, UsdGeom, UsdPhysics

        _check_newton_enums()
        self.sim, self.opts = sim, opts
        self.model = sim.model
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.stage_path = self.out / opts.file_name
        self.stage = Usd.Stage.CreateNew(str(self.stage_path))
        UsdGeom.SetStageUpAxis(self.stage, UsdGeom.Tokens.z)
        UsdGeom.SetStageMetersPerUnit(self.stage, 1.0)
        UsdPhysics.SetStageKilogramsPerUnit(self.stage, 1.0)
        root = UsdGeom.Xform.Define(self.stage, ROOT)
        self.stage.SetDefaultPrim(root.GetPrim())
        self.names = _Names()
        self.notes: list[str] = []
        self.unsupported: Counter = Counter()
        self.counts: Counter = Counter()
        self.body_path: dict[int, str] = {}
        self.joint_paths: dict[str, str] = {}
        self.joint_index_path: dict[int, tuple[str, str]] = {}  # newton joint -> (prim path, Revolute|Prismatic)
        self.shape_paths: dict[int, str] = {}  # newton shape -> its prim (a latch's screen is found by it)
        self._phys_mats: dict[tuple, Any] = {}
        handles = getattr(getattr(sim, "scene", None), "handles", None)
        self.finishes = dict(getattr(handles, "finishes", None) or {})
        self.surface_z = float(getattr(handles, "surface_z", 0.0) or 0.0)
        from robosimstudio.solvers.render.rtx import _MaterialLibrary

        self.library = _MaterialLibrary(self.stage, root=f"{ROOT}/Looks")

    # .................................................. model access
    def _np(self, name: str):
        v = getattr(self.model, name, None)
        if v is None:
            return None
        return v.numpy() if hasattr(v, "numpy") else np.asarray(v)

    def _in_world(self, worlds, i: int) -> bool:
        if worlds is None:
            return True
        w = int(worlds[i])
        return w == -1 or w == self.opts.world

    def _body_q(self) -> np.ndarray:
        built = self._np("body_q").astype(np.float64)
        q = getattr(self.sim, "_body_q", None)
        q = q() if callable(q) else q
        if q is None or len(q) != self.model.body_count:
            return built
        q = np.asarray(q, dtype=np.float64)
        if not np.isfinite(q).all():
            # The as-built body poses for the blown-up rows: forward kinematics of the joint coordinates (with their
            # own non-finite entries put back as built), so links and joint states agree. model.body_q alone did not:
            # it left a robot's links 26 cm from where its joint states put them.
            try:
                import newton
                import warp as wp

                st = self.model.state()
                jq = self._joint_q()
                st.joint_q.assign(wp.array(jq.astype(np.float32), dtype=float, device=self.model.device))
                newton.eval_fk(self.model, st.joint_q, st.joint_qd, st)
                fk = st.body_q.numpy().astype(np.float64)
                if np.isfinite(fk).all():
                    built = fk
            except Exception as exc:  # noqa: BLE001
                self.notes.append(f"forward kinematics for non-finite bodies failed ({exc}); used model.body_q")
        q = self._finite_or_built(q, built, "bodies")
        return self._escaped_to_built(q, self._np("body_q").astype(np.float64))

    ESCAPE_M = 1.0  # a body this far from where the scene built it left the scene during the settle

    def _escaped_to_built(self, q: np.ndarray, built: np.ndarray) -> np.ndarray:
        """Bodies RoboSimStudio's settle threw out of the scene, put back where the scene built them.

        A finite but escaped pose (a dustpan at x = 3.5 km, a glue stick 15 m up) passes the non-finite guard, and in
        Isaac the body has nothing under it: it free-falls 11.06 m over the 1.5 s check (0.5 g t^2). Five scenes
        failed that way. Rows more than ``ESCAPE_M`` from their as-built position, or below the support surface by
        as much, are exported at the as-built pose.
        """
        if len(built) != len(q):
            return q
        d = np.linalg.norm(q[:, :3] - built[:, :3], axis=1)
        bad = (d > self.ESCAPE_M) | (q[:, 2] < self.surface_z - self.ESCAPE_M)
        bad &= np.isfinite(built).all(axis=1)
        # Loose things only. A link's as-built pose need not agree with its joint coordinates (model.body_q left a
        # robot's links 26 cm off them), so a jointed body put back alone would start torn off its chain.
        jt, jc = self._np("joint_type"), self._np("joint_child")
        if jt is not None and jc is not None:
            import newton

            free_types = {int(newton.JointType.FREE)}
            if hasattr(newton.JointType, "DISTANCE"):
                free_types.add(int(newton.JointType.DISTANCE))
            jointed = np.zeros(len(q), bool)
            for t, c in zip(jt, jc):
                if 0 <= int(c) < len(q) and int(t) not in free_types:
                    jointed[int(c)] = True
            if (bad & jointed).any():
                self.counts["escaped_jointed_bodies_left"] = int((bad & jointed).sum())
            bad &= ~jointed
        if bad.any():
            q = q.copy()
            q[bad] = built[bad]
            self.counts["escaped_bodies_reset_to_built"] = int(bad.sum())
            self.escaped = {int(i): round(float(d[i]), 3) for i in np.flatnonzero(bad)}
            self.notes.append(f"{int(bad.sum())} bodies had left the scene in RoboSimStudio's settle (up to "
                              f"{float(d[bad].max()):.2f} m from where it built them) and were exported as built")
        return q

    def _finite_or_built(self, state: np.ndarray, built: np.ndarray, what: str) -> np.ndarray:
        """The simulated state, with any non-finite row put back at its as-built value.

        A twin whose robot blew up in RoboSimStudio before export (its joints NaN in the stepped state, finite in
        the model) used to export NaN poses, and PhysX then refused every shape on those links: Isaac loaded 7 of
        23 bodies. The as-built pose is where the scene put them, so it is the pose to hand Isaac.
        """
        bad = ~np.isfinite(state).reshape(len(state), -1).all(axis=1)
        if bad.any() and len(built) == len(state):
            state = state.copy()
            state[bad] = built[bad]
            self.counts[f"nonfinite_{what}_reset_to_built"] = int(bad.sum())
            note = (f"{int(bad.sum())} {what} were non-finite in RoboSimStudio's stepped state (the twin blew up "
                    "before export) and were exported at their as-built values")
            if note not in self.notes:
                self.notes.append(note)
        return state

    def _friction_effort(self, frictionloss: float, j: int, child: int, xc, axis, kids: dict, jp, jc, name: str) -> float:
        """MuJoCo's joint friction loss (a Coulomb torque, N m, or force, N) as PhysX's joint friction effort
        (``PhysxJointAxisAPI:<axis>:static/dynamicFrictionEffort``, Isaac 6.2), the same quantity in the same units.

        Before, it went out as the unitless ``jointFriction`` coefficient, frictionloss / (m g (1 + d)) with m the
        joint's subtree mass at rest. That guess is wrong whenever the joint carries a load other than its own subtree:
        a caster wheel carries its share of the frame, so its friction came out of a wrong load. The effort needs no load.

        A free-spinning wheel the tree stands on (a revolute about the level axis of a cylinder collider on a leaf body
        that reaches the tree's lowest point, in a tree whose root is a free body) also gets the twin's tyre
        rolling resistance, ``mu_rolling`` (m) times the wheel's load, as friction effort. PhysX shapes have no rolling
        friction. The load is the weight of the wheel's whole articulation tree shared equally over its wheels.
        """
        if frictionloss < 0 or not math.isfinite(frictionloss):
            frictionloss = 0.0
        roll, load_kg, mu_r = 0.0, None, None
        wheel = self._wheel_shape(j, child, xc, axis, kids)
        if wheel is not None:
            mur = self._np_cached("shape_material_mu_rolling")
            mu_r = float(mur[wheel]) if mur is not None and wheel < len(mur) else 0.0
            if mu_r > 0 and math.isfinite(mu_r):
                tree, n_wheels, floating = self._wheel_tree(child, jp, jc, kids)
                mass = self._np("body_mass")
                # a knob on a world-anchored machine, or a flywheel/roller up on a free-standing one, rolls on nothing
                if mass is not None and n_wheels and floating and self._wheel_supports(wheel, child, tree):
                    load_kg = float(sum(float(mass[b]) for b in tree)) / n_wheels
                    roll = mu_r * load_kg * 9.81
        eff = frictionloss + roll
        if eff > 0:
            self.counts["joint_friction_effort"] += 1
            if roll > 0:
                self.counts["wheel_rolling_resistance"] += 1
            rec = {"frictionloss": frictionloss, "effort": round(eff, 7)}
            if wheel is not None:
                rec.update({"wheel_mu_rolling_m": mu_r, "wheel_load_kg": None if load_kg is None else round(load_kg, 5),
                            "rolling_effort": round(roll, 7)})
            self.__dict__.setdefault("joint_friction_efforts", {})[name] = rec
        return eff

    def _wheel_shape(self, j: int, child: int, xc, axis, kids: dict):
        """The cylinder collider that makes ``child`` a wheel of joint ``j`` (a leaf body, a cylinder coaxial with the
        joint axis), or None."""
        if kids.get(child) or self.shape_body is None or self.shape_type is None:
            return None
        a = np.asarray(axis, float)
        if not np.isfinite(a).all() or np.linalg.norm(a) < 1e-9:
            return None
        a = _quat_rotate(np.asarray(xc[3:7], float), a / np.linalg.norm(a))  # joint axis in the child body frame
        anchor = np.asarray(xc[:3], float)
        for s in np.nonzero(np.asarray(self.shape_body) == child)[0]:
            s = int(s)
            if int(self.shape_type[s]) != _GEO["CYLINDER"] or not (int(self.shape_flags[s]) & _COLLIDE):
                continue
            xf = np.asarray(self.shape_xf[s], float)
            z = _quat_rotate(xf[3:7], np.array([0.0, 0.0, 1.0]))
            r = float(self.shape_scale[s][0])
            off = xf[:3] - anchor
            if abs(abs(float(np.dot(z, a))) - 1.0) < 1e-3 and np.linalg.norm(off - np.dot(off, a) * a) < 0.05 * r:
                return s
        return None

    def _wheel_tree(self, child: int, jp, jc, kids: dict):
        """Bodies of the articulation tree holding ``child``, how many wheels it has, and whether its root is a free
        (floating) body: only then can the wheels roll on something."""
        cache = self.__dict__.setdefault("_wheel_tree_cache", {})
        parent_of = {int(c): int(p) for p, c in zip(jp, jc)}
        root = child
        while parent_of.get(root, -1) >= 0:
            root = parent_of[root]
        if root in cache:
            return cache[root]
        tree, stack = [], [root]
        while stack:
            b = stack.pop()
            if b in tree or b < 0:
                continue
            tree.append(b)
            stack.extend(kids.get(b, []))
        jt, xcs, ax, qd = self._np("joint_type"), self._np("joint_X_c"), self._np("joint_axis"), self._np("joint_qd_start")
        jt_root = [int(jt[jj]) for jj in range(len(jc)) if int(jc[jj]) == root]
        n = sum(1 for jj in range(len(jc)) if int(jc[jj]) in tree and int(jt[jj]) == _JOINT["REVOLUTE"]
                and (w := self._wheel_shape(jj, int(jc[jj]), xcs[jj], ax[int(qd[jj])], kids)) is not None
                and self._wheel_supports(w, int(jc[jj]), tree))  # load is shared over the wheels it stands on
        floating = bool(jt_root) and jt_root[0] == _JOINT["FREE"]
        cache[root] = (tree, n, floating)
        return cache[root]

    def _shape_low_z(self, s: int) -> float | None:
        """Lowest world z of collider ``s`` in the exported (settled) state, or None if it has no extent."""
        b = int(self.shape_body[s])
        if b < 0:
            return None
        bq = np.asarray(self.body_q[b], float)
        xf = np.asarray(self.shape_xf[s], float)
        c = bq[:3] + _quat_rotate(bq[3:7], xf[:3])
        q = _quat_mul(bq[3:7], xf[3:7])
        t, sc = int(self.shape_type[s]), np.asarray(self.shape_scale[s], float)
        if t == _GEO["SPHERE"]:
            return float(c[2] - sc[0])
        if t in (_GEO["CAPSULE"], _GEO["CYLINDER"]):
            z = _quat_rotate(q, np.array([0.0, 0.0, 1.0]))
            reach = sc[1] * abs(z[2]) + (sc[0] if t == _GEO["CAPSULE"] else sc[0] * math.sqrt(max(0.0, 1.0 - z[2] ** 2)))
            return float(c[2] - reach)
        if t == _GEO["BOX"]:
            pts = np.array([[x, y, w] for x in (-1, 1) for y in (-1, 1) for w in (-1, 1)], float) * sc[:3]
        elif t in (_GEO["MESH"], _GEO["CONVEX_MESH"]):
            src = self.shape_source[s] if s < len(self.shape_source) else None
            if src is None or getattr(src, "vertices", None) is None:
                return None
            pts = np.asarray(src.vertices, float).reshape(-1, 3) * sc[:3]
        else:
            return None
        return float(min((c + _quat_rotate(q, v))[2] for v in pts))

    def _wheel_supports(self, s: int, child: int, tree: list) -> bool:
        """Whether wheel collider ``s`` is one the tree stands on: its axis is level and its tyre reaches the tree's
        lowest point (to a quarter radius). Only such a wheel rolls on the ground and carries load; a flywheel or a
        feed roller up on a free-standing machine spins free and must not get rolling resistance."""
        cache = self.__dict__.setdefault("_wheel_support_cache", {})
        if s in cache:
            return cache[s]
        ok = False
        bq = np.asarray(self.body_q[child], float)
        z = _quat_rotate(_quat_mul(bq[3:7], np.asarray(self.shape_xf[s], float)[3:7]), np.array([0.0, 0.0, 1.0]))
        low = self._shape_low_z(s)
        if abs(float(z[2])) < 0.2 and low is not None:
            lows = [self._shape_low_z(int(k)) for k in np.flatnonzero(np.isin(np.asarray(self.shape_body), tree))
                    if int(self.shape_flags[int(k)]) & _COLLIDE and not int(self.shape_flags[int(k)]) & _SITE]
            lows = [v for v in lows if v is not None]
            ok = bool(lows) and low <= min(lows) + max(0.25 * float(self.shape_scale[s][0]), 0.003)
        cache[s] = ok
        return ok

    def _start_target(self, q: float, target: float, name: str) -> float:
        """The stage is the scene at rest where it was exported: each drive holds its joint where it is. A gripper
        exported without the settle (or pressed against a part) sits open while its target is closed, and in
        Isaac snaps 4-5 cm shut. The controller's own target is kept in the manifest (``joint_targets``)."""
        self.__dict__.setdefault("joint_targets", {})[name] = float(target)
        if not math.isfinite(float(target)):  # a blown-up controller; NaN also slips past the comparison below
            self.counts["nonfinite_drive_targets_held"] += 1
            return float(q)
        if self.opts.hold_start_pose and abs(float(target) - float(q)) > 1e-6:
            self.counts["drives_held_at_start_pose"] += 1
            return float(q)
        return float(target)

    def _joint_target(self) -> np.ndarray:
        """What the controller is driving each DOF to (falls back to the current pose)."""
        try:
            return self.sim.pipeline.control.joint_target_q.numpy().astype(np.float64)
        except Exception:  # noqa: BLE001
            return self._joint_q()

    def _rope_ball_joints(self) -> dict[int, tuple[float, float]]:
        """``{joint: (stiffness, damping)}`` for each ball joint with a passive stiffness (MuJoCo's
        ``mujoco:dof_passive_stiffness``) between two capsules: the joints of a rod built for MuJoCo."""
        jt = self._np("joint_type")
        mj = getattr(self.model, "mujoco", None)
        stiff = getattr(mj, "dof_passive_stiffness", None) if mj is not None else None
        if jt is None or stiff is None:
            return {}
        stiff = stiff.numpy()
        damping = self._np("joint_damping")
        qd_start = self._np("joint_qd_start")
        jp, jc = self._np("joint_parent"), self._np("joint_child")
        st, sb = self.shape_type, self.shape_body
        capsule = _GEO["CAPSULE"]
        is_capsule = {int(b) for b, t in zip(sb, st) if int(b) >= 0 and int(t) == capsule}
        out: dict[int, tuple[float, float]] = {}
        for j in np.flatnonzero(jt == _JOINT["BALL"]):
            d0 = int(qd_start[j])
            k = float(stiff[d0]) if d0 < len(stiff) else 0.0
            if k > 0.0 and int(jp[j]) in is_capsule and int(jc[j]) in is_capsule:
                out[int(j)] = (k, float(damping[d0]) if damping is not None and d0 < len(damping) else 0.0)
        return out

    def _joint_q(self) -> np.ndarray:
        built = self._np("joint_q").astype(np.float64)
        try:
            q = self.sim.pipeline.state_0.joint_q.numpy().astype(np.float64)
        except Exception:  # noqa: BLE001 - fall back to the compiled pose
            return built
        return self._finite_or_built(q, built, "joint_coords")

    # .................................................. build
    def run(self) -> dict[str, Any]:
        from pxr import UsdGeom

        m = self.model
        self.shape_type = self._np("shape_type")
        self.shape_body = self._np("shape_body")
        self.shape_flags = self._np("shape_flags")
        self.shape_xf = self._np("shape_transform")
        self.shape_scale = self._np("shape_scale")
        self.shape_world = self._np("shape_world")
        self.shape_color = self._np("shape_color")
        self.shape_opacity = self._np("shape_opacity")
        self.shape_label = list(getattr(m, "shape_label", None) or getattr(m, "shape_key", []) or [])
        self.shape_source = list(getattr(m, "shape_source", []) or [])
        self.body_world = self._np("body_world")
        self.body_label = list(getattr(m, "body_label", None) or getattr(m, "body_key", []) or [])
        self.body_q = self._body_q()

        self._physics_scene()
        for group in ("Static", "Objects", "Robots"):
            UsdGeom.Scope.Define(self.stage, f"{ROOT}/{group}")
        self._bodies_and_joints()
        self._equality_constraints()
        self._mechanisms()
        self._shapes()
        self._deformables()
        self._uncap_near_deformables()
        self._filter_interpenetrating_rods()
        self._held_mechanisms()
        self._tape_snaps()
        self._attachment_filters()
        self._latches()
        self._load_film_iterations()
        self._articulation_break_limits()
        self._gpu_capacities()
        self._cameras()
        if self.opts.include_lights or self.opts.include_scenery:
            self._look()
        self._localize_assets()
        self.stage.GetRootLayer().Save()
        return self._manifest()

    def _physics_scene(self) -> None:
        from pxr import Gf, Sdf, UsdPhysics

        scene = UsdPhysics.Scene.Define(self.stage, f"{ROOT}/PhysicsScene")
        g = self._np("gravity")
        g = np.asarray(g, float).reshape(-1, 3)[0] if g is not None else np.array([0.0, 0.0, -9.81])
        mag = float(np.linalg.norm(g))
        scene.CreateGravityDirectionAttr(Gf.Vec3f(*(g / mag if mag > 0 else [0, 0, -1])))
        scene.CreateGravityMagnitudeAttr(mag)
        hz = self.opts.physics_hz
        if hz is None:
            dt = getattr(getattr(self.sim, "scene", None), "pipeline", None)
            dt = getattr(dt, "sim_dt", None)
            hz = 1.0 / float(dt) if dt else 240.0
        prim = scene.GetPrim()
        prim.AddAppliedSchema("PhysxSceneAPI")
        prim.CreateAttribute("physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt).Set(int(round(hz)))
        prim.CreateAttribute("physxScene:enableGPUDynamics", Sdf.ValueTypeNames.Bool).Set(False)
        solver = str(self.opts.solver_type or "TGS").upper()
        if solver not in ("TGS", "PGS"):
            raise ValueError(f"solver_type {self.opts.solver_type!r}: TGS or PGS")
        prim.CreateAttribute("physxScene:solverType", Sdf.ValueTypeNames.Token).Set(solver)
        if solver != "TGS":
            self.notes.append("PhysX solver switched TGS->PGS: this scene fails the Isaac rest check under GPU TGS "
                              "(stacked/resting parts slide) and passes under PGS.")
        prim.CreateAttribute("physxScene:enableCCD", Sdf.ValueTypeNames.Bool).Set(True)
        self.physics_hz = int(round(hz))

    def _gpu_capacities(self) -> None:
        """PhysX GPU buffer capacities sized to a stage with rod chains.

        PhysX's GPU broadphase and narrowphase have fixed-size buffers (``PxGpuDynamicsMemoryConfig``); past one,
        it logs "needs to increase ..." once and *drops* the interactions that did not fit. A stage of capsule
        chains has hundreds to thousands of small bodies, and the defaults (1024 aggregate pairs: every articulation,
        a tray or bin exported with a fixed joint included, is an aggregate) overflowed: 157 bands in a bin fell
        through its floor and blew up on the table below (egoinfinity 84bc5f5c: foundLostAggregatePairs 1878 > 1024),
        760 bands in cases likewise (019fdf9c: foundLostPairs 313795 > 262144). Sized by the stage's rigid-body
        count, never below PhysX's defaults; a stage without rods keeps PhysX's defaults."""
        from pxr import Sdf, UsdPhysics

        if not self.counts.get("rod_bodies"):
            return
        n = sum(1 for p in self.stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI))

        def pow2(x: float, lo: int, hi: int) -> int:
            return int(min(hi, max(lo, 1 << max(0, int(math.ceil(math.log2(max(1.0, x))))))))

        caps = {
            "gpuFoundLostPairsCapacity": pow2(64 * n, 1 << 18, 1 << 22),
            "gpuFoundLostAggregatePairsCapacity": pow2(16 * n, 1 << 12, 1 << 20),
            "gpuTotalAggregatePairsCapacity": pow2(16 * n, 1 << 12, 1 << 20),
            "gpuMaxRigidContactCount": pow2(128 * n, 1 << 19, 1 << 23),
            "gpuMaxRigidPatchCount": pow2(32 * n, 1 << 17, 1 << 21),
        }
        prim = self.stage.GetPrimAtPath(f"{ROOT}/PhysicsScene")
        for k, v in caps.items():
            prim.CreateAttribute(f"physxScene:{k}", Sdf.ValueTypeNames.UInt).Set(v)
        self.gpu_capacities = caps

    # .................................................. bodies and joints
    def _bodies_and_joints(self) -> None:
        from pxr import Gf, UsdGeom, UsdPhysics

        m = self.model
        jt = self._np("joint_type")
        jp, jc = self._np("joint_parent"), self._np("joint_child")
        jworld = self._np("joint_world")
        jart = self._np("joint_articulation")
        jlabel = list(getattr(m, "joint_label", None) or getattr(m, "joint_key", []) or [])
        n_j = int(m.joint_count)

        # A button's or a switch's joint (rss.button, rss.switch) is the mechanism's: exported by _device as a
        # maximal-coordinate joint with its drive, its part a plain rigid body (not a one-joint articulation).
        # A latch (rss.latch) only reads a joint: the joint it reads stays the asset's (or the button's).
        self.device_joints = {int(m.joint) for m in self._mechanism_items()
                              if getattr(m, "joint", -1) >= 0 and getattr(m.spec, "type", "") != "latch"}
        # A rod built for MuJoCo (``add_capsule_chain(joint="ball")``) is capsules on *sprung* ball joints (MuJoCo's
        # passive joint stiffness): the same rope as one on cable joints, and exported the same way (_cable).
        self.rope_ball_joints = self._rope_ball_joints()
        # Group bodies into articulations. A lone FREE-jointed body is just a rigid body.
        art_joints: dict[int, list[int]] = {}
        for j in range(n_j):
            if not self._in_world(jworld, j):
                continue
            art_joints.setdefault(int(jart[j]) if jart is not None else -1, []).append(j)
        body_group: dict[int, str] = {}
        art_names = list(getattr(m, "articulation_label", None) or getattr(m, "articulation_key", []) or [])
        self.articulation_roots: list[str] = []
        for a, joints in art_joints.items():
            real = [j for j in joints if int(jt[j]) != _JOINT["FREE"] and j not in self.device_joints]
            # A button's or switch's part on a moving device is a link of the device's articulation in RoboSimStudio;
            # in the stage it is a plain rigid body on _device's maximal joint, so it is no link of the device's.
            bodies = sorted({int(jc[j]) for j in joints if int(jc[j]) >= 0 and j not in self.device_joints})
            # A rope (capsules on cable joints) is not an articulation in PhysX: its first capsule hangs off a
            # free joint outside the group, and an articulation joined to an outside body blows up. Plain rigid
            # bodies with maximal-coordinate joints are the standard PhysX rope.
            if any(int(jt[j]) == _JOINT["CABLE"] or j in self.rope_ball_joints for j in joints):
                real = []
            if a < 0 or not real:
                for b in bodies:
                    body_group[b] = f"{ROOT}/Objects"
                continue
            label = art_names[a] if a < len(art_names) and art_names[a] else self.body_label[bodies[0]] if bodies else f"articulation_{a}"
            path = self.names(f"{ROOT}/Robots", label, f"articulation_{a}")
            xf = UsdGeom.Xform.Define(self.stage, path)
            UsdPhysics.ArticulationRootAPI.Apply(xf.GetPrim())
            xf.GetPrim().AddAppliedSchema("PhysxArticulationAPI")
            from pxr import Sdf

            xf.GetPrim().CreateAttribute("physxArticulation:enabledSelfCollisions", Sdf.ValueTypeNames.Bool).Set(False)
            self.articulation_roots.append(path)
            for b in bodies:
                body_group[b] = path

        # RoboSimStudio's static=True is a body welded to the world (a FIXED joint, parent -1). With nothing
        # hanging off it, it is scenery: exported as a static collider (no RigidBodyAPI), which PhysX holds
        # exactly. As a light rigid body on a world joint it drifted (an 81 g tabletop moved 18 cm in 1.5 s).
        has_children = {int(jp[j]) for j in range(n_j) if int(jp[j]) >= 0}
        # ...nor anything jointed to another body: an anchored cable's end capsule is welded to the world AND hangs
        # off the capsule before it; as scenery its cable joint was dropped and the cable lost that anchor.
        has_children |= {int(jc[j]) for j in range(n_j) if int(jp[j]) >= 0 and int(jt[j]) != _JOINT["FREE"]}
        self.static_bodies: set[int] = set()
        for j in range(n_j):
            b = int(jc[j])
            if (self._in_world(jworld, j) and int(jt[j]) == _JOINT["FIXED"] and int(jp[j]) < 0 and b >= 0
                    and b not in has_children and body_group.get(b, f"{ROOT}/Objects") == f"{ROOT}/Objects"):
                self.static_bodies.add(b)

        mass, inertia, com = self._np("body_mass"), self._np("body_inertia"), self._np("body_com")
        gravcomp = None
        try:
            gravcomp = self.model.mujoco.gravcomp.numpy()
        except Exception:  # noqa: BLE001 - not a MuJoCo-attributed model
            pass
        self.body_poses: dict[str, list[float]] = {}
        for b in range(int(m.body_count)):
            if not self._in_world(self.body_world, b):
                continue
            parent = body_group.get(b, f"{ROOT}/Objects")
            label = self.body_label[b] if b < len(self.body_label) else ""
            path = self.names(parent, label, f"body_{b}")
            xf = UsdGeom.Xform.Define(self.stage, path)
            q = self.body_q[b]
            xf.AddTranslateOp().Set(Gf.Vec3d(*map(float, q[:3])))
            xf.AddOrientOp().Set(_quat_xyzw_to_gf(q[3:7]))
            prim = xf.GetPrim()
            if b in self.static_bodies:
                self.body_path[b] = path
                self.counts["static_bodies"] += 1
                continue
            rb = UsdPhysics.RigidBodyAPI.Apply(prim)
            mb = UsdPhysics.MassAPI.Apply(prim)
            mval = float(mass[b])
            if mval <= 0.0 and parent == f"{ROOT}/Objects":
                # A massless body on its own is one the scene moves by hand.
                rb.CreateKinematicEnabledAttr(True)
                self.counts["kinematic_bodies"] += 1
            elif mval <= 0.0:
                # A massless frame inside an articulation (a mount, an eef
                # site): PhysX links cannot be kinematic and need mass.
                mb.CreateMassAttr(1e-3)
                mb.CreateDiagonalInertiaAttr(Gf.Vec3f(1e-5, 1e-5, 1e-5))
                self.counts["massless_links_given_1g"] += 1
            else:
                mb.CreateMassAttr(mval)
                mb.CreateCenterOfMassAttr(Gf.Vec3f(*map(float, com[b])))
                if mval < 0.02 and parent == f"{ROOT}/Objects":
                    # screws, clips, washers: PhysX tunnels such small light bodies through the table without CCD
                    from pxr import Sdf

                    prim.AddAppliedSchema("PhysxRigidBodyAPI")
                    prim.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(True)
                    self.counts["ccd_small_bodies"] += 1
                I = np.asarray(inertia[b], float).reshape(3, 3)
                I = 0.5 * (I + I.T)
                evals, evecs = np.linalg.eigh(I)
                if np.linalg.det(evecs) < 0:
                    evecs[:, 0] *= -1
                evals = np.maximum(evals, 1e-9)
                mb.CreateDiagonalInertiaAttr(Gf.Vec3f(*map(float, evals)))
                mb.CreatePrincipalAxesAttr(_quat_xyzw_to_gf(_mat_to_quat_xyzw(evecs)))
            if gravcomp is not None and b < len(gravcomp) and float(gravcomp[b]) > 0.0:
                # RoboSimStudio cancels gravity on these links (MuJoCo gravcomp);
                # PhysX's equivalent is to switch gravity off for the body.
                from pxr import Sdf

                prim.AddAppliedSchema("PhysxRigidBodyAPI")
                prim.CreateAttribute("physxRigidBody:disableGravity", Sdf.ValueTypeNames.Bool).Set(True)
                self.counts["gravity_compensated_bodies"] += 1
                if abs(float(gravcomp[b]) - 1.0) > 1e-3:
                    self.notes.append(f"{label!r}: partial gravcomp {float(gravcomp[b]):.2f} exported as full")
            if self.opts.max_depenetration_velocity is not None:
                from pxr import Sdf

                prim.AddAppliedSchema("PhysxRigidBodyAPI")
                prim.CreateAttribute("physxRigidBody:maxDepenetrationVelocity", Sdf.ValueTypeNames.Float).Set(
                    float(self.opts.max_depenetration_velocity))
                self.counts["depenetration_capped_bodies"] += 1
            self.body_path[b] = path
            self.body_poses[path] = [float(v) for v in q[:7]]
            self.counts["bodies"] += 1

        jq = self._joint_q()
        jtarget = self._joint_target()
        q_start, qd_start = self._np("joint_q_start"), self._np("joint_qd_start")
        xp, xc = self._np("joint_X_p"), self._np("joint_X_c")
        axis = self._np("joint_axis")
        lower, upper = self._np("joint_limit_lower"), self._np("joint_limit_upper")
        ke, kd = self._np("joint_target_ke"), self._np("joint_target_kd")
        effort = self._np("joint_effort_limit")
        vlim = self._np("joint_velocity_limit")
        armature, friction = self._np("joint_armature"), self._np("joint_friction")
        damping = self._np("joint_damping")
        if damping is None:
            damping = np.zeros(len(kd) if kd is not None else 0)
        dof_dim = self._np("joint_dof_dim")
        kids: dict[int, list[int]] = {}
        for jj in range(n_j):
            kids.setdefault(int(jp[jj]), []).append(int(jc[jj]))
        mimic = self._np("joint_mimic_joint")
        _mj = getattr(self.model, "mujoco", None)
        passive_k = getattr(_mj, "dof_passive_stiffness", None) if _mj is not None else None
        passive_ref = getattr(_mj, "dof_springref", None) if _mj is not None else None
        passive_k = passive_k.numpy() if passive_k is not None else None
        passive_ref = passive_ref.numpy() if passive_ref is not None else None
        for j in range(n_j):
            if not self._in_world(jworld, j):
                continue
            t = int(jt[j])
            child, parent = int(jc[j]), int(jp[j])
            if t == _JOINT["FREE"] or child not in self.body_path or child in self.static_bodies:
                continue
            if j in self.device_joints:
                continue  # a button's or switch's: _device authors it
            name = jlabel[j] if j < len(jlabel) else f"joint_{j}"
            q0, d0 = int(q_start[j]), int(qd_start[j])
            ndof = int(qd_start[j + 1]) - d0
            ctx = dict(xp=xp[j], xc=xc[j], parent=parent, child=child, name=name)
            if t == _JOINT["FIXED"]:
                self._joint("Fixed", ctx)
            elif t in (_JOINT["REVOLUTE"], _JOINT["PRISMATIC"]):
                kind = "Revolute" if t == _JOINT["REVOLUTE"] else "Prismatic"
                # Passive viscous damping (MuJoCo dof damping) is a zero-stiffness drive's damping in PhysX: it acts
                # on velocity alongside the PD drive's kd. It was dropped before, leaving passive hinges undamped.
                passive = float(damping[d0]) if d0 < len(damping) else 0.0
                if passive > 0:
                    self.counts["joint_passive_damping"] += 1
                ke_j = float(ke[d0])
                target_j = self._start_target(jq[q0], jtarget[q0] if q0 < len(jtarget) else jq[q0], name)
                # Passive spring (MuJoCo dof stiffness about springref: a twin's momentary button membrane, a Robotiq
                # follower's return spring) is a spring drive in PhysX. It was dropped, so a momentary button sagged
                # to "pressed" under gravity (GX011187). With a PD drive on the same dof the two springs are one:
                # ke (q - t) + k (q - r) = (ke + k) (q - (ke t + k r) / (ke + k)), exact.
                k_sp = float(passive_k[d0]) if passive_k is not None and d0 < len(passive_k) else 0.0
                if k_sp > 0.0 and math.isfinite(k_sp):
                    ref = float(passive_ref[d0]) if passive_ref is not None and d0 < len(passive_ref) else 0.0
                    target_j = (ke_j * float(target_j) + k_sp * ref) / (ke_j + k_sp)
                    ke_j += k_sp
                    self.counts["joint_passive_stiffness"] += 1
                path = self._joint(kind, ctx, axis=axis[d0], dof=dict(
                    lower=lower[d0], upper=upper[d0], ke=ke_j, kd=float(kd[d0]) + passive, effort=effort[d0],
                    vel=vlim[d0], armature=armature[d0],
                    friction=self._friction_effort(float(friction[d0]), j, child, xc[j], axis[d0], kids, jp, jc, name), q=jq[q0],
                    target=target_j))
                if mimic is not None and int(mimic[j]) >= 0:
                    self.unsupported["mimic_joint (driven independently, same target)"] += 1
                self.joint_paths[name] = path
                self.joint_index_path[j] = (path, kind)
            elif t == _JOINT["BALL"] and j in self.rope_ball_joints:
                # A MuJoCo-built rod's joint: bend and twist at the ball's passive stiffness, its damping.
                k_ball, kd_ball = self.rope_ball_joints[j]
                self._cable(ctx, bend=(k_ball, kd_ball), twist=(k_ball, kd_ball))
            elif t == _JOINT["BALL"]:
                self._joint("Spherical", ctx)
                self.notes.append(f"ball joint {name!r}: exported unlimited, undriven")
            elif t == _JOINT["D6"]:
                self._d6(ctx, axis[d0:d0 + ndof], lower[d0:d0 + ndof], upper[d0:d0 + ndof], dof_dim[j])
            elif t == _JOINT["CABLE"]:
                # RoboSimStudio's rope/cable: capsules on cable joints, dofs (stretch, shear, bend, twist).
                g = lambda k, arr: float(arr[d0 + k]) if ndof > k and arr is not None else 0.0  # noqa: E731
                self._cable(ctx, bend=(g(2, ke), g(2, kd)), twist=(g(3, ke) or g(2, ke), g(3, kd) or g(2, kd)))
            else:
                self.unsupported[f"joint type {t} ({name})"] += 1
                continue
            self.counts["joints"] += 1

    def _equality_constraints(self) -> None:
        """MuJoCo equality constraints: joint couplings (gripper mimics) and loop closures."""
        from pxr import Gf, Sdf, UsdPhysics

        mj = getattr(self.model, "mujoco", None)
        if mj is None or not hasattr(mj, "equality_constraint_type"):
            return
        types = mj.equality_constraint_type.numpy()
        if not len(types):
            return
        j1s, j2s = mj.equality_constraint_joint1.numpy(), mj.equality_constraint_joint2.numpy()
        b1s, b2s = mj.equality_constraint_body1.numpy(), mj.equality_constraint_body2.numpy()
        poly = mj.equality_constraint_polycoef.numpy()
        anchors = mj.equality_constraint_anchor.numpy()
        enabled = mj.equality_constraint_enabled.numpy()
        eq_world = mj.equality_constraint_world.numpy() if hasattr(mj, "equality_constraint_world") else None
        ke, kd = self._np("joint_target_ke"), self._np("joint_target_kd")
        qd_start = self._np("joint_qd_start")
        mechanism_rows = {r for m in self._mechanism_items() for r in getattr(m, "all_rows", (m.row,))}
        # A MuJoCo-built rod's weld row (label ``rss:rod/...``) beside a fixed joint a scene wrote between the same two
        # bodies holds what that joint holds; the joint is exported already (_bodies_and_joints), so the row is not.
        labels = list(getattr(mj, "equality_constraint_label", None) or [])
        jt_all, jp_all, jc_all = self._np("joint_type"), self._np("joint_parent"), self._np("joint_child")
        fixed_pairs = {tuple(sorted((int(p), int(c)))) for t_, p, c in zip(jt_all, jp_all, jc_all) if int(t_) == _JOINT["FIXED"]}
        for e, t in enumerate(types):
            if e in mechanism_rows:
                continue  # a mechanism's weld: exported by _mechanisms, with its states and break values
            if (e < len(labels) and str(labels[e]).startswith("rss:rod/")
                    and tuple(sorted((int(b1s[e]), int(b2s[e])))) in fixed_pairs):
                self.counts["rod_weld_rows_beside_fixed_joint"] += 1
                continue
            if not enabled[e] or (eq_world is not None and int(eq_world[e]) not in (-1, self.opts.world)):
                continue
            t = int(t)
            if t == 2:  # JOINT: q1 = c0 + c1 * q2 (+ higher terms)
                j1, j2 = int(j1s[e]), int(j2s[e])
                if j1 not in self.joint_index_path or j2 not in self.joint_index_path:
                    self.unsupported["joint equality on a non-revolute/prismatic joint"] += 1
                    continue
                c = [float(v) for v in poly[e]]
                if any(abs(v) > 1e-9 for v in c[2:]):
                    self.notes.append(f"joint equality {e}: polynomial terms beyond linear dropped")
                c0, c1 = c[0], c[1]
                # The follower is the undriven side; MuJoCo's own reading makes joint1 the constrained one.
                d1, d2 = int(qd_start[j1]), int(qd_start[j2])
                if float(ke[d2]) == 0.0 and float(ke[d1]) != 0.0:
                    # joint2 is the undriven one: invert q1 = c0 + c1 q2.
                    if abs(c1) < 1e-9:
                        self.unsupported["degenerate joint equality"] += 1
                        continue
                    follower, leader, gear, off = j2, j1, 1.0 / c1, -c0 / c1
                else:
                    follower, leader, gear, off = j1, j2, c1, c0
                f_path, f_kind = self.joint_index_path[follower]
                l_path, l_kind = self.joint_index_path[leader]
                fprim, lprim = self.stage.GetPrimAtPath(f_path), self.stage.GetPrimAtPath(l_path)
                ang = f_kind == "Revolute"
                ftok, ltok = ("angular" if ang else "linear"), ("angular" if l_kind == "Revolute" else "linear")
                to_usd = math.degrees if ang else (lambda v: v)
                # 1) A drive that mirrors the leader: works in every PhysX.
                ldrive = UsdPhysics.DriveAPI(lprim, ltok)
                fdrive = UsdPhysics.DriveAPI.Apply(fprim, ftok)
                fdrive.CreateStiffnessAttr(float(ldrive.GetStiffnessAttr().Get() or 0.0))
                fdrive.CreateDampingAttr(float(ldrive.GetDampingAttr().Get() or 0.0))
                lt = float(ldrive.GetTargetPositionAttr().Get() or 0.0)
                lt_si = math.radians(lt) if ltok == "angular" else lt
                fdrive.CreateTargetPositionAttr(float(to_usd(off + gear * lt_si)))
                mf = ldrive.GetMaxForceAttr().Get() if ldrive.GetMaxForceAttr() else None
                if mf:
                    fdrive.CreateMaxForceAttr(float(mf))
                # 2) The native coupling, where PhysX's mimic API takes this DOF.
                if ang and l_kind == "Revolute":
                    # PhysX: q_f + gearing * q_ref + offset = 0 (radians).
                    fprim.AddAppliedSchema("PhysxMimicJointAPI:rotX")
                    fprim.CreateRelationship("physxMimicJoint:rotX:referenceJoint").SetTargets([Sdf.Path(l_path)])
                    fprim.CreateAttribute("physxMimicJoint:rotX:referenceJointAxis", Sdf.ValueTypeNames.Token).Set("rotX")
                    fprim.CreateAttribute("physxMimicJoint:rotX:gearing", Sdf.ValueTypeNames.Float).Set(float(-gear))
                    fprim.CreateAttribute("physxMimicJoint:rotX:offset", Sdf.ValueTypeNames.Float).Set(float(-off))
                    self.counts["mimic_joints_native"] += 1
                else:
                    self.counts["mimic_joints_as_mirrored_drive"] += 1
                fprim.SetCustomDataByKey("rss:mimic", {"leader": l_path, "gear": gear, "offset": off})
            elif t in (0, 1):  # CONNECT (ball at anchor) / WELD: loop closures outside the tree
                b1, b2 = int(b1s[e]), int(b2s[e])
                if b1 not in self.body_path:
                    self.unsupported[f"equality {t} on unknown body"] += 1
                    continue
                kind = "Spherical" if t == 0 else "Fixed"
                path = self.names(self.body_path[b1].rsplit("/", 1)[0], f"loop_{e}", "loop")
                joint = getattr(UsdPhysics, f"{kind}Joint").Define(self.stage, path)
                joint.CreateExcludeFromArticulationAttr(True)
                a = np.asarray(anchors[e], float)
                # The anchor expressed in body2's frame, from the current poses.
                p1, q1 = self.body_q[b1][:3], self.body_q[b1][3:7]
                world = p1 + _quat_rotate(q1, a)
                if not (b2 >= 0 and b2 in self.body_path):
                    # Welded to the world (a rod's anchor row): the body in slot 1 and the world frame in slot 0, as
                    # a fixed joint with parent -1 is written; a joint with an empty body1 fails validation.
                    joint.CreateBody1Rel().SetTargets([Sdf.Path(self.body_path[b1])])
                    joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, a)))
                    joint.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
                    joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, world)))
                    joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(q1))
                    self.counts["loop_closures"] += 1
                    continue
                joint.CreateBody0Rel().SetTargets([Sdf.Path(self.body_path[b1])])
                joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, a)))
                if b2 >= 0 and b2 in self.body_path:
                    p2, q2 = self.body_q[b2][:3], self.body_q[b2][3:7]
                    inv = np.array([-q2[0], -q2[1], -q2[2], q2[3]])
                    local2 = _quat_rotate(inv, world - p2)
                    rel = _quat_mul(inv, q1)
                    joint.CreateBody1Rel().SetTargets([Sdf.Path(self.body_path[b2])])
                else:
                    local2, rel = world, q1
                joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, local2)))
                joint.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
                joint.CreateLocalRot1Attr(_quat_xyzw_to_gf(rel))
                self.counts["loop_closures"] += 1
            else:
                self.unsupported[f"MuJoCo equality type {t}"] += 1

    def _mechanism_items(self) -> list:
        """The scene's mechanisms (``rss.join`` / ``rss.snap``) as RoboSimStudio built and stepped them."""
        mechanisms = getattr(getattr(self.sim, "scene", None), "mechanisms", None)
        return list(mechanisms) if mechanisms is not None else []

    def _is_link(self, a: int) -> bool:
        """The body is a link of an exported articulation."""
        pa = self.body_path.get(a)
        return bool(pa) and any(pa.startswith(r + "/") for r in (getattr(self, "articulation_roots", None) or []))

    def _same_articulation(self, a: int, b: int) -> bool:
        """Both bodies are links of the same exported articulation (2026-11-13: a snap between them is a catch)."""
        pa, pb = self.body_path.get(a), self.body_path.get(b)
        for r in getattr(self, "articulation_roots", None) or []:
            if pa and pb and pa.startswith(r + "/") and pb.startswith(r + "/"):
                return True
        return False

    def _mechanisms(self) -> None:
        """Each mechanism as rss-mechanism/1: a Scope with the descriptor, one FixedJoint per joined state.

        ``/root/Mechanisms/<name>`` carries customData ``rss:mechanism`` (the descriptor, a JSON string); its
        joined state's weld is ``/root/Mechanisms/<name>/<state>_0``, a ``UsdPhysics.FixedJoint`` between the two
        bodies, ``physics:jointEnabled`` only when that state is the initial one, ``physics:breakForce`` /
        ``breakTorque`` where the mechanism breaks. The free state has no joints. Frames: an enabled joint's from
        the two bodies' exported start poses, so nothing jumps; a disabled one's from the mated pose
        (``params.rel_pose``), so enabling it pulls the parts home. A static side (a slab, a static body: no
        RigidBodyAPI) is the world.
        """
        from pxr import Gf, Sdf, UsdGeom, UsdPhysics

        items = self._mechanism_items()
        self.mechanism_descriptors: list[dict] = []
        if not items:
            return
        UsdGeom.Scope.Define(self.stage, f"{ROOT}/Mechanisms")
        self.mechanism_scopes: dict[str, str] = {}
        ident = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])

        def pose(b: int) -> np.ndarray:
            return np.asarray(self.body_q[b], float) if b >= 0 else ident

        def compose(a: np.ndarray, b: np.ndarray) -> np.ndarray:
            return np.concatenate([a[:3] + _quat_rotate(a[3:7], b[:3]), _quat_mul(a[3:7], b[3:7])])

        def inverse(a: np.ndarray) -> np.ndarray:
            qi = _quat_conj(a[3:7])
            return np.concatenate([-_quat_rotate(qi, a[:3]), qi])

        for m in items:
            spec = m.spec
            scope = self.names(f"{ROOT}/Mechanisms", spec.name, "mechanism")
            UsdGeom.Scope.Define(self.stage, scope)
            self.mechanism_scopes[spec.name] = scope
            if getattr(spec, "type", "") in ("seal", "stick") or getattr(m, "soft_side", ""):
                continue  # they hold a deformable: exported once the deformables are (_held_mechanisms)
            if getattr(spec, "type", "") == "latch":
                continue  # it reads a key and colours a screen: exported once the shapes are (_latches)
            a, b = int(m.body_a), int(m.body_b)
            rigid = {x: (x >= 0 and x in self.body_path and x not in self.static_bodies) for x in (a, b)}
            if getattr(spec, "type", "") == "screw":
                self._screw(m, scope, a, b, rigid, pose, compose, inverse)
                continue
            if getattr(spec, "type", "") in ("button", "switch"):
                self._device(m, scope, a, b, rigid, pose, compose, inverse)
                continue
            joined, free = spec.states[0], spec.states[-1]
            enabled = spec.initial_state == joined
            # b in a's frame: as exported when the joint starts on (nothing jumps), else the mated pose
            rel = compose(inverse(pose(a)), pose(b)) if enabled else np.asarray(m.rel_pose, float)
            path = f"{scope}/{joined}_0"
            catch = rigid[a] and rigid[b] and self._same_articulation(a, b)
            if not catch and getattr(spec, "type", "") == "snap" and rigid[a] and rigid[b]:
                carriers = {int(x.body_b) for x in items if getattr(x.spec, "type", "") == "stick"
                            and not getattr(x, "soft_side", "")}
                link = {x: self._is_link(x) for x in (a, b)}
                for c, l in ((b, a), (a, b)):
                    if c in carriers and link[l] and not link[c]:
                        self.__dict__.setdefault("tape_snap_candidates", []).append(
                            {"name": spec.name, "path": path, "carrier": c, "link": l, "scope": scope})
                        break
            if catch:
                # A CATCH (2026-11-13, user-approved): a snap between two links of ONE articulation (a printer's cover
                # on its chassis) as a FixedJoint closes a loop with the cover's own hinge, and PhysX's loop-closure
                # fight breaks it in the first steps with nothing touching (9b0e9e45, a0b9, 59e417b6's door). Here it
                # is a D6 joint with every axis FREE and a drive on each pulling b to its mated place, capped at the
                # snap's break force (linear) / break torque (angular): it holds the cover closed against loads under
                # the cap, gives way past it, and a mechanism runtime disables it once the parts are apart (and
                # enables it again when they are pressed home). No hard constraint, so no loop is closed.
                joint = UsdPhysics.Joint.Define(self.stage, path)
            else:
                joint = UsdPhysics.FixedJoint.Define(self.stage, path)
            joint.CreateExcludeFromArticulationAttr(True)
            joint.CreateJointEnabledAttr(bool(enabled))
            if rigid[a] and rigid[b]:
                # joint frame at b's origin: rel in a, identity in b
                b0, f0, b1, f1 = a, rel, b, ident
            elif rigid[b]:
                # a is the world: the frame is b's origin in world (a's static pose composed with rel)
                b0, f0, b1, f1 = None, compose(pose(a), rel), b, ident
            elif rigid[a]:
                # b is the world: the frame at a's origin, b's static pose composed with rel^-1
                b0, f0, b1, f1 = None, compose(pose(b), inverse(rel)), a, ident
            else:
                self.unsupported[f"mechanism {spec.name!r}: neither part is a rigid body in the stage"] += 1
                continue
            if b0 is not None:
                joint.CreateBody0Rel().SetTargets([Sdf.Path(self.body_path[b0])])
            joint.CreateBody1Rel().SetTargets([Sdf.Path(self.body_path[b1])])
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, f0[:3])))
            joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(f0[3:7]))
            joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, f1[:3])))
            joint.CreateLocalRot1Attr(_quat_xyzw_to_gf(f1[3:7]))
            # Read by MuJoCo-side importers (Newton's add_usd) as the weld equality RoboSimStudio built, rather than
            # as a tree joint outside every articulation (which Newton refuses); PhysX ignores the schema name.
            if catch:
                f_cap = float(spec.break_force) if spec.break_force is not None else 1e6
                t_cap = float(spec.break_torque) if spec.break_torque is not None else 1e6
                for axis, cap, kind in (("transX", f_cap, "lin"), ("transY", f_cap, "lin"), ("transZ", f_cap, "lin"),
                                        ("rotX", t_cap, "ang"), ("rotY", t_cap, "ang"), ("rotZ", t_cap, "ang")):
                    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), axis)
                    # saturates at the cap within 1 mm / 0.5 deg of the mated place (angular stiffness is per degree)
                    k = cap / 0.001 if kind == "lin" else cap / 0.5
                    drive.CreateTypeAttr("force")
                    drive.CreateStiffnessAttr(float(k))
                    drive.CreateDampingAttr(float(0.05 * k))
                    drive.CreateMaxForceAttr(float(cap))
                    drive.CreateTargetPositionAttr(0.0)
                joint.GetPrim().SetCustomDataByKey("rss:catch", True)
                self.counts["mechanism_catches"] += 1
            else:
                joint.GetPrim().AddAppliedSchema("MjcEqualityWeldAPI")
                if spec.break_force is not None:
                    joint.CreateBreakForceAttr(float(spec.break_force))
                if spec.break_torque is not None:
                    joint.CreateBreakTorqueAttr(float(spec.break_torque))
            # A part with no body of its own (a slab: shapes on the world) is named by the stage root, which is no
            # rigid body: the world. A static body exported as a collider keeps its own prim path.
            bodies = tuple(self.body_path.get(x, ROOT) if x >= 0 else ROOT for x in (a, b))
            descriptor = spec.descriptor(bodies=bodies, joints={joined: [path], free: []}, rel_pose=m.rel_pose)
            if catch:
                # the runtime's cue: a catch gives way by drifting, not by a PhysX break, so it is released on
                # ROTATION too (rot_release_rad) as well as on position
                rt = float((spec.rot_tol if getattr(spec, "rot_tol", None) else 0.05))
                descriptor.setdefault("params", {})["catch"] = {"kind": "d6_drive", "joint": path,
                    "break_force_n": spec.break_force, "break_torque_nm": spec.break_torque,
                    "rot_release_rad": max(0.05, 2 * rt), "note": "articulation-internal snap exported as a capped drive"}
            self.__dict__.setdefault("mechanism_states_at_export", {})[spec.name] = m.state
            if m.state != spec.initial_state:
                self.notes.append(f"mechanism {spec.name!r} was {m.state!r} at export; exported in its initial "
                                  f"state {spec.initial_state!r}")
            prim = self.stage.GetPrimAtPath(scope)
            prim.SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
            self.mechanism_descriptors.append(descriptor)
            self.counts["mechanisms"] += 1
            self.counts["mechanism_joints"] += 1

    def _screw(self, m, scope: str, a: int, b: int, rigid: dict, pose, compose, inverse) -> None:
        """A screw (rss-mechanism/1 ``type: screw``): its seated weld, and its threaded joints on a carrier body.

        * ``seated_0`` + ``seated_1``: the weld, split so that it cracks on the AXIAL torque only, as in
          RoboSimStudio (PhysX's ``breakTorque`` limits a joint's whole torque, bending included): ``seated_0`` a
          ``RevoluteJoint`` hole -> screw about the axis (position and bending; ``breakForce`` = the pull that rips
          it out, if any), ``seated_1`` a D6 ``Joint`` locking only the twist about the axis, ``breakTorque`` = the
          crack torque.
        * ``carrier``: a small rigid body on the hole's axis (the screw's mass, no collider, no gravity).
          ``threaded_slide`` is a ``PrismaticJoint`` hole -> carrier along the axis, always enabled (not part of
          any state: it keeps the carrier on the axis; the controller re-anchors it where the carrier is when
          the screw engages, ``params.carrier``).
        * ``threaded_turn``: a ``RevoluteJoint`` carrier -> screw about the axis, with an angular damping drive
          (the thread friction, and what keeps PhysX's gear from creeping: undamped, a geared screw at rest
          winds itself out under gravity). The damping is 0 while the joint is disabled -- PhysX keeps a
          disabled joint that has a drive acting -- and its value is in customData ``rss:drive_damping``.
        * ``threaded_gear``: a ``PhysxPhysicsRackAndPinionJoint`` (hinge = turn, prismatic = slide) with
          ``ratio`` = -360 / pitch [deg/m]: a right-handed thread, a turn about the axis (out of the hole)
          moves the screw out by ``pitch``. Measured in Isaac Sim 6.2: 1.98 mm a turn for a 2 mm pitch.
        * the screw body's ``physxRigidBody:maxAngularVelocity`` is raised: PhysX integrates an external
          torque into the body's angular velocity and clamps that (100 rad/s by default) before the joints are
          solved, so on a light screw the seated joint never sees more than ``I * 100 / dt`` (0.013 N m on a
          20 g bolt) and no crack torque above that ever breaks it. Raised, a 0.05 N m breakTorque held at
          0.045 N m and broke at 0.055 N m.

        The threaded state's joints are the turn and the gear; enabled only when the screw starts threaded.
        """
        from pxr import Gf, Sdf, UsdGeom, UsdPhysics

        spec = m.spec
        if not rigid[b]:
            self.unsupported[f"screw {spec.name!r}: the screw is not a rigid body in the stage"] += 1
            return
        ident = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
        wa = pose(a)  # the world (identity) when the hole is the world
        wb = pose(b)
        seat = np.asarray(m.rel_pose, float)
        axis = np.asarray(m.axis, float)
        rel_now = compose(inverse(wa), wb)
        travel = float(np.dot(rel_now[:3] - seat[:3], axis))
        if spec.initial_state != "threaded":
            # the carrier and the slide's frame at the SEAT (travel 0) unless the screw starts threaded: PhysX's
            # rack-and-pinion holds the turn angle and the slide position in an absolute ratio, so a slide frame at the
            # projection of a loose screw's start pose (019fe5ee screw_2: 0.143 m off the seat) winds a screw put in
            # its hole out along the thread (53 mm in the goal's 2 s), 2026-11-13
            travel = 0.0
        q_axis = _quat_from_two([1.0, 0.0, 0.0], axis)  # joint X axis -> the screw axis, in a's frame
        axis_frame = np.concatenate([seat[:3] + travel * axis, q_axis])  # on the axis, at the screw now
        initial = spec.initial_state
        body_a_path = self.body_path[a] if rigid[a] else None
        mass_b = float(self._np("body_mass")[b])
        inertia_b = np.asarray(self._np("body_inertia")[b], float).reshape(3, 3)
        i_axis = float(np.asarray(m.axis_b) @ inertia_b @ np.asarray(m.axis_b))

        # what the crack torque adds to the screw's spin in one step, 20 times over, and at least 1e6 deg/s
        dt = 1.0 / float(self.physics_hz or 500)
        spin = 20.0 * float(spec.crack_torque or 0.0) * dt / max(i_axis, 1e-12)
        bprim = self.stage.GetPrimAtPath(self.body_path[b])
        bprim.AddAppliedSchema("PhysxRigidBodyAPI")
        bprim.CreateAttribute("physxRigidBody:maxAngularVelocity", Sdf.ValueTypeNames.Float).Set(
            float(max(1.0e6, math.degrees(spin))))
        # no contacts between the screw and its host (as in RoboSimStudio): seated, its shank lies in the host's bore,
        # which a box or hull collider does not have (screw-host filtering, 2026-11-06)
        host = self.body_path.get(a) if rigid[a] else None
        if host is None:
            ent = str(spec.a).partition("/")[0]
            cand = [pr.GetPath() for pr in self.stage.Traverse() if pr.GetName() == ent]
            host = cand[0] if cand else None
        if host is not None:
            UsdPhysics.FilteredPairsAPI.Apply(bprim).CreateFilteredPairsRel().AddTarget(Sdf.Path(str(host)))
            self.counts["screw_host_filtered"] += 1

        def frame0(local_in_a: np.ndarray) -> np.ndarray:
            # a joint frame given in a's frame, as body0's frame (a static a is the world)
            return local_in_a if rigid[a] else compose(wa, local_in_a)

        def joint_common(joint, body0, f0, body1, f1, enabled: bool) -> None:
            joint.CreateExcludeFromArticulationAttr(True)
            joint.CreateJointEnabledAttr(bool(enabled))
            if body0 is not None:
                joint.CreateBody0Rel().SetTargets([Sdf.Path(body0)])
            joint.CreateBody1Rel().SetTargets([Sdf.Path(body1)])
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, f0[:3])))
            joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(f0[3:7]))
            joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, f1[:3])))
            joint.CreateLocalRot1Attr(_quat_xyzw_to_gf(f1[3:7]))

        # seated: the weld, frames from the exported poses when it starts on (nothing jumps), else the seat. Split in
        # two so PhysX cracks it on the AXIAL torque only (RoboSimStudio: crack_torque is the loosening torque about
        # the axis; PhysX's breakTorque limits the joint's whole torque, bending included -- ba0295fc0962's seated
        # M-screws, crack 0.35 N m, broke under the frame's 1.5-5 N m bending at rest, 2026-11-13):
        #   seated_0  RevoluteJoint about the axis: holds position and bending; breakForce = the pull (if any)
        #   seated_1  D6 joint locking only the twist about the axis: breakTorque = the crack torque
        # Both frames have X along the axis (frame 1: axis_b in the screw's frame), so they coincide when seated.
        seated_on = initial == "seated"
        rel = rel_now if seated_on else seat
        q_twist = _quat_from_two([1.0, 0.0, 0.0], np.asarray(m.axis_b, float))  # joint X -> the axis, in b's frame
        f0 = frame0(rel)
        f0 = np.concatenate([f0[:3], _quat_mul(f0[3:7], q_twist)])
        f1 = np.concatenate([ident[:3], q_twist])
        seated = UsdPhysics.RevoluteJoint.Define(self.stage, f"{scope}/seated_0")
        seated.CreateAxisAttr("X")
        joint_common(seated, body_a_path, f0, self.body_path[b], f1, seated_on)
        if spec.break_force is not None:
            seated.CreateBreakForceAttr(float(spec.break_force))
        twist = UsdPhysics.Joint.Define(self.stage, f"{scope}/seated_1")
        joint_common(twist, body_a_path, f0, self.body_path[b], f1, seated_on)
        lock = UsdPhysics.LimitAPI.Apply(twist.GetPrim(), "rotX")
        lock.CreateLowAttr(1.0)   # low > high: the DOF is locked; the others are free
        lock.CreateHighAttr(-1.0)
        if spec.crack_torque is not None:
            twist.CreateBreakTorqueAttr(float(spec.crack_torque))
        twist.GetPrim().SetCustomDataByKey("rss:screw_twist_lock", True)

        # the carrier: on the axis where the screw is, oriented with the joints' X along the axis
        carrier_path = f"{scope}/carrier"
        carrier_w = compose(wa, axis_frame)
        cx = UsdGeom.Xform.Define(self.stage, carrier_path)
        cx.AddTranslateOp().Set(Gf.Vec3d(*map(float, carrier_w[:3])))
        cx.AddOrientOp().Set(_quat_xyzw_to_gf(carrier_w[3:7]))
        cprim = cx.GetPrim()
        UsdPhysics.RigidBodyAPI.Apply(cprim)
        cm = UsdPhysics.MassAPI.Apply(cprim)
        cm.CreateMassAttr(max(mass_b, 1e-3))
        light = i_axis < SCREW_LIGHT_INERTIA
        c_inertia = max(i_axis, 1e-9, SCREW_CARRIER_MIN_INERTIA if light else 0.0)
        cm.CreateDiagonalInertiaAttr(Gf.Vec3f(*([c_inertia] * 3)))
        cprim.AddAppliedSchema("PhysxRigidBodyAPI")
        cprim.CreateAttribute("physxRigidBody:disableGravity", Sdf.ValueTypeNames.Bool).Set(True)
        if light:
            # a gram-scale screw: a stiffer threaded chain (SCREW_LIGHT_INERTIA); seated_0's break limits, if its
            # hole is an articulation link, are scaled by this count too (_articulation_break_limits)
            for prim in (bprim, cprim):
                prim.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(
                    SCREW_LIGHT_ITERATIONS)
            self.counts["screws_light_stiffened"] += 1
        UsdGeom.Imageable(cprim).CreateVisibilityAttr("invisible")

        # the slide: hole -> carrier, along the axis; always on
        slide = UsdPhysics.PrismaticJoint.Define(self.stage, f"{scope}/threaded_slide")
        slide.CreateAxisAttr("X")
        joint_common(slide, body_a_path, frame0(axis_frame), carrier_path, ident, True)
        # the turn: carrier -> screw about the axis; frame1 is the carrier's frame in the screw's
        threaded_on = initial == "threaded"
        # while the thread is off nothing drives the carrier (no gravity, no collider): a velocity hold on the slide
        # keeps it where it is (74b66f021ad0's carriers drifted 4-86 mm along their axes, 2026-11-14). Off while
        # threaded (the gear drives it; it would add to the thread's friction); the runtime switches it with the
        # thread (customData rss:slide_hold_damping). Time constant SCREW_SLIDE_HOLD_S.
        hold_c = max(mass_b, 1e-3) / SCREW_SLIDE_HOLD_S
        sdrv = UsdPhysics.DriveAPI.Apply(slide.GetPrim(), "linear")
        sdrv.CreateTypeAttr("force")
        sdrv.CreateStiffnessAttr(0.0)
        sdrv.CreateTargetVelocityAttr(0.0)
        sdrv.CreateDampingAttr(0.0 if threaded_on else float(hold_c))
        slide.GetPrim().SetCustomDataByKey("rss:slide_hold_damping", float(hold_c))
        turn = UsdPhysics.RevoluteJoint.Define(self.stage, f"{scope}/threaded_turn")
        turn.CreateAxisAttr("X")
        # frame 1 (the carrier's frame in the screw's): from the exported poses when the screw starts threaded (nothing
        # jumps); else the screw ON ITS AXIS -- the carrier's frame is then (0, seat_q^-1 q_axis) in the screw's at any
        # travel. Taken from a loose screw's start pose it carries that pose's offset from the axis, and the goal or
        # the runtime enabling the thread on the axis tears the turn against the slide (019fe5ee screw_2: 8.3 cm
        # off, its carrier flew 434 m, 2026-11-13).
        f1_turn = (compose(inverse(wb), carrier_w) if threaded_on
                   else compose(inverse(seat), np.concatenate([seat[:3], q_axis])))
        joint_common(turn, carrier_path, ident, self.body_path[b], f1_turn, threaded_on)
        if spec.break_force is not None:
            turn.CreateBreakForceAttr(float(spec.break_force))
        # thread friction as a viscous drive: the Coulomb torque at 1 rev/s, with a floor (stability)
        damping_rad = max(float(spec.thread_friction or 0.0) / (2.0 * math.pi), SCREW_MIN_DAMPING)
        damping_deg = damping_rad * math.pi / 180.0
        drive = UsdPhysics.DriveAPI.Apply(turn.GetPrim(), "angular")
        drive.CreateTypeAttr("force")
        drive.CreateStiffnessAttr(0.0)
        drive.CreateTargetVelocityAttr(0.0)
        drive.CreateDampingAttr(damping_deg if threaded_on else 0.0)
        turn.GetPrim().SetCustomDataByKey("rss:drive_damping", float(damping_deg))
        # the gear: a turn of the screw about the axis moves the carrier (and the screw) pitch along it
        # authored by type name: the exporter runs on usd-core, which has no PhysxSchema (Isaac's does)
        gear = self.stage.DefinePrim(f"{scope}/threaded_gear", "PhysxPhysicsRackAndPinionJoint")
        gear.CreateAttribute("physics:excludeFromArticulation", Sdf.ValueTypeNames.Bool, custom=False).Set(True)
        gear.CreateAttribute("physics:jointEnabled", Sdf.ValueTypeNames.Bool, custom=False).Set(bool(threaded_on))
        gear.CreateRelationship("physics:body0", custom=False).SetTargets([Sdf.Path(self.body_path[b])])
        gear.CreateRelationship("physics:body1", custom=False).SetTargets([Sdf.Path(carrier_path)])
        gear.CreateRelationship("physics:hinge", custom=False).SetTargets([turn.GetPath()])
        gear.CreateRelationship("physics:prismatic", custom=False).SetTargets([slide.GetPath()])
        ratio = -360.0 / float(spec.pitch)
        gear.CreateAttribute("physics:ratio", Sdf.ValueTypeNames.Float, custom=False).Set(float(ratio))

        # a clamping screw (rss.screw clamps=): per clamped part a D6 from the hole's part, at the part's hole on the axis,
        # X along the axis in both frames: translations and tilt locked, the turn about the axis a velocity-0 drive capped
        # at clamp_torque (Coulomb friction), on with the seated weld. Frames from the part's clamped pose
        # (spec.clamp_mated, else as built), coinciding at ANY turn about the axis (rotX is the free coordinate), so
        # enabling it on a part standing at its hole yanks nothing.
        clamp_paths = []
        for k, c in enumerate(tuple(getattr(m, "clamp_bodies", ()) or ())):
            if c < 0 or c not in self.body_path or c in self.static_bodies:
                self.unsupported[f"screw {spec.name!r}: clamped part {c} is not a rigid body in the stage"] += 1
                continue
            mated_c = np.asarray(m.clamp_mated[k], float)
            foot = np.asarray(m.clamp_foot[k], float)
            anchor_c = np.asarray(m.clamp_anchor[k], float)
            f0c = frame0(np.concatenate([foot, q_axis]))
            f1c = np.concatenate([anchor_c, _quat_mul(_quat_conj(mated_c[3:7]), q_axis)])
            cj = UsdPhysics.Joint.Define(self.stage, f"{scope}/clamp_{k}")
            joint_common(cj, body_a_path, f0c, self.body_path[c], f1c, seated_on)
            # no contacts between the clamped part and the hole's part while the clamp holds (an ENABLED joint's
            # collisionEnabled false filters the pair; a disabled one does not -- Isaac 6.2 rig jcol.py): the clamp is
            # the model of their pressed faces, and a contact fighting a locked D6 at the few-mm overlap of an approximate
            # stack threw 8e0ce819's frames 0.9 m. Loose or threaded, they collide again.
            cj.CreateCollisionEnabledAttr(False)
            for dof in ("transX", "transY", "transZ", "rotY", "rotZ"):
                lim = UsdPhysics.LimitAPI.Apply(cj.GetPrim(), dof)
                lim.CreateLowAttr(1.0)   # low > high: locked
                lim.CreateHighAttr(-1.0)
            t_clamp = float(spec.clamp_torque)
            cd = UsdPhysics.DriveAPI.Apply(cj.GetPrim(), "rotX")
            cd.CreateTypeAttr("force")
            cd.CreateStiffnessAttr(0.0)
            cd.CreateTargetVelocityAttr(0.0)
            cd.CreateDampingAttr(float(t_clamp / SCREW_CLAMP_SLIP_DEG_S))  # per degree
            cd.CreateMaxForceAttr(t_clamp)
            cj.GetPrim().SetCustomDataByKey("rss:screw_clamp", True)
            cj.GetPrim().SetCustomDataByKey("rss:clamp_torque_nm", t_clamp)
            clamp_paths.append(str(cj.GetPath()))
            self.counts["screw_clamp_joints"] += 1
            # the bolt passes through the clamped part's bore and its head bears on it, as on its host: no contacts
            # between the screw and the clamped part (the screw-host filtering, 2026-11-06; the clamp carries the head's load)
            UsdPhysics.FilteredPairsAPI.Apply(bprim).CreateFilteredPairsRel().AddTarget(Sdf.Path(self.body_path[c]))
            self.counts["screw_clamp_filtered"] += 1

        bodies = tuple(self.body_path.get(x, ROOT) if x >= 0 else ROOT for x in (a, b))
        joints = {
            "seated": [str(seated.GetPath()), str(twist.GetPath()), *clamp_paths],
            "threaded": [str(turn.GetPath()), str(gear.GetPath())],
            "loose": [],
        }
        extra = {
            "carrier": {"body": carrier_path, "joints": [str(slide.GetPath())]},
            "isaac": {"gear_ratio_deg_per_m": ratio, "turn_damping_nm_s_per_deg": damping_deg},
        }
        if clamp_paths:  # only a clamping screw's descriptor has these
            extra["clamp_joints"] = clamp_paths
            extra["clamp_bodies"] = [self.body_path[c] for c in m.clamp_bodies if c in self.body_path]
            extra["isaac"]["clamp_slip_deg_s"] = SCREW_CLAMP_SLIP_DEG_S
        descriptor = spec.descriptor(bodies=bodies, joints=joints, rel_pose=seat, axis=axis, extra_params=extra)
        self.__dict__.setdefault("mechanism_states_at_export", {})[spec.name] = m.state
        if m.state != spec.initial_state:
            self.notes.append(f"mechanism {spec.name!r} was {m.state!r} at export; exported in its initial "
                              f"state {spec.initial_state!r}")
        self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.mechanism_descriptors.append(descriptor)
        self.counts["mechanisms"] += 1
        self.counts["mechanism_joints"] += 5
        self.counts["mechanism_carriers"] += 1

    # .................................................. buttons and switches
    SWITCH_PRELOAD = 0.25
    """A switch's drive in PhysX aims this fraction of its throw past the stop it is at, so it holds there."""

    def _device(self, m, scope: str, a: int, b: int, rigid: dict, pose, compose, inverse) -> None:
        """A button or a switch (rss-mechanism/1 ``type: button | switch``): its part on a maximal joint.

        * ``joint``: a ``PrismaticJoint`` (a button, X along its push, 0 at rest, limits 0..travel) or a
          ``RevoluteJoint`` (a switch, X along its hinge through the pivot, 0 as built, limits at its stops in
          degrees) from the device (a static device is the world: frame 0 in world; a moving one -- a free body or
          an articulation's link -- is body0, frame 0 in its frame) to the part, excluded from
          articulations, always enabled, frames at the part's rest pose, ``state:<linear|angular>:physics:position``
          the coordinate it had at export.
        * the spring, as the joint's drive: a button's linear drive is RoboSimStudio's passive spring (its
          stiffness, its rest ``-trigger``: it holds the cap out with half its press force), critically damped on
          the cap's mass. PhysX has no negative stiffness, so a switch's over-centre spring is an angular drive
          the controller retargets: ``target_on_rad`` (``SWITCH_PRELOAD`` of the throw past the on stop) while on,
          ``target_off_rad`` while off, stiff enough (``flip / (0.75 throw + hysteresis)``) that it takes
          ``flip_torque`` to push it from its stop to where the controller flips its target (the centre, plus a
          tenth of the throw), and it snaps through.
        * ``physics:filteredPairs`` on the part: no contacts with its device (it travels into its housing); a
          switch's lever gets ``physxRigidBody:maxAngularVelocity`` raised (PhysX's clamp ate the twist on it).
        """
        from pxr import Gf, Sdf, UsdPhysics

        spec = m.spec
        if not rigid[b]:
            self.unsupported[f"{spec.type} {spec.name!r}: its part is not a rigid body in the stage"] += 1
            return
        rest = np.asarray(m.rel_pose, float)
        rest_w = compose(pose(a), rest)  # the part at rest (q = 0), in the world
        axis_b = np.asarray(spec.axis, float)
        align = _quat_from_two([1.0, 0.0, 0.0], axis_b)  # joint X -> the axis, in the part's frame
        pivot = np.zeros(3) if spec.type == "button" else np.asarray(spec.pivot, float)
        f1 = np.concatenate([pivot, align])
        # A moving device (a free body, an articulation's link) is the joint's body0, its frame the part's rest
        # pose in the device's frame; a static one is the world, the frame in world.
        f0 = compose(rest, f1) if rigid[a] else compose(rest_w, f1)
        button = spec.type == "button"
        kind = "Prismatic" if button else "Revolute"
        path = f"{scope}/joint"
        joint = getattr(UsdPhysics, f"{kind}Joint").Define(self.stage, path)
        joint.CreateAxisAttr("X")
        joint.CreateExcludeFromArticulationAttr(True)
        joint.CreateJointEnabledAttr(True)
        if rigid[a]:
            joint.CreateBody0Rel().SetTargets([Sdf.Path(self.body_path[a])])
        joint.CreateBody1Rel().SetTargets([Sdf.Path(self.body_path[b])])
        joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, f0[:3])))
        joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(f0[3:7]))
        joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, f1[:3])))
        joint.CreateLocalRot1Attr(_quat_xyzw_to_gf(f1[3:7]))
        mass = float(self._np("body_mass")[b])
        inertia = np.asarray(self._np("body_inertia")[b], float).reshape(3, 3)
        k, spring_rest = spec.spring
        token = "linear" if button else "angular"
        to_usd = (lambda v: float(v)) if button else (lambda v: math.degrees(float(v)))
        drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), token)
        drive.CreateTypeAttr("force")
        isaac: dict[str, Any] = {}
        if button:
            lo, hi = 0.0, float(spec.throw)
            damping = 2.0 * math.sqrt(k * max(mass, 1e-4))
            drive.CreateStiffnessAttr(float(k))
            drive.CreateDampingAttr(float(damping))
            drive.CreateTargetPositionAttr(float(spring_rest))
            isaac.update(drive_stiffness_n_per_m=float(k), drive_damping_n_s_per_m=damping, target_m=float(spring_rest))
        else:
            lo, hi = spec.ends
            throw = float(spec.throw)
            # flip_torque at the centre plus the controller's hysteresis, where its target flips
            stiff = float(spec.actuation) / ((0.5 + self.SWITCH_PRELOAD) * throw + float(spec.hysteresis))
            com = np.asarray(self._np("body_com")[b], float)
            r = com - pivot
            i_axis = float(axis_b @ inertia @ axis_b) + mass * float(r @ r - (r @ axis_b) ** 2)
            damping = 2.0 * math.sqrt(stiff * max(i_axis, 1e-9))
            targets = (lo - self.SWITCH_PRELOAD * throw, hi + self.SWITCH_PRELOAD * throw)
            now = targets[1] if spec.initial_state == "on" else targets[0]  # what the controller starts with
            drive.CreateStiffnessAttr(stiff * math.pi / 180.0)  # USD angular gains are per degree
            drive.CreateDampingAttr(damping * math.pi / 180.0)
            drive.CreateTargetPositionAttr(math.degrees(now))
            isaac.update(drive_stiffness_nm_per_rad=stiff, drive_damping_nm_s_per_rad=damping,
                         target_off_rad=targets[0], target_on_rad=targets[1])
            # PhysX clamps a body's angular velocity (100 rad/s by default) after integrating external torques and
            # before solving joints, so a gram-scale lever never felt more than I * 100 / dt (0.03 N m on a 3 g
            # one): a 0.1 N m twist moved it as if its drive were 12x stiffer. Raised, as for a screw.
            bprim = self.stage.GetPrimAtPath(self.body_path[b])
            bprim.AddAppliedSchema("PhysxRigidBodyAPI")
            bprim.CreateAttribute("physxRigidBody:maxAngularVelocity", Sdf.ValueTypeNames.Float).Set(1.0e6)
        joint.CreateLowerLimitAttr(to_usd(lo))
        joint.CreateUpperLimitAttr(to_usd(hi))
        prim = joint.GetPrim()
        prim.AddAppliedSchema(f"PhysicsJointStateAPI:{token}")
        prim.CreateAttribute(f"state:{token}:physics:position", Sdf.ValueTypeNames.Float).Set(to_usd(m.q))
        prim.CreateAttribute(f"state:{token}:physics:velocity", Sdf.ValueTypeNames.Float).Set(0.0)
        if a >= 0 and a in self.body_path:
            UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(self.body_path[b])).CreateFilteredPairsRel(
            ).AddTarget(Sdf.Path(self.body_path[a]))
        bodies = tuple(self.body_path.get(x, ROOT) if x >= 0 else ROOT for x in (a, b))
        descriptor = spec.descriptor(bodies=bodies, joints={"joint": [path]}, rel_pose=rest,
                                     extra_params={"isaac": isaac})
        self.__dict__.setdefault("mechanism_states_at_export", {})[spec.name] = m.state
        if m.state != spec.initial_state:
            self.notes.append(f"mechanism {spec.name!r} was {m.state!r} at export; the stage starts it "
                              f"{spec.initial_state!r} with its part where it was")
        self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.mechanism_descriptors.append(descriptor)
        self.counts["mechanisms"] += 1
        self.counts["mechanism_joints"] += 1
        self.counts["mechanism_buttons" if button else "mechanism_switches"] += 1

    # .................................................. latches
    def _latches(self) -> None:
        """A latch (rss-mechanism/1 ``type: latch``): its state, its key and its screen's looks, for a controller.

        Nothing physical is added: the key is the stage's own joint (the asset's, exported as one, or a button's
        ``/root/Mechanisms/<button>/joint``). ``/root/Mechanisms/<name>`` carries the descriptor (customData
        ``rss:mechanism``) and the state a controller keeps -- ``rss:latch:state`` (the initial state), ``rss:latch:
        presses`` (0) -- and, per state, the material and ``displayColor`` each screen prim shows in it
        (``params.isaac.looks``): a state with a colour gets a constant-colour material of the screen's finish
        (no texture: a dark screen), one shown as built the screen's own material and colour. The screen prims are
        bound to the initial state's look. ``params.isaac.source`` gives the key's joint, its kind and ``press`` /
        ``release`` in USD units (degrees for a hinge); the bundle's ``rss_latch_runtime.py`` steps it in Isaac.
        """
        from pxr import Gf, Sdf, UsdShade

        from robosimstudio.core.render.finish import finish_for

        items = [m for m in self._mechanism_items() if getattr(m.spec, "type", "") == "latch"]
        if not items:
            return
        for m in items:
            spec = m.spec
            scope = self.mechanism_scopes[spec.name]
            a, b = int(m.body_a), int(m.body_b)
            bodies = tuple(self.body_path.get(x, ROOT) if x >= 0 else ROOT for x in (a, b))
            source: dict[str, Any] = {"kind": spec.source_kind}
            joints: dict[str, list[str]] = {}
            if spec.source_kind == "joint":
                path, kind = self.joint_index_path.get(int(m.joint), (None, None))
                if path is None:
                    self.unsupported[f"latch {spec.name!r}: its key's joint {spec.source!r} is not in the stage"] += 1
                    continue
                to_usd = math.degrees if kind == "Revolute" else float
                source.update(joint=path, joint_kind=kind, units="deg" if kind == "Revolute" else "m",
                              press=to_usd(float(spec.press)), release=to_usd(float(spec.release)))
                joints["source"] = [path]
            elif spec.source_kind == "button":
                source.update(button=spec.source, joint=f"{self.mechanism_scopes.get(spec.source, '')}/joint",
                              joint_kind="Prismatic", units="m")
            sets = [{"button": k, "to_state": s, "joint": f"{self.mechanism_scopes.get(k, '')}/joint"}
                    for k, s in spec.sets]
            screen = [int(s) for s in (m.screen_shapes if m.screen_shapes is not None else ())]
            prims = [self.shape_paths[s] for s in screen if s in self.shape_paths]
            if len(prims) != len(screen):
                self.unsupported[f"latch {spec.name!r}: {len(screen) - len(prims)} screen shape(s) not in the stage"] += 1
            looks: dict[str, dict[str, Any]] = {}
            base = m.base_colors if m.base_colors is not None else np.zeros((len(screen), 3))
            for state, colour in spec.looks or ():
                per: dict[str, Any] = {}
                for i, s in enumerate(screen):
                    if s not in self.shape_paths:
                        continue
                    prim = self.stage.GetPrimAtPath(self.shape_paths[s])
                    shown = tuple(float(v) for v in (base[i] if colour is None else colour))
                    finish = self.finishes.get(s) or finish_for(shown)
                    if colour is None:
                        own = UsdShade.MaterialBindingAPI(prim).GetDirectBinding().GetMaterialPath()
                        material = str(own) if own else str(self.library.material(finish).GetPath())
                    else:
                        flat = dataclasses.replace(finish, texture="", roughness_texture="")
                        material = str(self.library.material(flat, shown).GetPath())
                    per[self.shape_paths[s]] = {"material": material, "display_color": list(shown)}
                looks[state] = per
            initial = looks.get(spec.initial_state, {})
            for prim_path, look in initial.items():
                prim = self.stage.GetPrimAtPath(prim_path)
                UsdShade.MaterialBindingAPI.Apply(prim)
                UsdShade.MaterialBindingAPI(prim).Bind(UsdShade.Material(self.stage.GetPrimAtPath(look["material"])))
                attr = prim.GetAttribute("primvars:displayColor")
                if attr:
                    attr.Set([Gf.Vec3f(*look["display_color"])])
            sp = self.stage.GetPrimAtPath(scope)
            sp.CreateAttribute("rss:latch:state", Sdf.ValueTypeNames.String).Set(str(spec.initial_state))
            sp.CreateAttribute("rss:latch:presses", Sdf.ValueTypeNames.Int).Set(0)
            isaac = {"source": source, "sets": sets, "screen_prims": prims, "looks": looks,
                     "state_attr": f"{scope}.rss:latch:state", "presses_attr": f"{scope}.rss:latch:presses",
                     "runtime": "rss_latch_runtime.py"}
            if int(getattr(m, "stamp_body", -1)) >= 0 and m.stamp_body in self.body_path:
                # a stamp latch (2026-11-13): the face (probe points in the face body's frame, its -z down) and the
                # key's bodies a probe must not count; the controller appends the body under the face per press
                isaac["stamp"] = {"face_body": self.body_path[m.stamp_body],
                                  "points_local": [[float(v) for v in p] for p in m.stamp_points],
                                  "down_local": [0.0, 0.0, -1.0], "reach_m": float(spec.stamp_reach or 0.005),
                                  "exclude_bodies": [p for p in bodies if p != ROOT],
                                  "stamped_attr": f"{scope}.rss:latch:stamped"}
                sp.CreateAttribute("rss:latch:stamped", Sdf.ValueTypeNames.StringArray).Set([])
            elif getattr(spec, "stamp", None):
                self.unsupported[f"latch {spec.name!r}: its stamp face body is not in the stage"] += 1
            descriptor = spec.descriptor(bodies=bodies, joints=joints, extra_params={"isaac": isaac})
            self.__dict__.setdefault("mechanism_states_at_export", {})[spec.name] = m.state
            if m.state != spec.initial_state:
                self.notes.append(f"latch {spec.name!r} was {m.state!r} at export; the stage starts it "
                                  f"{spec.initial_state!r} (its screen in that look)")
            sp.SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
            self.mechanism_descriptors.append(descriptor)
            self.counts["mechanisms"] += 1
            self.counts["mechanism_latches"] += 1
        runtime = Path(__file__).resolve().parent / "latch_runtime.py"
        if runtime.is_file():
            (self.out / "rss_latch_runtime.py").write_text(runtime.read_text())

    # .................................................. seals and sticks
    SEAL_STRIP_MASS = 0.002
    """A seal's strip in the stage [kg]: a zip track's few grams."""
    SEAL_STRIP_HALF_THICKNESS = 7.5e-4
    SEAL_ZIP_IN_S = 0.2

    # PhysX defaults for unauthored solver position iteration counts (PhysxArticulationAPI / PhysxRigidBodyAPI)
    ARTICULATION_POSITION_ITERATIONS = 32
    RIGID_POSITION_ITERATIONS = 16

    TAPE_SNAP_PUSH_M = 0.01
    """How far a tape snap's carrier may be pushed INTO its link along the tape normal by the joint (the contact stops it
    long before: the joint only forbids pulling off)."""

    TAPE_CARRIER_MAX_HALF_THICKNESS_M = 0.0015
    """A tape snap's carrier is a thin strip: one box collider at most 3 mm thick and at most a tenth as thick as wide."""

    def _tape_snaps(self) -> None:
        """A snap between an articulation link and the rigid carrier of a stuck tape (``rss.stick``'s rigid side) as a
        ONE-SIDED D6 with a seam bend (coordinator A, 2026-11-15, GX011112).

        A FixedJoint there carried the whole load path: an upright sealed carton standing on its 6 g, 1.2 mm bottom tape
        backing put the carton's weight (compression) and the floor's moment about the seam through the two welds, and
        PhysX broke both (12 N / 0.45 N m physical) although a real taped carton stands on its tape: tape is pulled off
        (peel/shear), never pushed through, and it folds along the seam. So, in the carrier's box axes (x = long axis =
        the seam line, z = the thin axis = the tape normal), the D6:

        * shear (transX, transY) and in-plane twist (rotZ): drives capped at the snap's break force / torque (an
          articulation catch's law): locked, they fought the flap contact and PhysX put landing impacts through them;
          rotY (pitch along the seam) free: the flap face holds it by contact, with the one-sided normal;
        * transZ ONE-SIDED: pull-off locked, push-in free (``TAPE_SNAP_PUSH_M``); the push is carried by contact, so
          ``physics:collisionEnabled`` is on and the carrier's ``physxCollision:restOffset`` is the mated gap between
          the carrier's and the link's box surfaces (the adhesive layer), so contact holds the mated pose;
        * rotX (fold about the seam) free with an angular drive at the tape's bending stiffness: D (the stick sheet's
          plate bending stiffness, E h^3 / 12(1 - nu^2), from its exported material) times the seam length over the
          bent half width (the carrier's half width), target the mated (flat) angle.

        Break force / torque are unchanged (scaled by ``_articulation_break_limits`` like every link joint). A carrier
        that is not one thin box (``TAPE_CARRIER_MAX_HALF_THICKNESS_M``; a clip frame, a card holder) keeps its weld.
        """
        from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics

        cands = getattr(self, "tape_snap_candidates", None) or []
        if not cands:
            return
        descs = {d.get("name"): d for d in getattr(self, "mechanism_descriptors", [])}
        sheets = {}
        for d in descs.values():
            if d.get("type") == "stick" and len(d.get("bodies", [])) == 2:
                sheets[d["bodies"][1]] = (d.get("params") or {}).get("sheet") or d["bodies"][0]
        report = getattr(self, "cloth_report", {}) or {}

        def cubes(body_path: str) -> list:
            out = []
            root = self.stage.GetPrimAtPath(body_path)
            for p in Usd.PrimRange(root):
                if p != root and p.HasAPI(UsdPhysics.RigidBodyAPI):
                    continue
                if p.IsA(UsdGeom.Cube) and p.HasAPI(UsdPhysics.CollisionAPI):
                    out.append(p)
            return out

        def colliders(body_path: str) -> list:
            out = []
            root = self.stage.GetPrimAtPath(body_path)
            for p in Usd.PrimRange(root):
                if p != root and p.HasAPI(UsdPhysics.RigidBodyAPI):
                    continue
                if p.HasAPI(UsdPhysics.CollisionAPI) and (p.IsA(UsdGeom.Cube) or p.IsA(UsdGeom.Mesh)):
                    out.append(p)
            return out

        def collider_points(prim, body_path: str):
            # a box's corners or a mesh's points, in the body's frame
            m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            mb = UsdGeom.Xformable(self.stage.GetPrimAtPath(body_path)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            M = np.array([[(m * mb.GetInverse())[i][j] for j in range(4)] for i in range(4)], float)
            if prim.IsA(UsdGeom.Cube):
                h = float(UsdGeom.Cube(prim).GetSizeAttr().Get() or 2.0) / 2.0
                loc = np.array([[sx, sy, sz] for sx in (-h, h) for sy in (-h, h) for sz in (-h, h)], float)
            else:
                pts = UsdGeom.Mesh(prim).GetPointsAttr().Get()
                if not pts:
                    return None
                loc = np.asarray(pts, float)
            return loc @ M[:3, :3] + M[3, :3]

        def box_in_body(cube, body_path: str):
            # (centre, rotation matrix columns = box axes, half extents) in the body's frame
            m = UsdGeom.Xformable(cube).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            mb = UsdGeom.Xformable(self.stage.GetPrimAtPath(body_path)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            rel = m * mb.GetInverse()  # row-vector convention: cube -> body
            size = float(UsdGeom.Cube(cube).GetSizeAttr().Get() or 2.0)
            M = np.array([[rel[i][j] for j in range(4)] for i in range(4)], float)
            axes = M[:3, :3]  # rows = cube unit axes scaled
            lens = np.linalg.norm(axes, axis=1)
            half = lens * size / 2.0
            R = (axes / lens[:, None]).T  # columns = unit axes in body frame
            return M[3, :3].copy(), R, half

        def quat_from_matrix(R: np.ndarray) -> np.ndarray:
            # xyzw from a rotation matrix (columns = rotated axes)
            t = np.trace(R)
            if t > 0:
                s = math.sqrt(t + 1.0) * 2
                q = [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, 0.25 * s]
            else:
                i = int(np.argmax(np.diag(R)))
                j, k = (i + 1) % 3, (i + 2) % 3
                s = math.sqrt(1.0 + R[i, i] - R[j, j] - R[k, k]) * 2
                q = [0.0, 0.0, 0.0, (R[k, j] - R[j, k]) / s]
                q[i] = 0.25 * s
                q[j] = (R[j, i] + R[i, j]) / s
                q[k] = (R[k, i] + R[i, k]) / s
            q = np.asarray(q, float)
            return q / np.linalg.norm(q)

        def q_of(gq) -> np.ndarray:
            im = gq.GetImaginary()
            return np.array([im[0], im[1], im[2], gq.GetReal()], float)

        gaps: dict[str, list] = {}
        for c in cands:
            prim = self.stage.GetPrimAtPath(c["path"])
            if not prim or not prim.IsA(UsdPhysics.FixedJoint):
                continue
            cpath, lpath = self.body_path[c["carrier"]], self.body_path[c["link"]]
            cb = cubes(cpath)
            if len(cb) != 1:
                continue  # not a tape backing (a clip frame, a card holder: a mesh): its weld stays
            ctr, Rc, half = box_in_body(cb[0], cpath)
            order = np.argsort(half)  # thin, mid, long
            if half[order[0]] > self.TAPE_CARRIER_MAX_HALF_THICKNESS_M or half[order[0]] > 0.1 * half[order[1]]:
                continue  # not a thin strip under a laminated tape: its weld stays
            ex, ez = Rc[:, order[2]], Rc[:, order[0]]
            ey = np.cross(ez, ex)
            Q = quat_from_matrix(np.stack([ex, ey, ez], axis=1))  # joint axes in the carrier's frame
            # bending: the stick sheet's plate stiffness
            sheet = sheets.get(cpath)
            rep = report.get(sheet, {}) if sheet else {}
            D = None
            sh = rep.get("superdex_shell") or {}
            if sh.get("bending_D_Nm"):
                D = float(sh["bending_D_Nm"])
            elif rep.get("written"):
                w = rep["written"]
                h = float(w.get("surfaceThickness") or 0.0)
                E, nu = float(w.get("youngsModulus") or 0.0), float(w.get("poissonsRatio") or 0.3)
                D = E * h ** 3 / (12.0 * (1.0 - nu * nu)) if h > 0 and E > 0 else None
            if D is None:
                self.notes.append(f"tape snap {c['name']!r}: no tape sheet material for {cpath}, kept as a weld")
                continue
            k_rad = D * (2.0 * half[order[2]]) / max(half[order[1]], 1e-4)
            j = UsdPhysics.Joint(prim)
            t0 = [str(t) for t in j.GetBody0Rel().GetTargets()]
            t1 = [str(t) for t in j.GetBody1Rel().GetTargets()]
            p0, p1 = np.array(j.GetLocalPos0Attr().Get(), float), np.array(j.GetLocalPos1Attr().Get(), float)
            q0, q1 = q_of(j.GetLocalRot0Attr().Get()), q_of(j.GetLocalRot1Attr().Get())
            if not (t1 and t1[0] in (cpath, lpath) and t0 and t0[0] in (cpath, lpath)):
                continue
            ident_ok = np.allclose(p1, 0.0, atol=1e-7) and abs(abs(q1[3]) - 1.0) < 1e-6
            if not ident_ok:
                continue
            carrier_is_1 = t1[0] == cpath
            # T01 = body1 in body0's frame (frame 0 = that pose, frame 1 = identity)
            T01p, T01q = p0, q0
            if carrier_is_1:
                f0p, f0q = T01p, _quat_mul(T01q, Q)
                f1p, f1q = np.zeros(3), Q
                link_in_c = -_quat_rotate(_quat_conj(T01q), T01p)
            else:
                f0p, f0q = np.zeros(3), Q
                inv_q = _quat_conj(T01q)
                f1p, f1q = -_quat_rotate(inv_q, T01p), _quat_mul(inv_q, Q)
                link_in_c = T01p
            # the link's side of the carrier, along the joint z (in the carrier's frame)
            lz = float(np.dot(link_in_c - ctr, ez))
            side = -1.0 if lz < 0 else 1.0
            sgn = (1.0 if carrier_is_1 else -1.0) * (-side)   # sign of transZ that pulls the tape off
            # the mated gap: link boxes under the carrier's footprint, their surface toward the carrier
            gap = None
            for lc in colliders(lpath):
                corners = collider_points(lc, lpath)
                if corners is None:
                    continue
                if carrier_is_1:  # link = body0; point in body0 -> body1 (carrier): inverse(T01)
                    pc = [_quat_rotate(_quat_conj(T01q), x - T01p) for x in corners]
                else:              # link = body1; point in body1 -> body0 (carrier): T01
                    pc = [T01p + _quat_rotate(T01q, x) for x in corners]
                pc = np.array([[np.dot(x - ctr, ex), np.dot(x - ctr, ey), np.dot(x - ctr, ez)] for x in pc])
                hx, hy = half[order[2]], half[order[1]]
                if pc[:, 0].max() < -hx or pc[:, 0].min() > hx or pc[:, 1].max() < -hy or pc[:, 1].min() > hy:
                    continue
                hz = half[order[0]]
                g = (-hz - pc[:, 2].max()) if side < 0 else (pc[:, 2].min() - hz)
                ro = lc.GetAttribute("physxCollision:restOffset")
                rv = ro.Get() if ro and ro.HasAuthoredValue() else None
                if rv is not None and math.isfinite(float(rv)) and float(rv) > 0:
                    g -= float(rv)  # PhysX rests at the sum of both shapes' rest offsets
                gap = g if gap is None else min(gap, g)
            # replace the weld with the D6
            attrs = {a.GetName(): a.Get() for a in prim.GetAttributes() if a.HasAuthoredValue()}
            cd = dict(prim.GetCustomData())
            path = c["path"]
            self.stage.RemovePrim(path)
            d6 = UsdPhysics.Joint.Define(self.stage, path)
            d6.CreateBody0Rel().SetTargets([Sdf.Path(t0[0])])
            d6.CreateBody1Rel().SetTargets([Sdf.Path(t1[0])])
            d6.CreateLocalPos0Attr(Gf.Vec3f(*map(float, f0p)))
            d6.CreateLocalRot0Attr(_quat_xyzw_to_gf(f0q))
            d6.CreateLocalPos1Attr(Gf.Vec3f(*map(float, f1p)))
            d6.CreateLocalRot1Attr(_quat_xyzw_to_gf(f1q))
            d6.CreateExcludeFromArticulationAttr(True)
            d6.CreateJointEnabledAttr(bool(attrs.get("physics:jointEnabled", False)))
            d6.CreateCollisionEnabledAttr(True)
            if attrs.get("physics:breakForce") is not None:
                d6.CreateBreakForceAttr(float(attrs["physics:breakForce"]))
            if attrs.get("physics:breakTorque") is not None:
                d6.CreateBreakTorqueAttr(float(attrs["physics:breakTorque"]))
            jp = d6.GetPrim()
            # shear (transX/Y) and in-plane twist (rotZ): drives capped at the snap's own break force / torque, as an
            # articulation catch's (saturating within 1 mm / 0.5 deg); a hard lock there fights the flap contact and PhysX
            # routed landing impacts through it (GX011112: torque spikes > 57 N m on a 1 kg carton, 2026-11-15). Past the cap
            # the tape slides; the runtime frees the snap once it is release_pos_tol off. rotY (the backing pitching along
            # the seam) is held by the flap face through contact, with the one-sided normal: free here.
            bf, bt = attrs.get("physics:breakForce"), attrs.get("physics:breakTorque")
            for dof, cap, kind in (("transX", bf, "lin"), ("transY", bf, "lin"), ("rotZ", bt, "ang")):
                if cap is None or not math.isfinite(float(cap)):
                    lim = UsdPhysics.LimitAPI.Apply(jp, dof)
                    lim.CreateLowAttr(1.0)
                    lim.CreateHighAttr(-1.0)  # no limit given: locked
                    continue
                k = float(cap) / 0.001 if kind == "lin" else float(cap) / 0.5  # angular stiffness is per degree
                dr = UsdPhysics.DriveAPI.Apply(jp, dof)
                dr.CreateTypeAttr("force")
                dr.CreateStiffnessAttr(float(k))
                dr.CreateDampingAttr(float(0.05 * k))
                dr.CreateMaxForceAttr(float(cap))
                dr.CreateTargetPositionAttr(0.0)
            lim = UsdPhysics.LimitAPI.Apply(jp, "transZ")
            if sgn > 0:
                lim.CreateLowAttr(-self.TAPE_SNAP_PUSH_M)
                lim.CreateHighAttr(0.0)
            else:
                lim.CreateLowAttr(0.0)
                lim.CreateHighAttr(self.TAPE_SNAP_PUSH_M)
            drv = UsdPhysics.DriveAPI.Apply(jp, "rotX")
            drv.CreateTypeAttr("force")
            drv.CreateStiffnessAttr(float(k_rad * math.pi / 180.0))  # USD angular drive stiffness is per degree
            drv.CreateDampingAttr(0.0)
            drv.CreateTargetPositionAttr(0.0)
            info = {"seam_axis_in_carrier": [float(x) for x in ex], "normal_in_carrier": [float(x) for x in ez],
                    "pull_off_transZ_sign": int(sgn), "bend_D_Nm": D, "bend_k_nm_per_rad": float(k_rad),
                    "mated_gap_m": (float(gap) if gap is not None else None), "sheet": sheet,
                    "shear_twist": "drives capped at break force/torque", "pitch_rotY": "free (flap contact)"}
            for k, v in cd.items():
                if k != "userDocBrief":
                    jp.SetCustomDataByKey(k, v)
            jp.SetCustomDataByKey("rss:tape_snap", json.dumps(info))
            d = descs.get(c["name"])
            if d is not None:
                d.setdefault("params", {})["tape_snap"] = {"kind": "d6_one_sided", "joint": path, **info}
                self.stage.GetPrimAtPath(c["scope"]).SetCustomDataByKey("rss:mechanism", json.dumps(d))
            if gap is not None:
                gaps.setdefault(cpath, []).append(gap)
            self.counts["tape_snaps_one_sided"] += 1
        # contact at the mated gap: the carrier's rest offset = the smallest mated gap of its snaps
        for cpath, gl in gaps.items():
            g = min(gl)
            cb = cubes(cpath)[0]
            if g < 0:
                self.notes.append(f"tape snap carrier {cpath}: mated pose overlaps the link by {-g * 1e3:.2f} mm; rest offset 0")
                g = 0.0
            cb.AddAppliedSchema("PhysxCollisionAPI")
            co = cb.GetAttribute("physxCollision:contactOffset")
            cur = float(co.Get()) if co and co.HasAuthoredValue() and co.Get() is not None and co.Get() > 0 else 0.002
            cb.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float, custom=False).Set(float(g))
            cb.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float, custom=False).Set(
                float(max(cur, g + 0.001)))
            self.counts["tape_snap_carrier_rest_offsets"] += 1

    def _attachment_filters(self) -> None:
        """No contact between an attached deformable and the rigid body it is attached to WHILE the attachment is on
        (coordinator A, 2026-11-15; v2 after the film agent's review 2026-11-16).

        PhysX 110.4 lets an attached deformable that also touches its own rigid body gain momentum from nothing: 84d6a129's
        TPU case on its 22 g shell flew off at ~150 m/s in free air, 019ff5d7's label threw the 32 g device 0.3-2 m at rest
        (attachment + contact with the same body; filters by element did not help, the whole pair filter does). RoboSimStudio
        does not collide a joined part with what it is joined to either. Kept: the real material, the iteration counts.

        Every ``OmniPhysicsVtxXformAttachment`` from a deformable (src0) to a rigid body (src1 with RigidBodyAPI) gets
        customData ``rss:host_filter`` = the host path. Only attachments ENABLED in the exported state get the
        ``UsdPhysics.FilteredPairsAPI`` target on src0: a free part (a peeled stick, an unplugged flex, a dome not yet
        seated) still touches its host. A HELD cloth (``rss.sheet(held_by=...)``) is never filtered: RoboSimStudio keeps the
        holder's own shapes colliding with it (only bodies carried below the holder lose particle contact), and the
        cloth wrapped round its holder is part of the hold (019fe154's bow knot round its 1.5 g hair clip: filtered, the
        clip slid 33 mm at rest vs 13 mm). Whoever switches ``attachmentEnabled`` later (level1 goal state, mech_runtime peel /
        re-stick / unplug / re-plug) switches the same FilteredPairs target with it.

        Limitation (recorded): big loads through such an attachment (squeezing the case in L2) can still self-propel in PhysX.
        """
        from pxr import Sdf, UsdPhysics

        # pairs filtered BEFORE this pass (seal strips from the bag side, rod joins from the host side, ...): not ours,
        # never tagged, so goals / mech_runtime do not switch filters they do not own. Either side, either direction.
        pre = set()
        for p in self.stage.Traverse():
            if p.HasAPI(UsdPhysics.FilteredPairsAPI):
                for t in UsdPhysics.FilteredPairsAPI(p).GetFilteredPairsRel().GetTargets():
                    pre.add((str(p.GetPath()), str(t)))
                    pre.add((str(t), str(p.GetPath())))
        for prim in self.stage.Traverse():
            if prim.GetTypeName() != "OmniPhysicsVtxXformAttachment":
                continue
            s0 = prim.GetRelationship("omniphysics:src0")
            s1 = prim.GetRelationship("omniphysics:src1")
            t0 = s0.GetTargets() if s0 else []
            t1 = s1.GetTargets() if s1 else []
            if len(t0) != 1 or len(t1) != 1:
                continue
            soft, host = self.stage.GetPrimAtPath(t0[0]), self.stage.GetPrimAtPath(t1[0])
            if not (soft and host) or not host.HasAPI(UsdPhysics.RigidBodyAPI) or soft.HasAPI(UsdPhysics.RigidBodyAPI):
                continue  # world/static anchor, or rigid<->rigid: nothing to filter
            if prim.GetCustomDataByKey("rss:held_by"):
                self.counts["attachment_held_cloth_unfiltered"] += 1
                continue  # held cloth: RoboSimStudio keeps the holder's own shapes touching it (cloth.HeldCloth)
            if (str(t0[0]), str(t1[0])) in pre:
                self.counts["attachment_prefiltered_untagged"] += 1
                continue  # already filtered (either side) before this pass: not ours, no tag
            prim.SetCustomDataByKey("rss:host_filter", str(t1[0]))
            self.counts["attachment_host_filter_tags"] += 1
            on = prim.GetAttribute("omniphysics:attachmentEnabled")
            if on and on.HasAuthoredValue() and not on.Get():
                continue  # starts off: the part is free and touches its host (pair ours: switched on when enabled)
            rel = UsdPhysics.FilteredPairsAPI.Apply(soft).CreateFilteredPairsRel()
            if Sdf.Path(t1[0]) not in rel.GetTargets():
                rel.AddTarget(Sdf.Path(t1[0]))
                self.counts["attachment_filtered_pairs"] += 1
                self.__dict__.setdefault("attachment_filters", {}).setdefault(str(t0[0]), []).append(str(t1[0]))

    def _articulation_break_limits(self) -> None:
        """Break limits of mechanism joints on an articulation's link, scaled for PhysX's GPU TGS solver.

        Isaac Sim 6.2 (GPU dynamics, TGS) measures the force on a maximal joint that has an articulation link as a
        body summed over the solver's position iterations (the larger of the two bodies' counts), not averaged: a
        0.55 kg toner hung on a printer chassis link by a 22 N snap read ~173 N (5.4 N x 32) and broke on the 3rd
        step; 200 N held, 100 N broke; 8 / 64 iterations moved the threshold to 8x / 64x; the same joint to the world
        or to a free body (the CPU pipeline, PGS too) held at 22 N. So such a joint's ``breakForce`` / ``breakTorque``
        is authored times that count (the physical limit stays in the descriptor and in customData
        ``rss:break_force_n`` / ``rss:break_torque_nm``); joints between free bodies are left as they are.
        """
        from pxr import Usd, UsdPhysics

        mech = self.stage.GetPrimAtPath(f"{ROOT}/Mechanisms")
        if not mech or not getattr(self, "articulation_roots", None):
            return
        roots = {r: self.stage.GetPrimAtPath(r) for r in self.articulation_roots}

        def link_root(path: str):
            for r, prim in roots.items():
                if path.startswith(r + "/"):
                    return prim
            return None

        def iterations(path: str) -> int:
            root = link_root(path)
            if root is not None:
                a = root.GetAttribute("physxArticulation:solverPositionIterationCount")
                return int(a.Get()) if a and a.HasAuthoredValue() else self.ARTICULATION_POSITION_ITERATIONS
            prim = self.stage.GetPrimAtPath(path)
            if not prim or not prim.HasAPI(UsdPhysics.RigidBodyAPI):
                return 1  # the world
            a = prim.GetAttribute("physxRigidBody:solverPositionIterationCount")
            return int(a.Get()) if a and a.HasAuthoredValue() else self.RIGID_POSITION_ITERATIONS

        for prim in Usd.PrimRange(mech):
            if not prim.IsA(UsdPhysics.Joint):
                continue
            joint = UsdPhysics.Joint(prim)
            bodies = [str(t) for rel in (joint.GetBody0Rel(), joint.GetBody1Rel()) for t in rel.GetTargets()]
            if not any(link_root(b) is not None for b in bodies):
                continue
            n = max([iterations(b) for b in bodies] + [1])
            for attr, key in ((joint.GetBreakForceAttr(), "rss:break_force_n"),
                              (joint.GetBreakTorqueAttr(), "rss:break_torque_nm")):
                v = attr.Get() if attr and attr.HasAuthoredValue() else None
                if v is None or not math.isfinite(float(v)):
                    continue
                prim.SetCustomDataByKey(key, float(v))
                attr.Set(float(v) * n)
                self.counts["articulation_link_break_limits_scaled"] += 1

    def _particle_sets_manifest(self) -> dict:
        """PROPOSAL 2026-11-12: every named particle set of an exported deformable (spec ``particle_sets`` selectors
        and sets an entity resolves itself, ``entity.sets`` keyed "<name>/<set>") as indices into its exported points,
        so evaluators can measure sub-parts (feature_a/a_set/particle_set... checks): {object: {set: [vertex, ...]}}."""
        out: dict = {}
        paths = getattr(self, "deformable_paths", {})
        names = []
        try:
            names = list(self.sim.names())
        except Exception:  # noqa: BLE001
            return out
        for name in names:
            got = paths.get(name)
            if got is None:
                continue
            try:
                ent = self.sim[name].entity
            except Exception:  # noqa: BLE001
                continue
            sets = dict(getattr(ent, "sets", {}) or {})
            if not sets:
                continue
            local_of = {int(g): i for i, g in enumerate(np.asarray(got[1]).reshape(-1))}
            for key, idx in sets.items():
                obj, _, set_name = str(key).rpartition("/")
                vtx = [local_of[int(g)] for g in np.asarray(idx).reshape(-1) if int(g) in local_of]
                if vtx:
                    out.setdefault(obj or name, {})[set_name] = vtx
        if out:
            self.notes.append(f"particle sets exported for {sorted(out)} (manifest particle_sets)")
        return out

    def _held_mechanisms(self) -> None:
        """Seals and sticks (rss-mechanism/1 ``seal``, ``stick``): what holds a deformable, the PhysX way.

        RoboSimStudio holds a seal's two lips together in SuperDex's own solve (node pairs tied across the
        mouth) and a stick's sheet on its body by SuperDex node pins; PhysX has neither, so:

        * a **seal**, per point across the mouth: two thin rigid strips (``top_<k>``, ``bottom_<k>``,
          :data:`SEAL_STRIP_MASS` each, a box over the point's nodes, filtered against the bag and each other) each held to its
          lip's nodes by an ``OmniPhysicsVtxXformAttachment`` (the bag's surface deformable to the strip, at the
          nodes' exported places in the strip's frame), and a ``FixedJoint`` ``closed_<k>`` bottom -> top
          (``breakForce`` = the seal's break force, enabled when the seal starts closed, frames from the
          exported poses). The controller closes a point again (``triggers.close``) and opens the seal.
        * a **stick**: one ``OmniPhysicsVtxXformAttachment`` from the sheet's bonded nodes to the body, at the
          bonds' anchors in the body's frame. PhysX attachments have no strength: the bonds hold whatever
          pulls, and a peel is the controller's to make (``set_state("peeled")`` disables it).
        """
        items = [m for m in self._mechanism_items() if getattr(m.spec, "type", "") in ("seal", "stick")
                 or getattr(m, "soft_side", "")]
        if not items:
            return
        try:
            pq = self.sim.pipeline.state_0.particle_q.numpy()
        except Exception:  # noqa: BLE001
            pq = self._np("particle_q")
        paths = getattr(self, "deformable_paths", {})
        for m in items:
            spec = m.spec
            got = paths.get(m.deformable)
            if getattr(m, "soft_side", ""):
                self._soft_join(m, self.mechanism_scopes[spec.name], got, np.asarray(pq, float))
                self.__dict__.setdefault("mechanism_states_at_export", {})[spec.name] = m.state
                continue
            if got is None or got[2] != "surface":
                self.unsupported[f"{spec.type} {spec.name!r}: {m.deformable!r} was not exported as a surface deformable"] += 1
                continue
            path, parts, _ = got
            local_of = {int(g): i for i, g in enumerate(np.asarray(parts).reshape(-1))}
            scope = self.mechanism_scopes[spec.name]
            if spec.type == "seal":
                self._seal(m, scope, path, local_of, np.asarray(pq, float))
            else:
                self._stick(m, scope, path, local_of)
            self.__dict__.setdefault("mechanism_states_at_export", {})[spec.name] = m.state
            if m.state != spec.initial_state:
                self.notes.append(f"mechanism {spec.name!r} was {m.state!r} at export; exported in its initial "
                                  f"state {spec.initial_state!r}")

    def _attachment(self, path: str, deformable: str, body: str, vtx: list[int], local: np.ndarray) -> str:
        from pxr import Gf, Sdf

        att = self.stage.DefinePrim(path, "OmniPhysicsVtxXformAttachment")
        att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(deformable)])
        att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path(body)])
        att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set([int(v) for v in vtx])
        att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(
            [Gf.Vec3f(*map(float, p)) for p in local])
        att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
        self.counts["mechanism_attachments"] += 1
        return path

    def _seal(self, m, scope: str, bag: str, local_of: dict, pq: np.ndarray) -> None:
        from pxr import Gf, Sdf, UsdGeom, UsdPhysics

        spec = m.spec
        points = list(m.points)
        tops = [pq[np.asarray(p.a_nodes)] for p in points]
        bots = [pq[np.asarray(p.b_nodes)] for p in points]
        # the strips' frame: n from the bottom lip to the top, across the mouth, and along the bag
        n = np.mean([t.mean(0) - b.mean(0) for t, b in zip(tops, bots)], axis=0)
        n = n / max(np.linalg.norm(n), 1e-12)
        spread = np.concatenate(tops) - np.concatenate(tops).mean(0)
        spread = spread - np.outer(spread @ n, n)
        across = np.linalg.svd(spread, full_matrices=False)[2][0]
        if len(points) > 1 and float(np.dot(tops[-1].mean(0) - tops[0].mean(0), across)) < 0.0:
            across = -across
        along = np.cross(across, n)
        rot = np.stack([along, across, n], axis=1)
        q = _mat_to_quat_xyzw(rot)
        closed = spec.initial_state == spec.joined_state
        half_t = self.SEAL_STRIP_HALF_THICKNESS
        UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(bag))
        filtered = UsdPhysics.FilteredPairsAPI(self.stage.GetPrimAtPath(bag)).CreateFilteredPairsRel()
        joints, point_params, attachments = [], [], []
        body_paths: dict[tuple[int, str], str] = {}
        poses: dict[tuple[int, str], np.ndarray] = {}
        for k, (p, top, bot) in enumerate(zip(points, tops, bots)):
            for side, nodes, x in (("bottom", p.b_nodes, bot), ("top", p.a_nodes, top)):
                c = x.mean(axis=0)
                local = (x - c) @ rot
                half = np.abs(local).max(axis=0) + np.array([1.0e-3, 1.0e-3, 0.0])
                half[2] = half_t
                body = f"{scope}/{side}_{k}"
                xf = UsdGeom.Xform.Define(self.stage, body)
                xf.AddTranslateOp().Set(Gf.Vec3d(*map(float, c)))
                xf.AddOrientOp().Set(_quat_xyzw_to_gf(q))
                prim = xf.GetPrim()
                UsdPhysics.RigidBodyAPI.Apply(prim)
                mass = UsdPhysics.MassAPI.Apply(prim)
                mass.CreateMassAttr(self.SEAL_STRIP_MASS)
                prim.AddAppliedSchema("PhysxRigidBodyAPI")
                prim.CreateAttribute("physxRigidBody:enableCCD", Sdf.ValueTypeNames.Bool).Set(False)
                cube = UsdGeom.Cube.Define(self.stage, f"{body}/collider")
                cube.CreateSizeAttr(2.0)
                cube.AddScaleOp().Set(Gf.Vec3f(*map(float, half)))
                cube.CreateDisplayColorAttr([Gf.Vec3f(0.22, 0.24, 0.27)])
                UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
                filtered.AddTarget(Sdf.Path(body))
                vtx = [local_of[int(g)] for g in nodes]
                attachments.append(self._attachment(f"{body}_attachment", bag, body, vtx, local))
                body_paths[(k, side)] = body
                poses[(k, side)] = np.concatenate([c, q])
                self.counts["seal_strips"] += 1
            # a zip's two tracks interlock: the pair does not collide (the joint holds it), so a top strip pressed
            # back askew is not caught on the edge of its bottom one
            UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(body_paths[(k, "top")])).CreateFilteredPairsRel(
            ).AddTarget(Sdf.Path(body_paths[(k, "bottom")]))
            pb, pt = poses[(k, "bottom")], poses[(k, "top")]
            qi = _quat_conj(pb[3:7])
            rel = np.concatenate([_quat_rotate(qi, pt[:3] - pb[:3]), _quat_mul(qi, pt[3:7])])
            joint = UsdPhysics.FixedJoint.Define(self.stage, f"{scope}/closed_{k}")
            joint.CreateExcludeFromArticulationAttr(True)
            joint.CreateJointEnabledAttr(bool(closed))
            joint.CreateBody0Rel().SetTargets([Sdf.Path(body_paths[(k, "bottom")])])
            joint.CreateBody1Rel().SetTargets([Sdf.Path(body_paths[(k, "top")])])
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, rel[:3])))
            joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(rel[3:7]))
            joint.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
            joint.CreateLocalRot1Attr(_quat_xyzw_to_gf([0.0, 0.0, 0.0, 1.0]))
            joint.GetPrim().AddAppliedSchema("MjcEqualityWeldAPI")
            if spec.break_force is not None:
                joint.CreateBreakForceAttr(float(spec.break_force))
            joints.append(str(joint.GetPath()))
            point_params.append({
                "bodies": [body_paths[(k, "bottom")], body_paths[(k, "top")]],
                "joint": str(joint.GetPath()),
                "rel_pose": {"p": [float(v) for v in rel[:3]], "q": [float(v) for v in rel[3:7]]},
                "nodes": len(p.a_nodes),
            })
            self.counts["mechanism_joints"] += 1
        extra = {
            "bag": bag,
            "points": point_params,
            "attachments": attachments,
            "strip": {"mass_kg": self.SEAL_STRIP_MASS, "half_thickness_m": half_t},
            "zip_in_s": self.SEAL_ZIP_IN_S,
        }
        descriptor = spec.descriptor(
            bodies=(body_paths[(0, "bottom")], body_paths[(0, "top")]),
            joints={spec.joined_state: joints, spec.free_state: []},
            rel_pose=None,
            extra_params=extra,
        )
        descriptor["params"]["rel_pose"] = point_params[0]["rel_pose"]
        self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.mechanism_descriptors.append(descriptor)
        self.counts["mechanisms"] += 1
        self.notes.append(
            f"seal {spec.name!r}: RoboSimStudio ties the bag's lips node to node; here {len(points)} pairs of "
            f"{self.SEAL_STRIP_MASS * 1e3:g} g strips are attached to the lips, each pair a FixedJoint breaking at "
            f"{spec.break_force} N (re-closed by the rss_mechanisms controller)")

    def _stick(self, m, scope: str, sheet: str, local_of: dict) -> None:
        spec = m.spec
        body = int(m.body_b)
        if body not in self.body_path:
            self.unsupported[f"stick {spec.name!r}: its body {body} is not in the stage"] += 1
            return
        vtx, anchors = [], []
        stuck = spec.initial_state == spec.joined_state
        # PROPOSAL 2026-11-12 (staged): the bundle is the scene in its INITIAL state, so a stick built stuck exports
        # its AS-BUILT bonds, not the ones still alive when the export ran. GX011526's liner peeled during the settle
        # (or the twin was saved peeled) -> 0 bonds, no attachment, while the descriptor said 'stuck'. As built:
        # a re-sticking stick's ``laid`` rows; otherwise every row (make() only pins the nodes it bonded).
        peeled_since = 0
        for pin in m.pins:
            alive = np.asarray(pin.alive, bool)
            if stuck:
                laid = getattr(pin, "laid", None)
                built = np.asarray(laid, bool) if laid is not None else np.ones(len(pin.nodes), bool)
                peeled_since += int((built & ~alive).sum())
                rows = np.flatnonzero(built)
            else:
                rows = np.flatnonzero(alive)
            for k in rows:
                g = int(pin.nodes[k])
                if g in local_of:
                    vtx.append(local_of[g])
                    anchors.append(np.asarray(pin.local[k], float))
        if peeled_since:
            self.notes.append(f"stick {spec.name!r}: {peeled_since} as-built bonds had let go in the sim before export; "
                              "exported as built (the initial state)")
            self.counts["stick_bonds_restored"] += peeled_since
        attachments = []
        if vtx and stuck:
            attachments.append(self._attachment(f"{scope}/bonds", sheet, self.body_path[body], vtx, np.asarray(anchors)))
        else:
            if stuck:
                self.unsupported[f"stick {spec.name!r}: no bond to export (pins not made yet?)"] += 1
            # 2026-11-13 (user-approved): always write the bonds attachment, EMPTY and DISABLED when the stick is built
            # peeled (or has no bond), so its state reads the free state everywhere (attachmentEnabled False) and a
            # runtime bonds nodes into this same prim when they are pressed on (restick)
            path = self._attachment(f"{scope}/bonds", sheet, self.body_path[body], [], np.zeros((0, 3)))
            self.stage.GetPrimAtPath(path).GetAttribute("omniphysics:attachmentEnabled").Set(False)
            attachments.append(path)
            self.counts["stick_empty_attachments"] += 1
        extra = {"sheet": sheet, "attachments": attachments, "bonds": len(vtx)}
        restick = bool(getattr(spec, "restick", False))
        if restick:
            # every node's place in the deformable, so a controller can bond the ones pressed on (triggers.stick)
            extra["nodes"] = int(sum(len(p.nodes) for p in m.pins))
        descriptor = spec.descriptor(bodies=(sheet, self.body_path[body]), extra_params=extra)
        self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.mechanism_descriptors.append(descriptor)
        self.counts["mechanisms"] += 1
        if restick:
            self.counts["mechanism_resticks"] += 1
        self.notes.append(
            f"stick {spec.name!r}: {len(vtx)} bonds as one PhysX attachment, which has no strength: the "
            f"{spec.break_force} N a bond peels at in RoboSimStudio is not simulated (the controller peels it on request)"
            + ("; it re-sticks in RoboSimStudio (bonds form where it is pressed on), which in PhysX is the "
               "controller's (triggers.stick)" if restick else ""))

    def _soft_join(self, m, scope: str, got, pq: np.ndarray) -> None:
        """A join, snap or plug holding a soft part's patch (rss-mechanism/1 with ``params.soft``).

        * a sheet, cloth, sponge or soft body (a surface or volume deformable): one ``OmniPhysicsVtxXformAttachment``
          ``<scope>/patch`` from the patch's nodes to the rigid body, at their places in its frame (as held: where
          they rest, or the mated places), ``attachmentEnabled`` when the mechanism starts joined. A PhysX
          attachment has no strength: the break, the re-form (``triggers.<type>``, ``per: patch``) and switching
          it are the controller's. It is in ``params.soft.attachment``, not in a state's joints (it is no joint).
        * a rod (a capsule chain): a ``FixedJoint`` ``<scope>/<joined>_0`` from the rigid body to the capsule the
          patch is on, at their exported poses, ``breakForce`` / ``breakTorque`` the mechanism's; exported only
          when it starts joined (a separate one is the controller's to make, from ``params.soft``).
        """
        from pxr import Gf, Sdf, UsdPhysics

        spec = m.spec
        pin = m.pins[0] if m.pins else None
        body = int(m.soft_body)
        joined, free = spec.joined_state, spec.free_state
        enabled = spec.initial_state == joined
        rigid_path = self.body_path.get(body)
        if pin is None or rigid_path is None:
            self.unsupported[f"{spec.type} {spec.name!r}: soft part's patch or its body not in the stage"] += 1
            return
        rods = getattr(self, "rods", {})
        soft: dict[str, Any] = {"deformable": m.deformable, "side": m.soft_side, "hold_n_per_m": float(getattr(m, "patch_hold", 0.0) or pin.stiffness * len(pin.nodes)),
                                "nodes": int(len(pin.nodes))}
        joints: list[str] = []
        attachment = None
        soft_path = None
        if got is not None and got[2] in ("surface", "volume"):
            path, parts, kind = got
            local_of = {int(g): i for i, g in enumerate(np.asarray(parts).reshape(-1))}
            vtx = [local_of[int(g)] for g in pin.nodes if int(g) in local_of]
            if len(vtx) != len(pin.nodes):
                self.unsupported[f"{spec.type} {spec.name!r}: patch nodes missing from {path}"] += 1
                return
            attachment = self._attachment(f"{scope}/patch", path, rigid_path, vtx, np.asarray(pin.local, float))
            self.stage.GetPrimAtPath(attachment).GetAttribute("omniphysics:attachmentEnabled").Set(bool(enabled))
            soft.update(kind=kind, path=path, attachment=attachment)
            mass = self._np("particle_mass")
            if mass is not None:
                soft["mass_kg"] = round(float(np.asarray(mass)[np.asarray(parts)].sum()), 8)
            soft_path = path
        elif m.deformable in rods:
            rod = rods[m.deformable]
            chain = next((c for c in getattr(self, "_rod_capsules", []) if c[0] == rod["path"]), None)
            if chain is None:
                self.unsupported[f"{spec.type} {spec.name!r}: rod {m.deformable!r} has no capsule chain"] += 1
                return
            _, seg_paths, ca, cb, _ = chain
            # the capsule most of the patch's nodes are nearest (a cord's end capsule; for a ring, one of its own)
            mids = 0.5 * (np.asarray(ca) + np.asarray(cb))
            near = np.argmin(np.linalg.norm(pq[np.asarray(pin.nodes)][:, None, :] - mids[None], axis=2), axis=1)
            seg = seg_paths[int(np.bincount(near).argmax())]
            soft.update(kind="rope", path=rod["path"], capsule=seg)
            soft_path = seg
            if enabled:
                bq = np.asarray(self.body_q[body], float)
                cq = np.asarray(self.body_poses[seg], float)
                qi = _quat_conj(bq[3:7])
                rel = np.r_[_quat_rotate(qi, cq[:3] - bq[:3]), _quat_mul(qi, cq[3:7])]
                jpath = f"{scope}/{joined}_0"
                joint = UsdPhysics.FixedJoint.Define(self.stage, jpath)
                joint.CreateExcludeFromArticulationAttr(True)
                joint.CreateJointEnabledAttr(True)
                if body in self.static_bodies:
                    joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, cq[:3])))
                    joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(cq[3:7]))
                else:
                    joint.CreateBody0Rel().SetTargets([Sdf.Path(rigid_path)])
                    joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, rel[:3])))
                    joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(rel[3:7]))
                joint.CreateBody1Rel().SetTargets([Sdf.Path(seg)])
                joint.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
                joint.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
                joint.GetPrim().AddAppliedSchema("MjcEqualityWeldAPI")
                if spec.break_force is not None:
                    joint.CreateBreakForceAttr(float(spec.break_force))
                if spec.break_torque is not None:
                    joint.CreateBreakTorqueAttr(float(spec.break_torque))
                joints.append(jpath)
                soft["joint"] = jpath
                self.counts["mechanism_joints"] += 1
        else:
            self.unsupported[f"{spec.type} {spec.name!r}: soft part {m.deformable!r} was not exported as a body"] += 1
            return
        soft["anchors_in_body_m"] = [[round(float(v), 6) for v in p] for p in np.asarray(pin.local)[:64]]
        if len(pin.local) > 64:
            soft["anchors_truncated"] = True  # the attachment prim has all of them
        a_path, b_path = (soft_path, rigid_path) if m.soft_side == "a" else (rigid_path, soft_path)
        descriptor = spec.descriptor(bodies=(a_path, b_path), joints={joined: joints, free: []},
                                     rel_pose=spec.mated, extra_params={"soft": soft})
        trigger = (descriptor.get("triggers") or {}).get(spec.type)
        if trigger is not None:
            trigger["per"] = "patch"  # the patch's centre within pos_tol, its best-fit turn within rot_tol
        self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.mechanism_descriptors.append(descriptor)
        self.counts["mechanisms"] += 1
        self.counts["mechanism_soft_joins"] += 1
        if m.state != spec.initial_state:
            self.notes.append(f"mechanism {spec.name!r} was {m.state!r} at export; exported in its initial "
                              f"state {spec.initial_state!r}")
        self.notes.append(
            f"{spec.type} {spec.name!r}: a soft part's patch ({len(pin.nodes)} nodes of {m.deformable!r}) on "
            f"{rigid_path}; " + ("a FixedJoint to the rod's capsule" if soft.get("kind") == "rope" else
                                  "one PhysX attachment, which has no strength: the break and re-form are the "
                                  "controller's (params.soft, triggers)"))

    def _joint(self, kind: str, ctx: dict, *, axis=None, dof: dict | None = None) -> str:
        from pxr import Gf, Sdf, UsdPhysics

        parent_path = self.body_path.get(ctx["parent"]) if ctx["parent"] >= 0 else None
        child_path = self.body_path[ctx["child"]]
        owner = child_path.rsplit("/", 1)[0]
        path = self.names(owner, f"joint_{ctx['name']}", "joint")
        joint = getattr(UsdPhysics, f"{kind}Joint").Define(self.stage, path)
        xp = np.asarray(ctx["xp"], float)
        xc = np.asarray(ctx["xc"], float)
        rp, rc = xp[3:7], xc[3:7]
        if axis is not None:
            # USD joints take one of X/Y/Z; Newton any unit vector. Turn both
            # joint frames so the joint's axis is their X.
            a = np.asarray(axis, float)
            a = a / (np.linalg.norm(a) or 1.0)
            align = _quat_from_two([1.0, 0.0, 0.0], a)
            rp, rc = _quat_mul(rp, align), _quat_mul(rc, align)
            joint.CreateAxisAttr("X")
        if parent_path:
            joint.CreateBody0Rel().SetTargets([Sdf.Path(parent_path)])
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, xp[:3])))
            joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(rp))
        else:
            # Anchored to the world: the parent frame is a world pose.
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, xp[:3])))
            joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(rp))
        joint.CreateBody1Rel().SetTargets([Sdf.Path(child_path)])
        joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, xc[:3])))
        joint.CreateLocalRot1Attr(_quat_xyzw_to_gf(rc))
        if dof is None:
            return path
        angular = kind == "Revolute"
        to_usd = math.degrees if angular else (lambda v: v)
        lo, hi = float(dof["lower"]), float(dof["upper"])
        if _finite_limit(lo) and _finite_limit(hi) and lo <= hi:
            joint.CreateLowerLimitAttr(to_usd(lo))
            joint.CreateUpperLimitAttr(to_usd(hi))
        token = "angular" if angular else "linear"
        # A settled q can sit a float hair past its limit (GX011116 at --settle 0: an open gripper finger at
        # 0.047502 m against 0.0475). MuJoCo then starts on a violated limit and threw both fingers 24.8 mm in the
        # roundtrip rest check. Clamp the exported state and target into the limits written above.
        def _clamp(v, _lo=lo, _hi=hi):
            if _finite_limit(_lo) and _finite_limit(_hi) and _lo <= _hi:
                return min(max(v, _lo), _hi)
            return v
        dof = dict(dof, q=_clamp(float(dof["q"])), target=_clamp(float(dof["target"])))
        drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), token)
        # USD angular gains are per degree.
        scale = math.pi / 180.0 if angular else 1.0
        drive.CreateTypeAttr("force")
        drive.CreateStiffnessAttr(float(dof["ke"]) * scale)
        drive.CreateDampingAttr(float(dof["kd"]) * scale)
        drive.CreateTargetPositionAttr(float(to_usd(float(dof["target"]))))
        if _finite_limit(float(dof["effort"])) and float(dof["effort"]) > 0:
            drive.CreateMaxForceAttr(float(dof["effort"]))
        prim = joint.GetPrim()
        prim.AddAppliedSchema(f"PhysicsJointStateAPI:{token}")
        prim.CreateAttribute(f"state:{token}:physics:position", Sdf.ValueTypeNames.Float).Set(float(to_usd(float(dof["q"]))))
        prim.CreateAttribute(f"state:{token}:physics:velocity", Sdf.ValueTypeNames.Float).Set(0.0)
        prim.AddAppliedSchema("PhysxJointAPI")
        prim.CreateAttribute("physxJoint:armature", Sdf.ValueTypeNames.Float).Set(float(dof["armature"]))
        if float(dof["friction"]) > 0:
            # The twin's Coulomb friction (N m or N) as PhysX friction effort; no unitless jointFriction guess.
            prim.AddAppliedSchema(f"PhysxJointAxisAPI:{token}")
            for kk in ("static", "dynamic"):
                prim.CreateAttribute(f"physxJointAxis:{token}:{kk}FrictionEffort", Sdf.ValueTypeNames.Float).Set(
                    float(dof["friction"]))
        if _finite_limit(float(dof["vel"])) and float(dof["vel"]) > 0:
            prim.CreateAttribute("physxJoint:maxJointVelocity", Sdf.ValueTypeNames.Float).Set(float(to_usd(float(dof["vel"]))))
        return path

    def _d6(self, ctx: dict, axes, lows, highs, dim) -> None:
        from pxr import UsdPhysics

        n_lin, n_ang = int(dim[0]), int(dim[1])
        joint_path = self.names(self.body_path[ctx["child"]].rsplit("/", 1)[0], f"joint_{ctx['name']}", "joint")
        # A generic joint, every axis locked unless a Newton DOF frees it.
        from pxr import Gf, Sdf

        joint = UsdPhysics.Joint.Define(self.stage, joint_path)
        xp, xc = np.asarray(ctx["xp"], float), np.asarray(ctx["xc"], float)
        if ctx["parent"] >= 0:
            joint.CreateBody0Rel().SetTargets([Sdf.Path(self.body_path[ctx["parent"]])])
        joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, xp[:3])))
        joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(xp[3:7]))
        joint.CreateBody1Rel().SetTargets([Sdf.Path(self.body_path[ctx["child"]])])
        joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, xc[:3])))
        joint.CreateLocalRot1Attr(_quat_xyzw_to_gf(xc[3:7]))
        free: dict[str, tuple[float, float]] = {}
        for k in range(n_lin + n_ang):
            a = np.asarray(axes[k], float)
            idx = int(np.argmax(np.abs(a)))
            if abs(abs(a[idx]) - 1.0) > 1e-4:
                self.unsupported[f"D6 joint {ctx['name']}: non-coordinate axis, locked"] += 1
                continue
            tok = ("trans" if k < n_lin else "rot") + "XYZ"[idx]
            free[tok] = (float(lows[k]), float(highs[k]))
        for tok in ("transX", "transY", "transZ", "rotX", "rotY", "rotZ"):
            lim = UsdPhysics.LimitAPI.Apply(joint.GetPrim(), tok)
            if tok not in free:
                lim.CreateLowAttr(1.0)
                lim.CreateHighAttr(-1.0)  # low > high: locked
                continue
            lo, hi = free[tok]
            if _finite_limit(lo) and _finite_limit(hi):
                conv = math.degrees if tok.startswith("rot") else (lambda v: v)
                lim.CreateLowAttr(conv(lo))
                lim.CreateHighAttr(conv(hi))
        self.notes.append(f"D6 joint {ctx['name']!r}: exported limits only, undriven")

    def _cable(self, ctx: dict, *, bend: tuple[float, float], twist: tuple[float, float]) -> None:
        """A cable joint between two rope capsules: translations locked (the rope does not stretch at these
        loads; RoboSimStudio's stretch_ke is 2e5 N/m), rotations held by spring drives at the rope's own bend and
        twist stiffness (Newton N m/rad -> USD per degree). Twist is about the capsule axis, Z."""
        joint_path = self.names(self.body_path[ctx["child"]].rsplit("/", 1)[0], f"joint_{ctx['name']}", "joint")
        self._cable_joint(joint_path, self.body_path[ctx["parent"]] if ctx["parent"] >= 0 else None,
                          self.body_path[ctx["child"]], ctx["xp"], ctx["xc"], bend=bend, twist=twist)
        self.counts["cable_joints"] += 1
        self.__dict__.setdefault("rope_bodies", set()).update(
            self.body_path[b] for b in (ctx["parent"], ctx["child"]) if b in self.body_path)

    def _cable_joint(self, joint_path: str, body0: str | None, body1: str, xp, xc, *,
                     bend: tuple[float, float], twist: tuple[float, float],
                     stretch: tuple[float, float, float] | None = None):
        """The joint both rope kinds are exported with: a generic (D6) joint, translations locked, the three
        rotations held by spring drives targeting the frames' rest pose (``xp``/``xc``: xyz + xyzw quaternion, the
        joint frame on each body). Bend about the frames' X and Y, twist about Z. Gains in N m/rad (-> per degree).
        ``stretch`` = (k [N/m], damping [N s/m], target [m]): a pre-strained rod's along-rod translation (Z) is freed
        and held by a linear spring drive instead of locked (_rod_chain, ``stress_free``)."""
        from pxr import Gf, Sdf, UsdPhysics

        joint = UsdPhysics.Joint.Define(self.stage, joint_path)
        xp, xc = np.asarray(xp, float), np.asarray(xc, float)
        if body0:
            joint.CreateBody0Rel().SetTargets([Sdf.Path(body0)])
        joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, xp[:3])))
        joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(xp[3:7]))
        joint.CreateBody1Rel().SetTargets([Sdf.Path(body1)])
        joint.CreateLocalPos1Attr(Gf.Vec3f(*map(float, xc[:3])))
        joint.CreateLocalRot1Attr(_quat_xyzw_to_gf(xc[3:7]))
        for tok in ("transX", "transY", "transZ"):
            if tok == "transZ" and stretch is not None:
                drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), tok)
                drive.CreateTypeAttr("force")
                drive.CreateStiffnessAttr(float(stretch[0]))
                drive.CreateDampingAttr(float(stretch[1]))
                drive.CreateTargetPositionAttr(float(stretch[2]))
                continue
            lim = UsdPhysics.LimitAPI.Apply(joint.GetPrim(), tok)
            lim.CreateLowAttr(1.0)
            lim.CreateHighAttr(-1.0)  # low > high: locked
        per_deg = math.pi / 180.0
        for tok, (k, c) in (("rotX", bend), ("rotY", bend), ("rotZ", twist)):
            drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), tok)
            drive.CreateTypeAttr("force")
            drive.CreateStiffnessAttr(float(k) * per_deg)
            drive.CreateDampingAttr(float(c) * per_deg)
            drive.CreateTargetPositionAttr(0.0)
        return joint

    # .................................................. shapes
    def _shapes(self) -> None:
        for s in range(int(self.model.shape_count)):
            if not self._in_world(self.shape_world, s):
                continue
            flags = int(self.shape_flags[s])
            if flags & _SITE:
                self.counts["sites_skipped"] += 1
                continue
            visible, collide = bool(flags & _VISIBLE), bool(flags & _COLLIDE)
            if not (visible or collide):
                continue
            self._shape(s, visible, collide)

    def _shape(self, s: int, visible: bool, collide: bool) -> None:
        from pxr import Gf, UsdGeom, UsdPhysics

        b = int(self.shape_body[s])
        t = int(self.shape_type[s])
        label = self.shape_label[s] if s < len(self.shape_label) else ""
        if b >= 0:
            if b not in self.body_path:
                return
            parent, dynamic = self.body_path[b], b not in self.static_bodies
        else:
            parent, dynamic = f"{ROOT}/Static", False
        path = self.names(parent, label, f"shape_{s}")
        self.shape_paths[s] = path
        xf = np.asarray(self.shape_xf[s], float)
        sc = np.asarray(self.shape_scale[s], float)
        finish = self.finishes.get(s)
        textured = bool(finish is not None and (finish.texture or finish.roughness_texture))

        geom = None
        mesh_approx = None
        if t == _GEO["BOX"]:
            if textured and visible:
                from robosimstudio.core.render.scenery import box_mesh

                points, tris, uvs = box_mesh((0.0, 0.0, 0.0), sc[:3])
                geom = self._mesh_prim(path, points, np.asarray(tris).reshape(-1), uvs=uvs)
                mesh_approx = "boundingCube"
            else:
                geom = UsdGeom.Cube.Define(self.stage, path)
                geom.CreateSizeAttr(2.0)
                UsdGeom.XformCommonAPI(geom.GetPrim())
        elif t == _GEO["SPHERE"]:
            geom = UsdGeom.Sphere.Define(self.stage, path)
            geom.CreateRadiusAttr(float(sc[0]))
        elif t == _GEO["CAPSULE"]:
            geom = UsdGeom.Capsule.Define(self.stage, path)
            geom.CreateRadiusAttr(float(sc[0]))
            geom.CreateHeightAttr(2.0 * float(sc[1]))
            geom.CreateAxisAttr("Z")
        elif t == _GEO["CYLINDER"]:
            geom = UsdGeom.Cylinder.Define(self.stage, path)
            geom.CreateRadiusAttr(float(sc[0]))
            geom.CreateHeightAttr(2.0 * float(sc[1]))
            geom.CreateAxisAttr("Z")
        elif t == _GEO["CONE"]:
            geom = UsdGeom.Cone.Define(self.stage, path)
            geom.CreateRadiusAttr(float(sc[0]))
            geom.CreateHeightAttr(2.0 * float(sc[1]))
            geom.CreateAxisAttr("Z")
        elif t == _GEO["PLANE"]:
            geom = UsdGeom.Plane.Define(self.stage, path)
            geom.CreateAxisAttr("Z")
            geom.CreateWidthAttr(float(sc[0]) if sc[0] > 0 else 100.0)
            geom.CreateLengthAttr(float(sc[1]) if sc[1] > 0 else 100.0)
            if dynamic:
                self.unsupported["plane on a moving body (PhysX: static only)"] += 1
        elif t == _GEO["ELLIPSOID"]:
            geom = UsdGeom.Sphere.Define(self.stage, path)
            geom.CreateRadiusAttr(1.0)
            mesh_approx = "convexHull"  # PhysX refuses non-uniformly scaled spheres; collide as a hull
            self.notes.append(f"ellipsoid {label!r}: collides as convex hull of a scaled sphere")
        elif t in (_GEO["MESH"], _GEO["CONVEX_MESH"]):
            src = self.shape_source[s] if s < len(self.shape_source) else None
            if src is None or getattr(src, "vertices", None) is None:
                self.unsupported["mesh shape without source"] += 1
                return
            verts = np.asarray(src.vertices, np.float32)
            idx = np.asarray(src.indices, np.int32).reshape(-1)
            uvs = getattr(src, "uvs", None)
            geom = self._mesh_prim(path, verts, idx, uvs=uvs, normals=getattr(src, "normals", None))
            if t == _GEO["CONVEX_MESH"]:
                mesh_approx = "convexHull"
            else:
                mesh_approx = self.opts.dynamic_mesh_approximation if dynamic else "none"
            if dynamic and b >= 0 and self._is_grain_container(b):
                # Grains need the real hollow (a hull fills the scoop), and Newton's MPM collider takes triangle meshes,
                # not convex meshes: an SDF triangle mesh is both, PhysX steps it on a moving body.
                mesh_approx = "sdf"
                self.counts["grain_containers_sdf"] += 1
            tex = getattr(src, "texture", None)
            if tex is not None and visible and finish is None and uvs is not None:
                finish = self._finish_for_mesh_texture(src, s)
                textured = finish is not None
        else:
            self.unsupported[f"shape type {t}"] += 1
            return

        g = UsdGeom.Xformable(geom.GetPrim())
        g.ClearXformOpOrder()
        g.AddTranslateOp().Set(Gf.Vec3d(*map(float, xf[:3])))
        g.AddOrientOp().Set(_quat_xyzw_to_gf(xf[3:7]))
        if t == _GEO["BOX"] and not (textured and visible):
            g.AddScaleOp().Set(Gf.Vec3f(*map(float, sc[:3])))
        elif t == _GEO["ELLIPSOID"]:
            g.AddScaleOp().Set(Gf.Vec3f(*map(float, sc[:3])))
        elif t in (_GEO["MESH"], _GEO["CONVEX_MESH"]) and not np.allclose(sc[:3], 1.0):
            g.AddScaleOp().Set(Gf.Vec3f(*map(float, sc[:3])))

        prim = geom.GetPrim()
        if collide:
            UsdPhysics.CollisionAPI.Apply(prim)
            if mesh_approx is not None:
                api = UsdPhysics.MeshCollisionAPI.Apply(prim) if prim.IsA(UsdGeom.Mesh) else None
                if api is not None:
                    api.CreateApproximationAttr(mesh_approx)
                    if mesh_approx == "sdf":
                        from pxr import Sdf

                        prim.AddAppliedSchema("PhysxSDFMeshCollisionAPI")
                        prim.CreateAttribute("physxSDFMeshCollision:sdfResolution", Sdf.ValueTypeNames.Int).Set(
                            int(self.opts.sdf_resolution))
            self._bind_physics_material(prim, s)
            self.counts["colliders"] += 1
        if visible:
            color = tuple(float(v) for v in self.shape_color[s][:3]) if self.shape_color is not None else (0.7, 0.7, 0.7)
            geom.CreateDisplayColorAttr([Gf.Vec3f(*color)])
            if self.shape_opacity is not None and float(self.shape_opacity[s]) < 1.0:
                geom.CreateDisplayOpacityAttr([float(self.shape_opacity[s])])
            from robosimstudio.core.render.finish import finish_for

            if textured and not prim.IsA(UsdGeom.Mesh):
                self.notes.append(f"{label!r}: texture on a non-box primitive dropped (no UVs); colour kept")
                finish = dataclasses.replace(finish, texture="", roughness_texture="")
            self.library.bind(prim, finish if finish is not None else finish_for(color))
            self.counts["visuals"] += 1
        else:
            UsdGeom.Imageable(prim).CreatePurposeAttr(UsdGeom.Tokens.guide)

    def _mesh_prim(self, path, points, indices, *, uvs=None, normals=None):
        from pxr import Sdf, UsdGeom, Vt

        mesh = UsdGeom.Mesh.Define(self.stage, path)
        pts = np.asarray(points, np.float32).reshape(-1, 3)
        idx = np.asarray(indices, np.int32).reshape(-1)
        mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts))
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(idx) // 3, 3, np.int32)))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(idx))
        mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
        lo, hi = pts.min(0), pts.max(0)
        mesh.CreateExtentAttr([tuple(map(float, lo)), tuple(map(float, hi))])
        if normals is not None and len(normals) == len(pts):
            mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(np.asarray(normals, np.float32)))
            mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        if uvs is not None:
            uv = np.asarray(uvs, np.float32).reshape(-1, 2)
            interp = UsdGeom.Tokens.vertex if len(uv) == len(pts) else UsdGeom.Tokens.faceVarying
            if len(uv) in (len(pts), len(idx)):
                pv = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st", Sdf.ValueTypeNames.TexCoord2fArray, interp)
                pv.Set(Vt.Vec2fArray.FromNumpy(uv))
        self.counts["mesh_triangles"] += len(idx) // 3
        return mesh

    def _finish_for_mesh_texture(self, src, s: int):
        from robosimstudio.core.render.finish import finish_for

        tex = src.texture
        if isinstance(tex, (str, Path)):
            file = str(tex)
        else:
            arr = np.asarray(tex)
            if arr.dtype != np.uint8:
                arr = np.clip(arr * (255.0 if arr.max() <= 1.0 else 1.0), 0, 255).astype(np.uint8)
            (self.out / "textures").mkdir(exist_ok=True)
            digest = hashlib.sha1(arr.tobytes()).hexdigest()[:12]
            file = str(self.out / "textures" / f"mesh_{digest}.png")
            if not Path(file).exists():
                import imageio.v3 as iio

                iio.imwrite(file, arr)
        base = finish_for(tuple(float(v) for v in self.shape_color[s][:3]))
        return dataclasses.replace(base, texture=file)

    def _bind_physics_material(self, prim, s: int) -> None:
        from pxr import UsdShade

        mu = float(self._np_cached("shape_material_mu")[s])
        rest = float(self._np_cached("shape_material_restitution")[s])
        binding = UsdShade.MaterialBindingAPI.Apply(prim)
        binding.Bind(self._physics_material(mu, rest), UsdShade.Tokens.weakerThanDescendants, "physics")

    def _physics_material(self, mu: float, rest: float):
        """One shared UsdPhysics material per (friction, restitution)."""
        from pxr import UsdPhysics, UsdShade

        key = (round(mu, 4), round(rest, 4))
        mat = self._phys_mats.get(key)
        if mat is None:
            path = f"{ROOT}/PhysicsMaterials/mat_{len(self._phys_mats)}"
            mat = UsdShade.Material.Define(self.stage, path)
            api = UsdPhysics.MaterialAPI.Apply(mat.GetPrim())
            api.CreateStaticFrictionAttr(mu)
            api.CreateDynamicFrictionAttr(mu)
            api.CreateRestitutionAttr(rest)
            self._phys_mats[key] = mat
        return mat

    def _np_cached(self, name: str):
        cache = self.__dict__.setdefault("_cache", {})
        if name not in cache:
            cache[name] = self._np(name)
        return cache[name]

    # .................................................. deformables
    def _deformables(self) -> None:
        """Each RoboSimStudio deformable as an Isaac 6.2 (omni.physx 110) deformable body.

        * cloth, bags, paper, tape (a surface: the handle's own triangles) -> ``UsdGeom.Mesh`` with
          ``OmniPhysicsDeformableBodyAPI`` + ``OmniPhysicsSurfaceDeformableSimAPI`` + ``CollisionAPI``
          and a surface deformable material (NVIDIA's ``deformableUtils.set_physics_surface_deformable_body``);
        * sponges and soft bodies (the handle's tetrahedra) -> ``UsdGeom.TetMesh`` with
          ``OmniPhysicsVolumeDeformableSimAPI`` and a deformable material (``set_physics_volume_deformable_body``);
        * rope (a SuperDex rod's centerline: cable, cord, band) -> a chain of rigid capsules on cable joints
          (``_rod_chain``), as Newton's own capsule ropes are exported;
        * particle bodies (liquid, dough) stay visual-only snapshots for now; grain heaps are Newton MPM points.

        Rest shape: the particles as built (``model.particle_q``); current shape: the sim's state.
        PhysX simulates deformables on the GPU only, so a stage with any gets GPU dynamics.
        """
        from pxr import Gf, UsdGeom, Vt

        m = self.model
        n = int(getattr(m, "particle_count", 0) or 0)
        if not n:
            return
        try:
            pq = self.sim.pipeline.state_0.particle_q.numpy()
        except Exception:  # noqa: BLE001
            pq = self._np("particle_q")
        rest = self._np("particle_q")
        UsdGeom.Scope.Define(self.stage, f"{ROOT}/Deformables")
        handles = self._deformable_handles()
        specs = self._specs_by_name()
        pq, rest = self._inset_soft_overlaps(pq, rest, handles, specs)
        used = np.zeros(n, bool)
        simulated = 0
        pq = self._deformables_escaped_to_built(handles, specs, pq, rest)
        soft_gaps = self._soft_clearances(handles, specs, pq)
        self._soft_gap_by_path = {}
        for name, h in handles.items():
            parts = np.asarray(getattr(h, "particles", []), np.int64).reshape(-1)
            if not len(parts):
                continue
            spec = specs.get(name)
            kind = self._deformable_kind(h, spec, parts)
            path = self.names(f"{ROOT}/Deformables", name, "deformable")
            if name in soft_gaps:
                self._soft_gap_by_path[path] = self._soft_gap_by_path[f"{path}/simMesh"] = soft_gaps[name]
            ok = False
            if kind == "rope":
                # A rope with particles is a SuperDex centerline (Newton's capsule rope has none and was exported
                # with the bodies): rigid capsules on cable joints, starting where the centerline is now.
                if self.opts.rods == "physical" and self._rod_chain(name, h, spec, parts, pq, rest):
                    used[parts] = True
                    self.counts["rods_as_capsule_chains"] += 1
                else:
                    self.unsupported[f"rope deformable ({type(spec).__name__ if spec else '?'}): visual-only snapshot"] += 1
                continue
            if kind == "particles" and _is_heap(spec):
                ok = self._granular(path, parts, pq, spec)
                kind = "granular"
            elif kind == "volume":
                ok = self._volume_deformable(path, parts, pq, rest, spec)
            elif kind == "surface":
                ok = self._surface_deformable(path, h, parts, pq, rest, spec)
            if ok:
                used[parts] = True
                simulated += 1
                self.counts[f"deformables_{kind}"] += 1
                self.__dict__.setdefault("deformable_paths", {})[name] = (
                    getattr(self, "deformable_sim_paths", {}).get(path, path), parts, kind)
                if kind in ("surface", "volume"):
                    self._filter_undeclared_contacts(path, spec)
            else:
                self.unsupported[f"{kind} deformable ({type(spec).__name__ if spec else '?'}): visual-only snapshot"] += 1
        if simulated:
            prim = self.stage.GetPrimAtPath(f"{ROOT}/PhysicsScene")
            prim.GetAttribute("physxScene:enableGPUDynamics").Set(True)
            from pxr import Sdf

            prim.CreateAttribute("physxScene:broadphaseType", Sdf.ValueTypeNames.Token).Set("GPU")
            # CCD off with deformables: on PhysX's GPU pipeline, swept CCD on rigid bodies breaks deformable contact
            # once there are a few hundred bodies: sheets drop through the table and small parts free-fall
            # (seen: cards falling 0.75 m, a glue stick 11 m). The 960 Hz step keeps small parts on the table.
            prim.GetAttribute("physxScene:enableCCD").Set(False)
            off = 0
            for p in self.stage.Traverse():
                a = p.GetAttribute("physxRigidBody:enableCCD")
                if a and a.Get():
                    a.Set(False)
                    off += 1
            if off:
                self.counts["ccd_off_for_deformables"] = off
                self.counts.pop("ccd_small_bodies", None)
            self.notes.append(
                "deformables are PhysX deformable bodies (GPU dynamics on). Cloth material is converted from "
                "RoboSimStudio's 2D Lamé stiffnesses through the sheet thickness (nu = ka/(ka+2ke), "
                "E = 2 ke (1+nu)/h, density = areal_density/h); behaviour will not match the VBD/SuperDex "
                "original exactly.")
        tris = self._np("tri_indices")
        if not (~used).any():
            return
        if tris is not None and len(tris):
            tris = np.asarray(tris).reshape(-1, 3)
            tris = tris[~used[tris].any(axis=1)]  # the triangles of what was not exported as a body
        used_before_snapshot = used.copy()
        if tris is not None and len(tris):
            mesh = self._mesh_prim(f"{ROOT}/Deformables/surface_snapshot", pq, np.asarray(tris).reshape(-1))
            mesh.CreateDisplayColorAttr([Gf.Vec3f(0.8, 0.8, 0.8)])
            mesh.CreateDoubleSidedAttr(True)
            used[np.asarray(tris).reshape(-1)] = True
        loose = np.where(~used)[0]
        if len(loose):
            pts = UsdGeom.Points.Define(self.stage, f"{ROOT}/Deformables/particles_snapshot")
            pts.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pq[loose].astype(np.float32)))
            r = self._np("particle_radius")
            widths = (2.0 * r[loose]).astype(np.float32) if r is not None and np.ndim(r) else np.full(len(loose), 0.01, np.float32)
            pts.CreateWidthsAttr(Vt.FloatArray.FromNumpy(widths))
        left = int((~used_before_snapshot).sum())
        self.unsupported[f"deformable particles not exported as bodies ({left}): visual-only snapshot"] += 1

    # .................................................. rods
    def _rod_nodes(self, name: str, spec, parts, pq, rest) -> tuple[np.ndarray, bool] | None:
        """The rod's centerline now, in order (a closed rod without its seam particle), and whether it is a loop.
        A centerline that is non-finite, or that left the scene in the settle, is taken as built."""
        closed = bool(getattr(spec, "closed", False))
        idx = np.asarray(parts, np.int64)
        if closed and len(idx) > 3 and np.linalg.norm(rest[idx[-1]] - rest[idx[0]]) < 1e-6:
            idx = idx[:-1]  # the seam: node 0 drawn twice
        nodes, built = np.asarray(pq[idx], np.float64), np.asarray(rest[idx], np.float64)
        if not np.isfinite(nodes).all() or (np.linalg.norm(nodes - built, axis=1).max() > self.ESCAPE_M) \
                or nodes[:, 2].min() < self.surface_z - self.ESCAPE_M:
            if not np.isfinite(built).all():
                return None
            self.counts["rods_reset_to_built"] += 1
            self.notes.append(f"rod {name!r}: its centerline was non-finite or had left the scene in RoboSimStudio's "
                              "settle; exported as built")
            nodes = built
        if len(nodes) < (3 if closed else 2):
            return None
        return nodes, closed

    def _rod_chain(self, name: str, h, spec, parts, pq, rest) -> bool:
        """A SuperDex rod (``RodSpec``: cable, cord, band) as rigid capsules on cable joints.

        * Segments: the rod's own centerline elements, consecutive ones merged into one capsule when there are more
          than ``rod_max_segments``. Each capsule spans its two end nodes (radius = the rod's), its body frame at the
          chord's midpoint with Z along it, frames parallel-transported along the rod so neighbours are not twisted.
        * Start pose: the centerline in the sim's current (settled) state; every joint's frames are taken from that
          pose and its drives target it, so the stage starts at rest in the shape the rod has now.
        * Joints: ``_cable_joint`` between consecutive capsules at their shared node (translations locked, bend and
          twist springs), plus the joint from the last capsule back to the first for a loop (``closed=True``,
          ``band(...)``). Not an articulation, as Newton's ropes are not.
        * Stiffness: SuperDex's own section stiffnesses from ``young_modulus``, ``poisson_ratio`` and ``radius``:
          ``EI = E pi r^4 / 4``, ``GJ = E / 2(1 + nu) * pi r^4 / 2``, over the distance between the two capsules'
          midpoints ``l``: bend ``EI / l``, twist ``GJ / l`` [N m/rad]. Damping is stiffness-proportional, as
          SuperDex's: ``stiffness_damping * k``. Stretch is not modelled (translations locked): ``EA`` is far
          stiffer than anything at rest pulls with.
        * Mass: ``density * pi r^2 * length``, spread over the capsules by their length; friction
          ``sqrt(mu_cable)``, as SuperDex reads it.
        * ``anchors`` weld the end capsule to the world, ``joins`` weld it to the joined body.
        """
        from pxr import Gf, Sdf, UsdGeom, UsdPhysics

        got = self._rod_nodes(name, spec, parts, pq, rest)
        if got is None:
            return False
        nodes, closed = got
        # Determinism (2026-11-16): the material-derived values below (mass, inertia, section and drive stiffnesses,
        # coil parameters) come from the rod as BUILT (the model's particle_q), not from the momentary centerline
        # after the build's whole-scene particle settles, which differs run to run at ~1e-7 m (GPU/threaded
        # reductions) and made mass and drive stiffness differ in every export. A rod's mass and stiffness are its
        # material's; its pose (capsule frames, heights, joint frames, drive targets) stays the settled state.
        _bi = np.asarray(parts, np.int64)
        if closed and len(_bi) > 3 and np.linalg.norm(rest[_bi[-1]] - rest[_bi[0]]) < 1e-6:
            _bi = _bi[:-1]
        built = np.asarray(rest[_bi], np.float64)
        if built.shape != nodes.shape or not np.isfinite(built).all():
            built = nodes
        n_el = len(nodes) if closed else len(nodes) - 1
        k = max(1, min(n_el, int(self.opts.rod_max_segments)))
        picks = np.unique(np.round(np.linspace(0, n_el, k + 1)).astype(int))  # element boundaries, 0 .. n_el
        ends = np.vstack([nodes, nodes[:1]]) if closed else nodes  # node index n_el is node 0 again for a loop
        a, b = ends[picks[:-1]], ends[picks[1:]]
        seg_len = np.linalg.norm(b - a, axis=1)
        if not len(seg_len) or seg_len.min() < 1e-6:
            return False
        tangents = (b - a) / seg_len[:, None]
        ends_b = np.vstack([built, built[:1]]) if closed else built
        seg_len_b = np.linalg.norm(ends_b[picks[1:]] - ends_b[picks[:-1]], axis=1)
        if not len(seg_len_b) or seg_len_b.min() < 1e-6:
            ends_b, seg_len_b = ends, seg_len
        tangents_b = (ends_b[picks[1:]] - ends_b[picks[:-1]]) / seg_len_b[:, None]
        radius = float(getattr(spec, "radius", 0.0) or getattr(h, "tube_radius", 0.0) or 0.0)
        if radius <= 0.0:
            return False
        young = float(getattr(spec, "young_modulus", 5.0e6) or 5.0e6)
        poisson = float(getattr(spec, "poisson_ratio", 0.45) or 0.0)
        density = float(getattr(spec, "density", 350.0) or 350.0)
        zeta = float(getattr(spec, "stiffness_damping", 1.0e-3) or 0.0)
        area, i2 = math.pi * radius ** 2, math.pi * radius ** 4 / 4.0
        ei, gj = young * i2, young / (2.0 * (1.0 + poisson)) * 2.0 * i2
        length = float(getattr(spec, "length", 0.0) or 0.0) or float(seg_len_b.sum())
        # Each capsule's wire: the centerline polyline it spans (= its chord for a straight rod, much longer for a coil).
        wire_len = np.array([float(np.linalg.norm(np.diff(ends_b[picks[i]:picks[i + 1] + 1], axis=0), axis=1).sum())
                             for i in range(len(seg_len))])
        masses = density * area * length * wire_len / wire_len.sum()
        mu = math.sqrt(max(0.0, float(getattr(spec, "mu_cable", 0.25) or 0.25)))
        # Coiled wire (2026-11-15, tri6 019ff5d7 spring_cord). A capsule whose wire winds one or more turns about its
        # chord is a close-coiled helical spring of that wire, not a straight wire: its section stiffnesses are the
        # spring's, from the twin's own E, nu, wire radius r and the coil's mean diameter D and pitch p (both read
        # off the nodes). Per unit length along the coil axis (Timoshenko & Gere; Wahl, Mechanical Springs):
        #   bend   B = 2 p EI GJ / (pi D (EI + GJ))   (the wire is bent by M cos(phi) and twisted by M sin(phi))
        #   twist  C = EI p / (pi D)                  (a torque about the axis bends the wire)
        #   axial  K = G J p / (pi D (D/2)^2) = G d^4 p / (8 D^3)  [N, spring rate x length]
        # A straight wire's EI = 2.6e-5 N m^2 on 019ff5d7 vs B ~ 1e-6 for its coil. The capsule's collider is the
        # coil's envelope (D/2 + r), its mass the wire's, its inertia a helical tube's.
        coils = [self._rod_coil(ends_b[picks[i]:picks[i + 1] + 1], tangents_b[i], radius) for i in range(len(seg_len))]
        g_mod = young / (2.0 * (1.0 + poisson))
        sec_b = np.full(len(seg_len), ei)
        sec_t = np.full(len(seg_len), gj)
        sec_a = np.full(len(seg_len), young * area)
        cap_r = np.full(len(seg_len), radius)
        for i, c in enumerate(coils):
            if c is None:
                continue
            dd, pp = c["D"], c["pitch"]
            sec_b[i] = 2.0 * pp * ei * gj / (math.pi * dd * (ei + gj))
            sec_t[i] = ei * pp / (math.pi * dd)
            sec_a[i] = g_mod * (2.0 * i2) * pp / (math.pi * dd * (0.5 * dd) ** 2)
            cap_r[i] = 0.5 * dd + radius
            self.counts["rod_coil_capsules"] += 1
        if any(c is not None for c in coils):
            cs = [c for c in coils if c is not None]
            self.notes.append(
                f"rod {name!r}: {len(cs)} of {len(coils)} capsules are coiled wire (D {min(c['D'] for c in cs)*1e3:.2f}-"
                f"{max(c['D'] for c in cs)*1e3:.2f} mm, pitch {min(c['pitch'] for c in cs)*1e3:.2f}-"
                f"{max(c['pitch'] for c in cs)*1e3:.2f} mm, {sum(c['turns'] for c in cs):.1f} turns): helical-spring "
                f"bend {sec_b[[i for i, c in enumerate(coils) if c is not None]].min():.3g} N m^2 (straight wire {ei:.3g}), "
                f"axial spring freed")

        def series(sec, pa: int, pb: int) -> float:
            # two half capsules in series: the joint's spring [per rad or per m]
            return 1.0 / (0.5 * float(seg_len_b[pa]) / float(sec[pa]) + 0.5 * float(seg_len_b[pb]) / float(sec[pb]))

        # Frames: Z along each chord, parallel-transported from one capsule to the next.
        quats = [_quat_from_two([0.0, 0.0, 1.0], tangents[0])]
        for i in range(1, len(tangents)):
            quats.append(_quat_mul(_quat_from_two(tangents[i - 1], tangents[i]), quats[-1]))
        mids = 0.5 * (a + b)

        # Rotational inertia floor. PhysX integrates a capsule's spin under its joints' springs over one step; a
        # capsule whose springs' stiffness k [N m/rad] (both its joints') against its own inertia I has
        # k dt^2 / I >> 1 overshoots each step and rings up. A band's capsules are tiny: 5 mg, 0.8 mm radius, a twist
        # inertia of 1.7e-12 kg m^2 against k ~ 4e-4 at 240 Hz is k dt^2 / I ~ 2400, and 326 such bands
        # blew up in their first steps (egoinfinity ce2ee245). Each axis is raised to k dt^2 where it is less
        # (k dt^2 / I <= 1): the rotational counterpart of the armature the roundtrip gives the same joints in MuJoCo.
        # Mass, gravity and contact are untouched, and a rod heavy or soft enough keeps its own inertia.
        # Per axis: the bend axes (X, Y) against the bend springs, the twist axis (Z) against the twist ones.
        n_seg = len(seg_len)
        k_seg = np.zeros((n_seg, 3))
        for pa, pb in [(i, i + 1) for i in range(n_seg - 1)] + ([(n_seg - 1, 0)] if closed and n_seg > 1 else []):
            kb, kt = series(sec_b, pa, pb), series(sec_t, pa, pb)
            k = np.array([kb, kb, kt])
            k_seg[pa] += k
            k_seg[pb] += k
        dt = 1.0 / float(self.physics_hz or 240.0)
        inertia_floor = k_seg * dt * dt

        UsdGeom.Scope.Define(self.stage, f"{ROOT}/Rods")
        rod_path = self.names(f"{ROOT}/Rods", name, "rod")
        rod = UsdGeom.Xform.Define(self.stage, rod_path).GetPrim()
        # For checks that need the chain as a whole (roundtrip makes it an articulation for Newton's importer).
        rod.SetCustomDataByKey("rss:rod_chain", True)
        color = tuple(float(c) for c in (getattr(spec, "color", None) or (0.8, 0.8, 0.8)))[:3]
        from robosimstudio.core.render.finish import finish_for

        finish = getattr(spec, "finish", None) or finish_for(color)
        material = self._physics_material(mu, 0.0)
        merged = len(picks) - 1 < n_el
        seg_paths: list[str] = []
        for i, (x, q, ln, m, rc, lnb) in enumerate(zip(mids, quats, seg_len, masses, cap_r, seg_len_b)):
            path = f"{rod_path}/seg_{i:03d}"
            xf = UsdGeom.Xform.Define(self.stage, path)
            xf.AddTranslateOp().Set(Gf.Vec3d(*map(float, x)))
            xf.AddOrientOp().Set(_quat_xyzw_to_gf(q))
            prim = xf.GetPrim()
            UsdPhysics.RigidBodyAPI.Apply(prim)
            mb = UsdPhysics.MassAPI.Apply(prim)
            mb.CreateMassAttr(float(m))
            mb.CreateCenterOfMassAttr(Gf.Vec3f(0.0, 0.0, 0.0))
            if coils[i] is not None:  # a helical tube: its wire at the coil radius R
                rr = 0.5 * coils[i]["D"]
                ixx = float(m) * (0.5 * rr ** 2 + float(lnb) ** 2 / 12.0)
                inertia = np.array([ixx, ixx, float(m) * rr ** 2])
            else:
                ixx = float(m) * (3.0 * radius ** 2 + float(lnb) ** 2) / 12.0
                inertia = np.array([ixx, ixx, 0.5 * float(m) * radius ** 2])
            if (inertia < inertia_floor[i]).any():
                inertia = np.maximum(inertia, inertia_floor[i])
                self.counts["rod_capsules_inertia_raised"] += 1
            mb.CreateDiagonalInertiaAttr(Gf.Vec3f(*map(float, inertia)))
            prim.AddAppliedSchema("PhysxRigidBodyAPI")
            # A chain of light links on maximal-coordinate joints needs more solver passes than PhysX's default 4.
            prim.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.Int).Set(16)
            if self.opts.max_depenetration_velocity is not None:
                prim.CreateAttribute("physxRigidBody:maxDepenetrationVelocity", Sdf.ValueTypeNames.Float).Set(
                    float(self.opts.max_depenetration_velocity))
            cap = UsdGeom.Capsule.Define(self.stage, f"{path}/collider")
            cap.CreateRadiusAttr(float(rc))
            cap.CreateHeightAttr(float(ln))
            cap.CreateAxisAttr("Z")
            cprim = cap.GetPrim()
            UsdPhysics.CollisionAPI.Apply(cprim)
            cprim.AddAppliedSchema("PhysxCollisionAPI")
            cprim.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(0.0)
            cprim.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(max(2e-3, 2.0 * radius))
            from pxr import UsdShade

            UsdShade.MaterialBindingAPI.Apply(cprim).Bind(material, UsdShade.Tokens.weakerThanDescendants, "physics")
            self.counts["colliders"] += 1
            if merged:
                UsdGeom.Imageable(cprim).CreatePurposeAttr(UsdGeom.Tokens.guide)
            else:
                cap.CreateDisplayColorAttr([Gf.Vec3f(*color)])
                self.library.bind(cprim, finish)
            seg_paths.append(path)
            self.body_poses[path] = [*map(float, x), *map(float, q)]
        if merged:
            # Draw the rod as it is: each centerline element a capsule riding the capsule it was merged into.
            for e in range(n_el):
                i = int(np.searchsorted(picks, e, side="right") - 1)
                p0, p1 = ends[e], ends[e + 1]
                ln = float(np.linalg.norm(p1 - p0))
                if ln < 1e-9:
                    continue
                inv = _quat_conj(quats[i])
                vis = UsdGeom.Capsule.Define(self.stage, f"{seg_paths[i]}/element_{e:03d}")
                vis.CreateRadiusAttr(radius)
                vis.CreateHeightAttr(ln)
                vis.CreateAxisAttr("Z")
                g = UsdGeom.Xformable(vis.GetPrim())
                g.AddTranslateOp().Set(Gf.Vec3d(*map(float, _quat_rotate(inv, 0.5 * (p0 + p1) - mids[i]))))
                g.AddOrientOp().Set(_quat_xyzw_to_gf(_quat_mul(inv, _quat_from_two([0.0, 0.0, 1.0], p1 - p0))))
                vis.CreateDisplayColorAttr([Gf.Vec3f(*color)])
                self.library.bind(vis.GetPrim(), finish)
            self.counts["rod_elements_merged"] += n_el - len(seg_paths)

        def joint_frames(pa: int, pb: int, node) -> tuple[np.ndarray, np.ndarray]:
            inv = _quat_conj(quats[pa])
            xp = np.r_[_quat_rotate(inv, node - mids[pa]), _quat_mul(inv, quats[pb])]
            xc = np.r_[_quat_rotate(_quat_conj(quats[pb]), node - mids[pb]), [0.0, 0.0, 0.0, 1.0]]
            return xp, xc

        pairs = [(i, i + 1) for i in range(len(seg_paths) - 1)]
        if closed:
            pairs.append((len(seg_paths) - 1, 0))
        # Pre-strain (2026-11-14): an entity whose SuperDex actor is built at a ``stress_free`` shape other than its
        # start nodes (a band, ElasticLoopSpec: rest_scale) starts under axial strain. Each capsule keeps its natural
        # length (the summed stress-free element lengths), and each joint between capsules frees its along-rod
        # translation as a spring: k = EA / natural span, target = natural span - span now, so at the start pose it
        # pulls with EA * strain, SuperDex's axial force. Rods without ``stress_free`` keep locked translations.
        nat = self._rod_natural_lengths(self._entity_of(name), spec, nodes, closed, picks)
        gains = []
        for pa, pb in pairs:
            bend, twist = series(sec_b, pa, pb), series(sec_t, pa, pb)
            xp, xc = joint_frames(pa, pb, a[pb])
            stretch = None
            if nat is None and (coils[pa] is not None or coils[pb] is not None):
                k_ax = series(sec_a, pa, pb)  # the coil's spring, at rest in its start shape
                stretch = (k_ax, zeta * k_ax, 0.0)
                self.counts["rod_coil_axial_joints"] += 1
            elif nat is not None:
                now, free = nat[0][pa] + nat[0][pb], nat[1][pa] + nat[1][pb]  # polyline lengths, two half capsules
                k_ax = young * area / (0.5 * free)
                stretch = (k_ax, zeta * k_ax, -0.5 * (now - free))
                self.counts["rod_prestrained_joints"] += 1
            joint = self._cable_joint(f"{rod_path}/joint_{pa:03d}_{pb:03d}", seg_paths[pa], seg_paths[pb], xp, xc,
                                      bend=(bend, zeta * bend), twist=(twist, zeta * twist), stretch=stretch)
            if closed and pb == 0:
                joint.GetPrim().SetCustomDataByKey("rss:rod_loop", True)  # closes the cycle
            gains.append((bend, twist))
            self.counts["rod_joints"] += 1
        if closed:
            self.counts["rod_loops_closed"] += 1
        # Contacts within the rod: neighbours are jointed (PhysX skips jointed pairs). The rest are filtered too
        # unless the rod touches itself in RoboSimStudio, where only capsules two apart are (they overlap at a bend).
        n = len(seg_paths)
        self_contact = bool(getattr(spec, "self_contact", False))
        sim_req = getattr(spec, "sim", None)
        if sim_req is not None and hasattr(sim_req, "self_contact"):
            self_contact = bool(sim_req.self_contact)
        threaded = self._rod_threaded(a, b)
        for i, paths in self._rod_in_statics(a, b, radius).items():
            threaded.setdefault(i, []).extend(paths)
            self.counts["rod_static_overlaps_filtered"] += len(paths)
        for i in range(n):
            others = []
            for j in range(n):
                gap = abs(i - j) if not closed else min(abs(i - j), n - abs(i - j))
                if j != i and gap > 1 and (not self_contact or gap <= 2):
                    others.append(Sdf.Path(seg_paths[j]))
            others += [Sdf.Path(p) for p in threaded.get(i, ())]
            self.counts["rod_threaded_pairs_filtered"] += len(threaded.get(i, ()))
            if others:
                UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(seg_paths[i])).CreateFilteredPairsRel().SetTargets(others)
        if closed:
            self._band_descriptor(name, spec, rod_path, seg_paths, ends, picks, mids, quats, nat, built_ends=ends_b)
        self._rod_ties(name, spec, rod_path, seg_paths, mids, quats)
        self.__dict__.setdefault("_rod_capsules", []).append((rod_path, list(seg_paths), a.copy(), b.copy(), radius))
        if getattr(h, "_pins", None):
            self.notes.append(f"rod {name!r} was held by a hand when exported; exported free")
        self.__dict__.setdefault("rope_bodies", set()).update(seg_paths)
        self.counts["rod_bodies"] += n
        self.__dict__.setdefault("rods", {})[name] = {
            "path": rod_path, "closed": closed, "centerline_elements": n_el, "capsules": n, "radius_m": radius,
            "mass_kg": round(float(masses.sum()), 8), "bend_ke_nm_per_rad": [round(min(g[0] for g in gains), 9),
            round(max(g[0] for g in gains), 9)] if gains else [], "twist_ke_nm_per_rad": [round(min(g[1] for g in gains), 9),
            round(max(g[1] for g in gains), 9)] if gains else [], "friction": round(mu, 4),
            "inertia_floor_kg_m2": round(float(inertia_floor.max()), 15) if n_seg else 0.0}
        return True

    ROD_OVERLAP_FRACTION = 0.5
    """Two rods whose capsules overlap deeper than this x the thinner one's radius at export are filtered."""
    ROD_STATIC_DEPTH_M = 5e-3
    """How deep inside a static box a rod's centerline must run before the capsule is filtered against it (_rod_in_statics)."""

    def _uncap_near_deformables(self) -> None:
        """Drop the depenetration cap where rigid bodies must push on deformables (see ``ExportOptions.soft_uncap``).

        The cap exists for rigid piles that start with sub-millimetre overlaps; it also caps every rigid<->deformable
        contact (PhysX treats them as depenetration of the rigid side), so capped wallets/cards/fingers pass through
        bags, sleeves, pouches and film. Stages without deformables keep it everywhere."""
        mode, margin = self.opts.soft_uncap, float(self.opts.soft_uncap_margin)
        if mode == "off" or self.opts.max_depenetration_velocity is None:
            return
        from pxr import Usd, UsdGeom, UsdPhysics

        def applied(p) -> set:
            # usd-core has no OmniPhysics schemas registered, so GetAppliedSchemas() leaves them out: read the
            # authored apiSchemas list itself (as _surface_deformable wrote it, by name)
            ops = p.GetMetadata("apiSchemas")
            if not ops:
                return set()
            return set(ops.explicitItems) | set(ops.prependedItems) | set(ops.appendedItems) | set(ops.addedItems)

        soft = [p for p in self.stage.Traverse() if "OmniPhysicsDeformableBodyAPI" in applied(p)]
        if not soft:
            return
        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide,
                                                           UsdGeom.Tokens.proxy, UsdGeom.Tokens.render])
        boxes = [cache.ComputeWorldBound(p).ComputeAlignedRange() for p in soft]
        attr = "physxRigidBody:maxDepenetrationVelocity"

        def near(prim) -> bool:
            r = cache.ComputeWorldBound(prim).ComputeAlignedRange()
            return any(all(r.GetMin()[i] - margin <= b.GetMax()[i] and b.GetMin()[i] <= r.GetMax()[i] + margin
                           for i in range(3)) for b in boxes if not b.IsEmpty())

        # Light bodies (< soft_uncap_min_mass) keep a cap only where they lie in a PILE: a cluster of at least
        # soft_pile_min light bodies in mutual contact (world bounds within 1 mm) -- 8be6936c's clasps were pushed
        # 37-48 mm at rest uncapped. A light body outside such a pile (a card, a tag beside its sleeve) is uncapped
        # like the heavy ones: capped, it falls through film or ends on one side of a sleeve (36c262).
        def light(prim) -> bool:
            ma = prim.GetAttribute("physics:mass")
            return bool(ma and ma.Get() is not None and 0 < float(ma.Get()) < float(self.opts.soft_uncap_min_mass))

        bodies = [p for p in self.stage.Traverse() if p.HasAPI(UsdPhysics.RigidBodyAPI) and p.GetAttribute(attr)]
        lights = [p for p in bodies if light(p)]
        rng = [cache.ComputeWorldBound(p).ComputeAlignedRange() for p in lights]
        tol = 1e-3
        parent = list(range(len(lights)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for i in range(len(lights)):
            for j in range(i + 1, len(lights)):
                a, b = rng[i], rng[j]
                if not a.IsEmpty() and not b.IsEmpty() and all(
                        a.GetMin()[k] - tol <= b.GetMax()[k] and b.GetMin()[k] <= a.GetMax()[k] + tol for k in range(3)):
                    parent[find(i)] = find(j)
        size = Counter(find(i) for i in range(len(lights)))
        in_pile = {str(lights[i].GetPath()) for i in range(len(lights)) if size[find(i)] >= int(self.opts.soft_pile_min)}
        self.counts["light_bodies"] = len(lights)
        self.counts["light_bodies_in_piles"] = len(in_pile)
        self.counts["largest_light_cluster"] = max(size.values(), default=0)
        for prim in bodies:
            if light(prim) and str(prim.GetPath()) in in_pile:
                if self.opts.soft_light_cap is not None:
                    prim.GetAttribute(attr).Set(float(self.opts.soft_light_cap))
                    self.counts["depenetration_light_bodies_recapped"] += 1
                else:
                    self.counts["depenetration_kept_light_bodies"] += 1
                continue
            if mode == "all" or str(prim.GetPath()).startswith(f"{ROOT}/Robots/") or near(prim):
                if self.opts.soft_cap is not None:
                    prim.GetAttribute(attr).Set(float(self.opts.soft_cap))
                else:
                    prim.RemoveProperty(attr)
                self.counts["depenetration_uncapped_for_deformables"] += 1

    def _filter_interpenetrating_rods(self) -> None:
        """Rods that pass through each other in RoboSimStudio's state do not collide in the stage.

        SuperDex let some rods settle into one another (a pile of 0.8 mm bands: 184 of 326 lay with capsule axes
        crossing, egoinfinity ce2ee245). Started that way, PhysX pushes every such pair apart at once, and a pile
        of milligram capsules on spring joints does not survive it. A pair of rods with any capsule pair overlapping
        deeper than ``ROD_OVERLAP_FRACTION`` x the thinner radius is filtered (every capsule of one against every
        capsule of the other: they keep passing through each other, as they did in RoboSimStudio); rods merely
        resting on each other keep colliding."""
        from pxr import Sdf, UsdPhysics
        from scipy.spatial import cKDTree

        rods = getattr(self, "_rod_capsules", [])
        if len(rods) < 2:
            return
        owner, a, b, r = [], [], [], []
        for k, (_, _, ra, rb, rad) in enumerate(rods):
            owner += [k] * len(ra)
            a.append(ra)
            b.append(rb)
            r += [rad] * len(ra)
        owner, a, b, r = np.asarray(owner), np.vstack(a), np.vstack(b), np.asarray(r)
        reach = float(np.linalg.norm(b - a, axis=1).max() + 2.0 * r.max())
        pairs: set[tuple[int, int]] = set()
        for i, j in cKDTree(0.5 * (a + b)).query_pairs(reach):
            ki, kj = int(owner[i]), int(owner[j])
            if ki == kj or (min(ki, kj), max(ki, kj)) in pairs:
                continue
            depth = r[i] + r[j] - _segment_distance(a[i], b[i], a[j], b[j])
            if depth > self.ROD_OVERLAP_FRACTION * min(r[i], r[j]):
                pairs.add((min(ki, kj), max(ki, kj)))
        if not pairs:
            return
        extra: dict[str, list] = {}
        for ki, kj in sorted(pairs):
            for x, others in ((ki, kj), (kj, ki)):
                for seg in rods[x][1]:
                    extra.setdefault(seg, []).extend(Sdf.Path(o) for o in rods[others][1])
        for seg, others in extra.items():
            rel = UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(seg)).CreateFilteredPairsRel()
            rel.SetTargets(list(rel.GetTargets()) + others)
        self.counts["rod_pairs_interpenetrating_filtered"] = len(pairs)
        self.notes.append(f"{len(pairs)} pairs of rods lay through each other in RoboSimStudio's state "
                          f"({len({k for p in pairs for k in p})} rods); they are filtered against each other")

    def _hull_planes(self, body: int) -> list[np.ndarray]:
        """The collision hulls PhysX gives a moving body's mesh and box shapes, as ``[n, 4]`` half-spaces
        ``(normal, offset)`` in the body frame (inside: ``n . p + d <= 0``)."""
        cache = self.__dict__.setdefault("_hull_cache", {})
        if body in cache:
            return cache[body]
        from scipy.spatial import ConvexHull

        out = []
        for s in np.flatnonzero(self.shape_body == body):
            t, flags = int(self.shape_type[s]), int(self.shape_flags[s])
            if not flags & _COLLIDE or flags & _SITE:
                continue
            sc = np.asarray(self.shape_scale[s], float)[:3]
            if t == _GEO["BOX"]:
                pts = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * sc
            elif t in (_GEO["MESH"], _GEO["CONVEX_MESH"]):
                src = self.shape_source[s] if s < len(self.shape_source) else None
                if src is None or getattr(src, "vertices", None) is None:
                    continue
                pts = np.asarray(src.vertices, float).reshape(-1, 3) * sc
            else:
                continue  # analytic shapes collide as themselves: an overlap with one is a real one
            xf = np.asarray(self.shape_xf[s], float)
            pts = np.array([xf[:3] + _quat_rotate(xf[3:7], v) for v in pts])
            try:
                out.append(ConvexHull(pts).equations)
            except Exception:  # noqa: BLE001 - flat or degenerate: nothing to be inside of
                continue
        cache[body] = out
        return out

    def _entity_of(self, name: str):
        """The scene entity behind a spec name (``self.sim[name].entity``), or None."""
        try:
            return self.sim[name].entity
        except Exception:  # noqa: BLE001
            return None

    @staticmethod
    def _rod_coil(pts: np.ndarray, axis: np.ndarray, wire_r: float = 0.0) -> dict | None:
        """The coil a capsule's centerline nodes ``pts`` wind about its chord direction ``axis``, if any.

        The nodes projected on the plane across the coil axis go round a circle when the wire is coiled: its centre and
        mean diameter D (circle fit), the turns (unwrapped angle / 2 pi) and the pitch (rise along the axis / turns).
        A coil whose pitch is under the wire's diameter (x0.9) is wire wound flat or on itself, not a spring: None. Otherwise None unless it winds >= 1 turn on a near-circle (radius spread < 25%) with wire >= 1.5x chord.
        """
        pts = np.asarray(pts, float)
        if len(pts) < 8:
            return None
        chord = float(np.linalg.norm(pts[-1] - pts[0]))
        wire = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        if chord <= 0.0 or wire < 1.5 * chord:
            return None
        # the coil axis: a helix's curvature vectors (tangent differences) all lie across its axis, so the axis is
        # their least-spread direction; oriented along the chord. (The chord itself tilts off the axis by up to 2R
        # over a part turn.)
        tan = np.diff(pts, axis=0)
        tan = tan / np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-12)
        kap = np.diff(tan, axis=0)
        if len(kap) < 3 or float(np.linalg.norm(kap, axis=1).mean()) < 1e-9:
            return None
        t = np.linalg.svd(kap - 0.0, full_matrices=False)[2][-1]
        if float(np.dot(t, axis)) < 0.0:
            t = -t
        e1 = np.cross(t, [1.0, 0.0, 0.0] if abs(t[0]) < 0.9 else [0.0, 1.0, 0.0])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(t, e1)
        q = np.stack([(pts - pts[0]) @ e1, (pts - pts[0]) @ e2], axis=1)
        # circle fit (algebraic, Kasa): x^2 + y^2 = 2 a x + 2 b y + c
        A = np.c_[2.0 * q, np.ones(len(q))]
        sol, *_ = np.linalg.lstsq(A, (q ** 2).sum(1), rcond=None)
        c = sol[:2]
        rad = np.linalg.norm(q - c, axis=1)
        R = float(rad.mean())
        if R <= 0.0 or float(rad.std()) > 0.25 * R:
            return None
        ang = np.unwrap(np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]))
        turns = abs(float(ang[-1] - ang[0])) / (2.0 * math.pi)
        if turns < 1.0:
            return None
        rise = abs(float(np.dot(pts[-1] - pts[0], t)))
        if rise / turns < 1.8 * wire_r:  # turns lying flat or on top of each other (a wound cable): no spring
            return None
        return {"D": 2.0 * R, "turns": turns, "pitch": rise / turns}

    def _rod_natural_lengths(self, ent, spec, nodes: np.ndarray, closed: bool, picks: np.ndarray):
        """(polyline length now, stress-free length) of each capsule, or None when the rod is built unstrained.

        The stress-free shape is the one the entity builds its SuperDex actor at (``host_actor().params
        ["stress_free"]``, one point per node, a loop without its seam). None unless its element lengths differ
        from the spec's start nodes' by more than 1e-6 relative (RodSpec.stress_free keeps the legs, so a library
        rod never qualifies; a pre-stretched band such as ElasticLoopSpec does): every other rod is exported
        exactly as before."""
        try:
            free = (ent.host_actor().params or {}).get("stress_free")
        except Exception:
            return None
        if free is None:
            return None
        free = np.asarray(free, float).reshape(-1, 3)
        if len(free) != len(nodes):
            self.notes.append(f"rod stress_free: {len(free)} points for {len(nodes)} nodes; exported unstrained")
            return None
        def elems(p):
            q = np.vstack([p, p[:1]]) if closed else p
            return np.linalg.norm(np.diff(q, axis=0), axis=1)
        start = np.asarray(getattr(spec, "nodes", None) or (), float).reshape(-1, 3)
        if len(start) == len(free) + 1 and closed:
            start = start[:-1]
        if len(start) != len(free):
            return None
        e_start, e_free = elems(start), elems(free)
        if np.all(np.abs(e_start - e_free) <= 1e-6 * np.maximum(e_free, 1e-9)):
            return None
        e_now = elems(np.asarray(nodes, float))
        cap = lambda e: np.array([e[i:j].sum() for i, j in zip(picks[:-1], picks[1:])])
        return cap(e_now), cap(e_free)

    def _band_descriptor(self, name, spec, rod_path, seg_paths, ends, picks, mids, quats, nat, built_ends=None) -> None:
        """A closed loop (a rubber band, an O-ring; pre-strained or not) as a measured ``band`` mechanism: its state
        (bound / loose) is no joint but a reading -- the loop round every leaf of the thing it binds, and stretched
        -- that the twin computes in its measurements adapter (8b05e381 band_state: robosimstudio_materials.rod.band
        ``encircles`` per leaf, strain = length / (spec.length * rest_scale) - 1). The descriptor gives an
        evaluator what it needs from the stage: the loop's nodes in order, each fixed in the capsule that carries it
        (capsules are rigid; the loop stretches at the joints), and the natural length. Nothing is driven."""
        n_el = len(ends) - 1
        nodes = []
        for e in range(n_el):
            i = int(np.searchsorted(picks, e, side="right") - 1)
            loc = _quat_rotate(_quat_conj(quats[i]), ends[e] - mids[i])
            nodes.append([seg_paths[i], [round(float(v), 7) for v in loc]])
        rs = float(getattr(spec, "rest_scale", 1.0) or 1.0)
        length = float(np.linalg.norm(np.diff(ends, axis=0), axis=1).sum())
        # unstrained as built: free = the built loop's length (not the settled one: determinism, 2026-11-16)
        free = float(np.sum(nat[1])) if nat is not None else (
            float(np.linalg.norm(np.diff(built_ends, axis=0), axis=1).sum()) if built_ends is not None else length)
        natural = float(spec.length) * rs if getattr(spec, "length", None) else free
        descriptor = {
            "schema": "rss-mechanism/1", "name": name, "type": "band",
            # rss-mechanism/1 consumers (isaac_check mech_rel, mech_runtime) read bodies as a PAIR: the loop's first
            # and last capsule; every capsule is in params.segments (loop order)
            "bodies": [seg_paths[0], seg_paths[-1]],
            "initial_state": "loose", "states": {"bound": {"joints": []}, "loose": {"joints": []}},
            "break": {"force": None, "torque": None, "from_state": None, "to_state": None}, "triggers": {},
            "params": {
                "mode": "measured", "closed": True, "segments": list(seg_paths), "nodes": nodes, "natural_length_m": natural,
                "rest_scale": rs, "polyline_free_length_m": free,
                "prestrained": nat is not None,
                "length_at_export_m": length, "strain_at_export": length / natural - 1.0,
                "bound": {"enclosed_fraction_min": 0.999, "strain_min": 0.003,
                          "rule": "bound iff the loop encircles (robosimstudio_materials.rod.band.encircles, |turns| "
                                  ">= 0.5, half the turn within the span) every leaf of the bound object -- each "
                                  "connected component of its sheet mesh, axis its principal direction, span its "
                                  "extent -- and strain = loop length / natural_length_m - 1 >= strain_min",
                          "source": "twin measurements.band_metrics (egoinfinity 8b05e381)"},
                "note": "measured only: no joints, nothing for the mechanism runtime to drive"}}
        self.stage.GetPrimAtPath(rod_path).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.__dict__.setdefault("mechanism_descriptors", []).append(descriptor)
        self.counts["band_descriptors"] += 1

    def _rod_threaded(self, a: np.ndarray, b: np.ndarray) -> dict[int, list[str]]:
        """Capsule -> moving bodies it is threaded through: a cord through a tag's hole, a band round a handle.

        PhysX collides a moving mesh as its convex hull, which fills the hole; a capsule whose centerline passes
        through that hull (some of it inside, some outside) starts interpenetrating it and is shoved out (a cord
        through a hang tag moved 2.4 cm in Isaac, 7.6 cm in the roundtrip). Such pairs are filtered: the rod passes
        through the body, as it does through the hole. A capsule wholly inside a hull (a cable lying in a tray) is
        left colliding: filtering it would drop it through the tray's floor."""
        out: dict[int, list[str]] = {}
        lo, hi = np.minimum(a, b).min(0), np.maximum(a, b).max(0)
        samples = np.linspace(0.0, 1.0, 7)
        for body, path in self.body_path.items():
            if body in self.static_bodies or body not in self._moving_body_set():
                continue
            q = np.asarray(self.body_q[body], float)
            if np.linalg.norm(q[:3] - 0.5 * (lo + hi)) > 0.5 + 0.5 * float(np.linalg.norm(hi - lo)):
                continue  # far away
            planes = self._hull_planes(body)
            if not planes:
                continue
            inv = _quat_conj(q[3:7])
            for i in range(len(a)):
                pts = np.array([_quat_rotate(inv, a[i] + t * (b[i] - a[i]) - q[:3]) for t in samples])
                inside = np.zeros(len(pts), bool)
                for eq in planes:
                    inside |= (pts @ eq[:, :3].T + eq[:, 3]).max(axis=1) < 0.0
                if inside.any() and not inside.all():
                    if self._solid_contains(body, pts[inside]).all():
                        # every hull-overlapping sample is in the body's real solid: no hole is filled here, the
                        # rod presses on the body (a band wrapped round a card stack) and keeps colliding
                        self.counts["rod_solid_overlap_pairs_kept"] += 1
                        continue
                    out.setdefault(i, []).append(path)
        return out

    def _solid_contains(self, body: int, pts: np.ndarray) -> np.ndarray:
        """Which body-frame points lie in the body's real solid (its box and mesh shapes as authored, not their
        convex hulls), by box test and mesh winding number (> 0.5). Tells a rod pressing into a body from one
        passing through a hole that PhysX's hull fills (f7e 2026-11-14: the threaded filter dropped all 28
        band-card contacts of a banded card stack -- boxes have no hole -- and the band then held nothing)."""
        pts = np.asarray(pts, float).reshape(-1, 3)
        hit = np.zeros(len(pts), bool)
        for s in np.flatnonzero(self.shape_body == body):
            t, flags = int(self.shape_type[s]), int(self.shape_flags[s])
            if not flags & _COLLIDE or flags & _SITE:
                continue
            sc = np.asarray(self.shape_scale[s], float)[:3]
            xf = np.asarray(self.shape_xf[s], float)
            loc = np.array([_quat_rotate(_quat_conj(xf[3:7]), p - xf[:3]) for p in pts])
            if t == _GEO["BOX"]:
                hit |= (np.abs(loc) <= sc).all(axis=1)
            elif t in (_GEO["MESH"], _GEO["CONVEX_MESH"]):
                src = self.shape_source[s] if s < len(self.shape_source) else None
                if src is None or getattr(src, "vertices", None) is None or getattr(src, "indices", None) is None:
                    continue
                v = np.asarray(src.vertices, float).reshape(-1, 3) * sc
                tri = v[np.asarray(src.indices, np.int64).reshape(-1, 3)]
                for k, p in enumerate(loc):
                    if hit[k]:
                        continue
                    r = tri - p
                    n = np.linalg.norm(r, axis=2)
                    num = np.einsum("ij,ij->i", r[:, 0], np.cross(r[:, 1], r[:, 2]))
                    den = (n[:, 0] * n[:, 1] * n[:, 2] + np.einsum("ij,ij->i", r[:, 0], r[:, 1]) * n[:, 2]
                           + np.einsum("ij,ij->i", r[:, 1], r[:, 2]) * n[:, 0]
                           + np.einsum("ij,ij->i", r[:, 2], r[:, 0]) * n[:, 1])
                    hit[k] = abs(np.arctan2(num, den).sum() / (2.0 * np.pi)) > 0.5
            # analytic shapes have no hole: _rod_threaded never tests them
        return hit

    def _rod_in_statics(self, a: np.ndarray, b: np.ndarray, radius: float = 0.0) -> dict[int, list[str]]:
        """Capsule -> static box colliders its centerline runs inside: a route authored through a fixture.

        A static box is solid in PhysX, and a capsule started inside one is pushed out at once: holoassist z140's
        ``rack_cable`` is authored 22 cm down through ``equipment_case``'s solid body, which RoboSimStudio's rod
        tolerates, and in Isaac the cable was shoved out and fell 1.28 m. Such a capsule is filtered against that
        box, so it rests where RoboSimStudio had it, as :meth:`_rod_threaded` does for a moving body's hull. Only
        static *boxes*: a static mesh is a triangle surface in PhysX with nothing inside to push. Only *deep* runs:
        a centerline sample counts when it is more than ``max(3 radius, ROD_STATIC_DEPTH_M)`` inside the box, so a
        cable resting on a bench, or settled a little into it, keeps colliding with it (filtered, it would fall
        through)."""
        out: dict[int, list[str]] = {}
        if not len(a):
            return out
        lo, hi = np.minimum(a, b).min(0), np.maximum(a, b).max(0)
        samples = np.linspace(0.0, 1.0, 7)
        static = getattr(self, "static_bodies", set())
        deep = max(3.0 * float(radius), self.ROD_STATIC_DEPTH_M)
        for s, path in self.shape_paths.items():
            body = int(self.shape_body[s])
            if body >= 0 and body not in static:
                continue
            t, flags = int(self.shape_type[s]), int(self.shape_flags[s])
            if t != _GEO["BOX"] or not flags & _COLLIDE or flags & _SITE:
                continue
            half = np.asarray(self.shape_scale[s], float)[:3]
            xf = np.asarray(self.shape_xf[s], float)
            if body >= 0:
                q = np.asarray(self.body_q[body], float)
                pos, rot = q[:3] + _quat_rotate(q[3:7], xf[:3]), _quat_mul(q[3:7], xf[3:7])
            else:
                pos, rot = xf[:3], xf[3:7]
            if np.any(pos + np.linalg.norm(half) < lo) or np.any(pos - np.linalg.norm(half) > hi):
                continue  # nowhere near the rod
            inv = _quat_conj(rot)
            for i in range(len(a)):
                pts = np.array([_quat_rotate(inv, a[i] + u * (b[i] - a[i]) - pos) for u in samples])
                if ((half - np.abs(pts)).min(axis=1) > deep).any():
                    out.setdefault(i, []).append(path)
        return out

    def _moving_body_set(self) -> set[int]:
        """Bodies exported as moving rigid bodies."""
        if not hasattr(self, "_moving_bodies"):
            self._moving_bodies = {b for b, p in self.body_path.items() if p in self.body_poses}
        return self._moving_bodies

    def _rod_ties(self, name: str, spec, rod_path: str, seg_paths, mids, quats) -> None:
        """``anchors`` (an end clamped where it is) and ``joins`` (an end moulded into a body) as fixed joints on
        the end capsule. Marked ``rss:rod_loop``: they tie the chain to something outside it."""
        from pxr import Gf, Sdf, UsdPhysics

        def weld(end: str, body_path: str | None, label: str) -> None:
            i = 0 if end == "start" else len(seg_paths) - 1
            joint = UsdPhysics.FixedJoint.Define(self.stage, f"{rod_path}/{label}_{end}")
            pose = np.r_[mids[i], quats[i]]
            if body_path is not None:
                bq = np.asarray(self.body_q[self._path_body[body_path]], float)
                inv = _quat_conj(bq[3:7])
                pose = np.r_[_quat_rotate(inv, mids[i] - bq[:3]), _quat_mul(inv, quats[i])]
                joint.CreateBody0Rel().SetTargets([Sdf.Path(body_path)])
            joint.CreateLocalPos0Attr(Gf.Vec3f(*map(float, pose[:3])))
            joint.CreateLocalRot0Attr(_quat_xyzw_to_gf(pose[3:7]))
            joint.CreateBody1Rel().SetTargets([Sdf.Path(seg_paths[i])])
            joint.CreateLocalPos1Attr(Gf.Vec3f(0.0, 0.0, 0.0))
            joint.CreateLocalRot1Attr(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
            joint.GetPrim().SetCustomDataByKey("rss:rod_loop", True)
            self.counts["rod_joints"] += 1

        for end in getattr(spec, "anchors", ()) or ():
            if end in ("start", "end"):
                weld(end, None, "anchor")
                self.counts["rod_ends_anchored"] += 1
        for end, other, _length in getattr(spec, "joins", ()) or ():
            if end not in ("start", "end"):
                continue
            self.__dict__.setdefault("_path_body", {p: b for b, p in self.body_path.items()})
            body = next((b for b, lab in enumerate(self.body_label) if str(lab).rsplit("/", 1)[-1] == other
                         and b in self.body_path), None)
            if body is None:
                self.unsupported[f"rod {name!r} joined to {other!r}: body not found, end left free"] += 1
                continue
            # A static body has no rigid body to joint to: the end is welded to the world where it is.
            weld(end, None if body in self.static_bodies else self.body_path[body], "join")
            self.counts["rod_ends_joined"] += 1

    # helpers for _deformables
    def _filter_undeclared_contacts(self, path: str, spec) -> None:
        """A deformable whose declared contacts leave out ``objects`` does not touch free objects in RoboSimStudio
        (a sack under a pile of cases passes through them), so it must not in PhysX either: there it would start
        interpenetrating them and throw them. Filter the pair for every free object not named in its contacts."""
        rules = getattr(getattr(spec, "sim", None), "contacts", ()) or ()
        if not rules or any(r.with_ == "objects" for r in rules):
            return
        named = {r.with_ for r in rules}
        from pxr import Sdf, UsdPhysics

        targets = [Sdf.Path(p) for b, p in sorted(self.body_path.items())
                   if b not in self.static_bodies and p.startswith(f"{ROOT}/Objects/")
                   and p.rsplit("/", 1)[-1] not in named
                   and str(self.body_label[b] if b < len(self.body_label) else "").rsplit("/", 1)[-1] not in named]
        if targets:
            UsdPhysics.FilteredPairsAPI.Apply(self.stage.GetPrimAtPath(path)).CreateFilteredPairsRel().SetTargets(targets)
            self.counts["deformable_object_pairs_filtered"] += len(targets)

    def _deformable_handles(self) -> dict:
        if getattr(self, "_physics_handles", None) is not None:
            return self._physics_handles
        for owner in (getattr(self.sim, "scene", None), self.sim):
            h = getattr(getattr(owner, "handles", None), "deformables", None)
            if isinstance(h, dict):
                self._physics_handles = {n: self._physics_handle(n, v) for n, v in h.items()}
                return self._physics_handles
        return {}

    def _physics_handle(self, name: str, h):
        """The handle a deformable is exported from: its simulation mesh (fx7c, dev 2026-11-14).

        A twin may restyle a film's display handle for its own renderer -- 019fd5ca's clear sleeves drop the
        handle's triangles and draw seam strips from a ``surface`` callable (film_visual.apply_clear_film_skin) --
        while the entity, the model and SuperDex keep every shell triangle. Read off that handle, such a bag was a
        "particles" body and exported visual-only. A sheet-like entity (it has triangles in the model) whose
        handle carries none is read again from the model (``entity.handle``, the reader that built the handle),
        so the export gets the bag's own shell, as it does for every other bag. The twin's handle is not touched.
        """
        tri = getattr(h, "triangles", None)
        if tri is not None and np.asarray(tri).size:
            return h
        if float(getattr(h, "tube_radius", 0.0) or 0.0) > 0:
            return h
        try:
            ent = self.sim[name].entity
            remake = getattr(ent, "handle", None)
            ph = remake(self.model) if remake is not None else None
        except Exception:  # noqa: BLE001
            return h
        if ph is None or not np.asarray(getattr(ph, "triangles", [])).size:
            return h
        if not np.array_equal(np.sort(np.asarray(ph.particles).reshape(-1)), np.sort(np.asarray(h.particles).reshape(-1))):
            return h
        ph.sets = dict(getattr(h, "sets", {}) or ph.sets)
        self.counts["deformables_display_handle_restored_to_sim_mesh"] += 1
        return ph

    def _is_grain_container(self, b: int) -> bool:
        if not hasattr(self, "_grain_container_names"):
            names = set()
            for spec in self._specs_by_name().values():
                if _is_heap(spec):
                    names.update(str(c) for c in (getattr(spec, "containers", None) or ()))
            self._grain_container_names = names
        if not self._grain_container_names:
            return False
        label = str(self.body_label[b]) if b < len(self.body_label) else ""
        leaf = label.replace("\\", "/").split("/")[-1]
        return label in self._grain_container_names or leaf in self._grain_container_names

    def _specs_by_name(self) -> dict:
        for owner in (getattr(self.sim, "_rss_source_scene", None), getattr(self.sim, "scene", None),
                      getattr(getattr(self.sim, "scene", None), "scene", None), getattr(self.sim, "spec", None)):
            specs = getattr(owner, "_specs", None)
            if specs:
                return {getattr(s, "name", ""): s for s in specs}
        return {}

    def _tets_of(self, parts: np.ndarray) -> np.ndarray:
        tets = self._np_cached("tet_indices")
        if tets is None or not len(tets):
            return np.zeros((0, 4), np.int64)
        tets = np.asarray(tets, np.int64).reshape(-1, 4)
        mine = np.zeros(int(self.model.particle_count), bool)
        mine[parts] = True
        return tets[mine[tets].all(axis=1)]

    def _deformable_kind(self, h, spec, parts) -> str:
        cls = type(spec).__name__ if spec is not None else ""
        if float(getattr(h, "point_radius", 0.0) or 0.0) > 0 or getattr(h, "surface", None) is not None:
            return "particles"
        if float(getattr(h, "tube_radius", 0.0) or 0.0) > 0 or "Rod" in cls:
            return "rope"
        material = getattr(spec, "material", None)
        if "Soft" in cls or (len(self._tets_of(parts)) and not getattr(material, "is_slab", False)
                             and "Cloth" not in cls):
            return "volume"
        tri = np.asarray(getattr(h, "triangles", []))
        return "surface" if tri.size else "unknown"

    def _deformable_material(self, path: str, *, young, poisson, density, friction, surface=None):
        from pxr import Sdf, UsdPhysics, UsdShade

        mat = UsdShade.Material.Define(self.stage, path)
        prim = mat.GetPrim()
        if self.opts.deformable_rigid_material_api:
            # Before: with UsdPhysics.MaterialAPI on it, Isaac 6.2's PhysX ignores the deformable material altogether
            # (a cantilever strip hung identically at E = 1e3 and 1e9 Pa, and at any bend stiffness): the sheet
            # ran on PhysX's default deformable material. NVIDIA's deformableUtils.add_deformable_material does not
            # apply it.
            UsdPhysics.MaterialAPI.Apply(prim)
        prim.AddAppliedSchema("OmniPhysicsDeformableMaterialAPI")
        f = Sdf.ValueTypeNames.Float
        prim.CreateAttribute("omniphysics:density", f).Set(float(density))
        prim.CreateAttribute("omniphysics:staticFriction", f).Set(float(friction))
        prim.CreateAttribute("omniphysics:dynamicFriction", f).Set(float(friction))
        prim.CreateAttribute("omniphysics:youngsModulus", f).Set(float(young))
        prim.CreateAttribute("omniphysics:poissonsRatio", f).Set(float(poisson))
        if surface:
            prim.AddAppliedSchema("OmniPhysicsSurfaceDeformableMaterialAPI")
            for k, v in surface.items():
                prim.CreateAttribute(f"omniphysics:{k}", f).Set(float(v))
        return mat

    def _deformables_escaped_to_built(self, handles: dict, specs: dict, pq: np.ndarray, rest: np.ndarray) -> np.ndarray:
        """A cloth/bag/paper/soft body that RoboSimStudio's settle blew up (non-finite, or a point more than
        ``ESCAPE_M`` from where the scene built it / below the support by as much) is exported as built, as escaped
        rigid bodies and rods already are (dev 2026-11-07). 019ff276's towel went non-finite in the XPBD settle and
        reached the stage 100+ km wide; Isaac then sent it 145 km. Recorded in the manifest (``escaped_deformables``)
        and the notes: the twin itself still needs fixing in RoboSimStudio."""
        import os as _os

        if _os.environ.get("RSS_SOFT_ESCAPE_RESET", "1") == "0" or rest is None or len(rest) != len(pq):
            return pq
        out = None
        for name, h in handles.items():
            parts = np.asarray(getattr(h, "particles", []), np.int64).reshape(-1)
            if not len(parts):
                continue
            kind = self._deformable_kind(h, specs.get(name), parts)
            if kind not in ("surface", "volume"):
                continue  # rods have their own reset (_rod_nodes); grains/liquid are not bodies
            now, built = np.asarray(pq[parts], np.float64), np.asarray(rest[parts], np.float64)
            if not np.isfinite(built).all():
                continue
            fin = np.isfinite(now).all()
            far = float(np.linalg.norm(now - built, axis=1).max()) if fin else float("inf")
            if fin and far <= self.ESCAPE_M and now[:, 2].min() >= self.surface_z - self.ESCAPE_M:
                continue
            if out is None:
                out = np.array(pq, copy=True)
            out[parts] = rest[parts]
            self.counts["deformables_reset_to_built"] += 1
            self.__dict__.setdefault("escaped_deformables", {})[name] = (
                round(far, 3) if np.isfinite(far) else "non-finite")
            self.notes.append(f"deformable {name!r} was {'non-finite' if not fin else f'{far:.2f} m from where it was built'} "
                              "after RoboSimStudio's settle; exported as built (the twin's own solver blew it up)")
        return pq if out is None else out

    def _soft_clearances(self, handles: dict, specs: dict, pq: np.ndarray) -> dict:
        """name -> (clearance [m] to the nearest other cloth/bag/paper/soft body, its name) in the state being
        exported (see soft_gap.py). Only surface and volume deformables count; ropes and grains are not soft pieces
        PhysX rests by these offsets."""
        import os as _os

        if _os.environ.get("RSS_SOFT_REST_FIT", "1") == "0":
            return {}
        from .soft_gap import soft_clearances

        pieces = {}
        for name, h in handles.items():
            parts = np.asarray(getattr(h, "particles", []), np.int64).reshape(-1)
            if not len(parts):
                continue
            spec = specs.get(name)
            kind = self._deformable_kind(h, spec, parts)
            if kind == "surface":
                tri = np.asarray(h.triangles, np.int64).reshape(-1, 3)
                if not len(tri) or tri.max() >= len(parts):
                    continue
            elif kind == "volume":
                tets = self._tets_of(parts)
                if not len(tets):
                    continue
                local = -np.ones(int(self.model.particle_count), np.int64)
                local[parts] = np.arange(len(parts))
                tl = local[tets]
                faces = np.concatenate([tl[:, [0, 1, 2]], tl[:, [0, 1, 3]], tl[:, [0, 2, 3]], tl[:, [1, 2, 3]]])
                key = np.sort(faces, axis=1)
                _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
                tri = faces[cnt[inv.reshape(-1)] == 1]
            else:
                continue
            pieces[name] = (np.asarray(pq[parts], np.float64), tri)
        try:
            gaps = soft_clearances(pieces, reach=float(_os.environ.get("RSS_SOFT_REST_FIT_REACH_M", "4e-3")))
        except Exception as exc:  # noqa: BLE001 - a fit that cannot run leaves the capped offsets
            self.notes.append(f"soft rest-offset fit skipped: {type(exc).__name__}: {exc}")
            return {}
        return {n: g for n, g in gaps.items() if np.isfinite(g[0])}

    def _deformable_offsets(self, prim, radius: float) -> None:
        """PhysX's default deformable collision margins are centimetres: a sponge that RoboSimStudio left resting
        on the table was shoved 4 cm up and settled 2 cm above it. Use RoboSimStudio's own contact layer."""
        from pxr import Sdf

        prim.AddAppliedSchema("PhysxCollisionAPI")
        # Capped at 0.5 mm (2026-11-06): two soft pieces rest restOffset_a + restOffset_b apart, so with film/bag
        # radii of 1-4 mm, sheets, tags and bag contents that RoboSimStudio packs closer start overlapping in Isaac
        # and are blasted apart (tags thrown metres, a pouch with its weights fell 750 mm). Capped, 4 of 10 failing
        # cloth scenes passed unchanged and none of the passing ones regressed. RSS_SOFT_REST_CAP_M / _PAD_M tune it.
        import os as _os
        cap = float(_os.environ.get("RSS_SOFT_REST_CAP_M", "5e-4") or 0)
        r = max(5e-4, float(radius))
        if cap > 0:
            r = max(2e-4, min(r, cap))
        # Fitted to the gap the piece starts with (dev 2026-11-07): the cap alone still rests two soft pieces 1.0 mm
        # apart, and VBD/SuperDex pack them closer (019ff123: 63 stock strips 0.40 mm from their wrapper and each
        # other, 25 fan strips 0.38 mm over the soft table cover; all started 0.6 mm inside a neighbour and were
        # thrown up to 3.7 m). Each piece gets at most RSS_SOFT_REST_FIT_SHARE (0.45) of the clearance to its nearest
        # soft neighbour, so a pair's rest distance (the sum) stays under the gap; never below RSS_SOFT_REST_MIN_M.
        fit = (getattr(self, "_soft_gap_by_path", None) or {}).get(str(prim.GetPath()))
        if fit is not None and _os.environ.get("RSS_SOFT_REST_FIT", "1") != "0":
            gap, nearest = fit
            share = float(_os.environ.get("RSS_SOFT_REST_FIT_SHARE", "0.45"))
            floor = float(_os.environ.get("RSS_SOFT_REST_MIN_M", "1e-4"))
            # a piece RoboSimStudio already has in contact (gap under this) keeps the capped offset
            min_gap = float(_os.environ.get("RSS_SOFT_REST_FIT_MIN_GAP_M", "0") or 0)
            if np.isfinite(gap) and share * gap < r and gap >= min_gap:
                r_fit = max(floor, share * gap)
                if r_fit < r:
                    self.__dict__.setdefault("soft_rest_fit", {})[str(prim.GetPath())] = {
                        "rest_offset_m": round(r_fit, 7), "was_m": round(r, 7), "gap_m": round(float(gap), 7),
                        "nearest": nearest}
                    self.counts["soft_rest_offset_fitted"] += 1
                    r = r_fit
        pad = float(_os.environ.get("RSS_SOFT_CONTACT_PAD_M", "1e-3"))
        prim.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(r)
        prim.CreateAttribute("physxCollision:contactOffset", Sdf.ValueTypeNames.Float).Set(2.0 * r + pad)

    @staticmethod
    def _max_rest_dihedral_deg(p: np.ndarray, tri: np.ndarray) -> float:
        """Sharpest crease [deg] between two triangles sharing an edge (0 = flat sheet, 180 = folded flat)."""
        if len(tri) < 2:
            return 0.0
        n = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-18)
        e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
        f = np.tile(np.arange(len(tri)), 3)
        order = np.lexsort((e[:, 1], e[:, 0]))
        e, f = e[order], f[order]
        same = np.all(e[1:] == e[:-1], axis=1)
        if not same.any():
            return 0.0
        a, b = f[:-1][same], f[1:][same]
        cos = np.clip(np.sum(n[a] * n[b], axis=1), -1.0, 1.0)
        return float(np.degrees(np.arccos(cos)).max())

    def _bind_deformable_material(self, prim, mat) -> None:
        from pxr import UsdShade

        UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat, UsdShade.Tokens.weakerThanDescendants, "physics")

    def _deformable_color(self, spec):
        from pxr import Gf

        c = getattr(spec, "color", None) or getattr(getattr(spec, "material", None), "color", None) or (0.8, 0.8, 0.8)
        return [Gf.Vec3f(*(float(x) for x in tuple(c)[:3]))]

    def _sheet_self_contact(self, spec) -> bool:
        """Whether to export this sheet's self-contact. Cloth, paper, tape (Newton VBD): the scene's VBD
        ``particle_enable_self_contact`` for the sheet's domain or the "*" fallback, else Newton's particle_defaults
        in RoboSimStudio (on: "a sheet that does not collide with itself is not a sheet that folds").
        Not bags (yet): SuperDex keeps a bag's layers apart by its sampling radius, but RoboSimStudio settles them
        to ~0.1 mm in the mesh; PhysX self-collision at the bag's 0.5-1 mm rest offset pushes them apart at the start
        (raw_d99d2ae245c9's sleeve moved 50 mm at rest). Bags keep their exporter behaviour until that is modelled."""
        if _spec_is(spec, "BagSpec"):
            if getattr(spec, "self_contact", True):
                self.counts["bag_self_contact_not_exported"] += 1
            return False
        doms = {"*", "cloth", str(getattr(spec, "domain", "") or "")}
        for owner in (getattr(self.sim, "_rss_source_scene", None), getattr(self.sim, "scene", None),
                      getattr(getattr(self.sim, "scene", None), "scene", None)):
            phys = getattr(owner, "physics", None)
            found = {}
            for dom, b in (getattr(phys, "backends", None) or ()):
                params = dict(getattr(b, "params", ()) or ())
                if dom in doms and "particle_enable_self_contact" in params:
                    found[dom] = bool(params["particle_enable_self_contact"])
            for dom in (str(getattr(spec, "domain", "") or ""), "cloth", "*"):
                if dom in found:
                    return found[dom]
        return True

    def _host_shell(self, spec) -> dict | None:
        """The constitutive inputs SuperDex built this sheet's shell from, when RoboSimStudio steps it there, else None.

        A sheet on a SuperDex island is a shell actor (``bridge.build_shell``): modulus ``young``/``poisson``, the
        sheet's ``thickness`` and ``areal_density``, through ``shell_material_params_from3d_isotropic`` (membrane mu,
        lambda = E h / 2(1+nu), E h nu / (1-nu^2); Koiter bending alpha + beta = D = E h^3 / 12(1-nu^2)). The
        ClothMaterialSpec's tri_ke / tri_ka / edge_ke are VBD penalties SuperDex never reads (cloth.py
        ``shell_young``), and the old mapping wrote them -- library defaults (1e4 N/m, 0.1 N m/rad) on every bag of the
        film scenes. Read from the island's host recipe (what the bridge was handed), with the bridge's fallbacks:
        a bag's CANVAS defaults (``bag._BAG_SHELL``), then the island's shell_young / shell_poisson (1e5 / 0.3)."""
        import os as _os

        if _os.environ.get("RSS_SUPERDEX_SHELL_MAP", "1") == "0":
            return None
        name = getattr(spec, "name", None)
        man = getattr(getattr(self.sim, "pipeline", None), "manifest", None)
        if not name or man is None or not hasattr(man, "island_of"):
            return None
        try:
            isl = man.island_of(name)
        except Exception:  # noqa: BLE001 - not on any island: a Newton sheet
            return None
        backend = getattr(isl, "backend", None)
        if not getattr(isl, "host_engine", False) or str(getattr(backend, "solver", "")) != "superdex":
            return None
        recipe = getattr(isl, "host_recipe", None) or {}
        actor = next((a for a in recipe.get("actors", []) or []
                      if name in (a.get("entity"), a.get("name")) and int(a.get("world", 0) or 0) == int(self.opts.world or 0)),
                     None)
        if actor is None or actor.get("kind") not in ("shell", "bag"):
            return None
        params = dict(actor.get("params") or {})
        for old, new in (("shell_young", "young"), ("shell_poisson", "poisson")):
            if old in params:
                params.setdefault(new, params.pop(old))
        if actor.get("kind") == "bag":
            try:
                from robosimstudio_materials.bag import _BAG_SHELL
                params = {**_BAG_SHELL, **params}
            except Exception:  # noqa: BLE001
                pass
        island = dict(getattr(backend, "params", ()) or ())
        out = {"kind": actor.get("kind"),
               "young": float(params.get("young", island.get("shell_young", 1.0e5))),
               "poisson": float(params.get("poisson", island.get("shell_poisson", 0.3))),
               "thickness": float(params.get("thickness", 0.002)),
               "areal_density": float(params.get("areal_density", 0.3))}
        if not (out["young"] > 0 and out["thickness"] > 0 and out["areal_density"] > 0 and 0 <= out["poisson"] < 0.5):
            self.notes.append(f"{name}: SuperDex shell params {out} not mappable; VBD cloth mapping kept")
            return None
        return out

    def _surface_deformable(self, path, h, parts, pq, rest, spec) -> bool:
        from pxr import Gf, Sdf, UsdGeom, UsdPhysics, Vt

        from .cloth_mesh import apply_split, loop_subdivide, median_edge, split_factor, uniform_split

        tri = np.asarray(h.triangles, np.int64).reshape(-1, 3)
        if not len(tri) or tri.max() >= len(parts):
            return False
        now, rest_p = np.asarray(pq[parts], np.float64), np.asarray(rest[parts], np.float64)
        rss_edge = median_edge(rest_p, tri)
        k = split_factor(rest_p, tri, self.opts.cloth_sim_edge_m) if self.opts.cloth_sim_edge_m else 1
        if k > 1:
            # A finer simulation mesh: the original vertices keep their indices (attachments, mechanisms and pinned
            # sets still address them); the new ones lie on RoboSimStudio's triangles, rest and state alike.
            tri, par, w = uniform_split(tri, len(parts), k)
            now, rest_p = apply_split(now, par, w), apply_split(rest_p, par, w)
            self.counts["cloth_sim_split_points"] += len(par)
        render = (self.opts.cloth_render or "sim").lower()
        sim_path = path
        if render == "skinned":
            # NVIDIA's hierarchy (deformableUtils.create_auto_surface_deformable_hierarchy without the cooking, and
            # DeformableSchemaChecker's cloth migration): the body API on an Xform, the simulation mesh one child
            # (purpose guide: not drawn), a render mesh another; both carry a "bindPose" pose in which PhysX embeds
            # the render vertices on the simulation triangles.
            UsdGeom.Xform.Define(self.stage, path)
            sim_path = f"{path}/simMesh"
        mesh = self._mesh_prim(sim_path, now, tri.reshape(-1))
        mesh.CreateDoubleSidedAttr(True)
        mesh.CreateDisplayColorAttr(self._deformable_color(spec))
        prim = mesh.GetPrim()
        body_prim = self.stage.GetPrimAtPath(path)
        body_prim.AddAppliedSchema("OmniPhysicsDeformableBodyAPI")
        prim.AddAppliedSchema("OmniPhysicsSurfaceDeformableSimAPI")
        # usd-core has no OmniPhysics schemas registered: the API goes on by name and the attributes are typed
        # by hand, exactly as the schema declares them (point3f[], int3[]); Isaac validates them on load.
        prim.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(
            Vt.Vec3fArray.FromNumpy(rest_p.astype(np.float32)))
        prim.CreateAttribute("omniphysics:restTriVtxIndices", Sdf.ValueTypeNames.Int3Array).Set(
            [Gf.Vec3i(*map(int, t)) for t in tri])
        shell = self._host_shell(spec)
        rest_mode = (self.opts.cloth_rest_bend or "auto")
        if shell is not None and __import__("os").environ.get("RSS_SUPERDEX_SHELL_REST", "1") != "0":
            # SuperDex's Koiter shell bends about its BUILT shape (rest curvature = the rest layout), so restShapeDefault is
            # its exact counterpart. With the calibrated (real) bending, PhysX's flat rest angles pry closed bags and
            # parcels open (bec580c8 rest puff 39-43 mm -> 2.4 mm; 6dd5c6df payload drift 390 -> 42 mm; b9f27076 bands
            # escaping the bags). PhysX takes a fold across +-180 deg by the short path (2-panel hinge, 140/160 deg rest
            # pushed to 175-200 deg: back to rest, tools/hinge.py), and ignores explicit restAdjTriPairs/restBendAngles
            # (110.4), so the default rest shape is the whole model. RSS_SUPERDEX_SHELL_REST=0: PhysX's flat angles.
            rest_mode = "rest"
            self.counts["cloth_superdex_rest_shape"] += 1
        if rest_mode == "auto":  # as RoboSimStudio: its rest angles unless the material zeroes them
            rest_mode = "flat" if bool(getattr(getattr(spec, "material", None), "zero_rest_angle", True)) else "rest"
            # ...unless the sheet is built folded (a sleeve, a flattened tube, a folded mailer): with PhysX's flat rest
            # angles and the calibrated bending its folds spring open (2026-11-12, 36c262a5 sleeve_1: a 3.5 mm
            # flat tube jumped 5 cm and the card dropped on it went inside; restShapeDefault: it lay flat and the
            # card rested on it, ~/rss/filmtest/repro_any.py). RoboSimStudio's sheets bend too little to show it.
            fold = self._max_rest_dihedral_deg(rest_p, tri)
            if rest_mode == "flat" and fold > float(self.opts.cloth_fold_rest_deg):
                rest_mode = "rest"
                self.counts["cloth_folded_rest_bend"] += 1
                self.notes.append(f"{path}: built folded ({fold:.0f} deg crease): rest bend angles = its rest shape")
        if rest_mode == "rest":
            prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("restShapeDefault")
        # Crease (2026-11-14): a RoboSimStudio paper / cardboard sheet's hinges yield (paper.py _crease_kernel). PhysX
        # has no plastic hinge, so the material's crease values go on the simulation mesh and the Isaac side applies
        # the rule as a new rest shape (rss_isaac_export/crease.py, crease_runtime.apply_before_attach).
        cmat = getattr(spec, "material", None)
        y_crease = float(getattr(cmat, "yield_angle", 0.0) or 0.0)
        if _spec_is(spec, "PaperSpec") and y_crease > 0.0:  # paper entities (any entity name) run _crease_kernel
            from .crease import ATTR_FLAT, ATTR_RATE, ATTR_RECOVERY, ATTR_YIELD
            for attr, val in ((ATTR_YIELD, y_crease), (ATTR_RATE, float(getattr(cmat, "plastic_rate", 1.0) or 0.0)),
                              (ATTR_RECOVERY, float(getattr(cmat, "plastic_recovery", 0.0) or 0.0))):
                prim.CreateAttribute(attr, Sdf.ValueTypeNames.Float).Set(val)
            prim.CreateAttribute(ATTR_FLAT, Sdf.ValueTypeNames.Bool).Set(rest_mode != "rest")
            self.counts["creasing_sheets"] += 1
        if render == "subdiv":
            mesh.GetSubdivisionSchemeAttr().Set(UsdGeom.Tokens.loop)
            mesh.CreateInterpolateBoundaryAttr(UsdGeom.Tokens.edgeAndCorner)
            prim.CreateAttribute("refinementEnableOverride", Sdf.ValueTypeNames.Bool).Set(True)
            prim.CreateAttribute("refinementLevel", Sdf.ValueTypeNames.Int).Set(int(self.opts.cloth_render_levels))
        if render == "skinned":
            def bind(p, pts):
                p.AddAppliedSchema("OmniPhysicsDeformablePoseAPI:default")
                p.CreateAttribute("deformablePose:default:omniphysics:points", Sdf.ValueTypeNames.Point3fArray).Set(
                    Vt.Vec3fArray.FromNumpy(np.asarray(pts, np.float32)))
                p.CreateAttribute("deformablePose:default:omniphysics:purposes", Sdf.ValueTypeNames.TokenArray).Set(
                    ["bindPose"])

            bind(prim, rest_p)
            mesh.CreatePurposeAttr(UsdGeom.Tokens.guide)
            lv = int(self.opts.cloth_render_levels)
            skin_now, skin_tri = loop_subdivide(now, tri, lv)
            skin_rest, _ = loop_subdivide(rest_p, tri, lv)
            skin = self._mesh_prim(f"{path}/skinMesh", skin_now, skin_tri.reshape(-1))
            skin.CreateDoubleSidedAttr(True)
            skin.CreateDisplayColorAttr(self._deformable_color(spec))
            bind(skin.GetPrim(), skin_rest)
            self.counts["cloth_skin_points"] += len(skin_now)
        UsdPhysics.CollisionAPI.Apply(prim)
        # Self-contact as RoboSimStudio models it (VBD particle_enable_self_contact, on by default
        # and in every frozen twin). Without it a multi-layer sheet (a stack of tags in one mesh, a folded sheet)
        # passes through itself in PhysX: 04e8f42b's 14-tag stacks collapsed 14.7 -> 4.1 mm in 2 s and the batches
        # put on them sank to the table (2026-11-14, tri2).
        if self._sheet_self_contact(spec):
            body_prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
            body_prim.CreateAttribute("physxDeformableBody:selfCollision", Sdf.ValueTypeNames.Bool).Set(True)
            self.counts["cloth_self_collision"] += 1
        iters = self.opts.cloth_solver_iterations
        if shell is not None:
            # the count the bending calibration holds at (SHELL_SOLVER_ITERATIONS); an explicit option still wins
            iters = int(self.opts.cloth_solver_iterations or SHELL_SOLVER_ITERATIONS)
            self.counts["cloth_superdex_iterations"] += 1
        if iters is None and k > 1:
            # A split sheet has ~k^2 times the bending elements: at PhysX's default 16 iterations its bending did not
            # converge (a 4.9 mm strip stopped stiffening past B ~0.011 N m; a pinched mat stayed flat under the fingers
            # and slipped); 32 held it.
            iters = 32
        if iters:
            body_prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
            body_prim.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(
                int(iters))
        mat = getattr(spec, "material", None)
        if type(spec).__name__ == "BagSpec":
            # A bag's particle_radius is SuperDex's self-contact sampling radius (its two layers rest two radii
            # apart), not where it rests on a collider: that is SuperDex's penalty stand-off, 1 mm (a canvas bag's
            # bottom rests 0.94 mm over the table). At the 4 mm radius PhysX shoved a bag up 3 mm off the table and
            # squeezed out what lay between its layers: a note inside was thrown 6.5 cm and the seal's strips
            # drifted 4 cm at rest; at 1 mm they held within 2 mm (stage-4 test scene).
            self._deformable_offsets(prim, BAG_REST_OFFSET_M)
            self.counts["bag_rest_offset_1mm"] += 1
        else:
            self._deformable_offsets(prim, float(getattr(mat, "particle_radius", 0.0) or 0.0)
                                     or 0.5 * float(getattr(mat, "thickness", 0.002) or 0.002))
        ke = float(getattr(mat, "tri_ke", 1.0e4) or 1.0e4)
        ka = float(getattr(mat, "tri_ka", ke) or ke)
        h_m = float(getattr(mat, "thickness", 0.0) or 0.0) or 2.0 * float(getattr(mat, "particle_radius", 0.0005) or 0.0005)
        nu = min(0.49, max(0.0, ka / (ka + 2.0 * ke)))
        young = 2.0 * ke * (1.0 + nu) / h_m
        density = float(getattr(mat, "areal_density", 0.2) or 0.2) / h_m
        bend = float(getattr(mat, "edge_ke", 0.0) or 0.0)
        surface = {"surfaceThickness": h_m}
        mode = self.opts.cloth_bend if self.opts.cloth_bend is not None else "calibrated"
        shell_d = sim_edge = None
        if shell is not None:
            # The SuperDex shell's own material (``_host_shell``): PhysX's surface deformable takes the same 3D modulus
            # and thickness (stretch E h), its bending matched to the shell's D = E h^3 / 12(1-nu^2) through the
            # converged cantilever calibration PHYSX_SHELL_BEND_H3.
            young, nu, h_m = shell["young"], shell["poisson"], shell["thickness"]
            density = shell["areal_density"] / h_m
            shell_d = young * h_m ** 3 / (12.0 * (1.0 - nu * nu))
            sim_edge = float(median_edge(rest_p, tri))
            surface = {"surfaceThickness": h_m, "surfaceBendStiffness": shell_d / (PHYSX_SHELL_BEND_H3 * h_m ** 3)}
            self.counts["cloth_superdex_shell_material"] += 1
        elif isinstance(mode, (int, float)):
            surface["surfaceBendStiffness"] = float(mode)
        elif mode == "calibrated" and bend > 0:
            # Matched by clamped-strip cantilever (ASTM D1388, droop through the elastica) in both solvers, 2026-11-04:
            # * Newton VBD (RoboSimStudio): plate bending rigidity B ~= RSS_BEND_PER_EDGE x edge_ke x its mesh's median
            #   edge [N m] (mesh-dependent: what the twin was tuned on is what it means);
            # * PhysX 110.4 surface deformable: B ~= PHYSX_BEND_H3 x surfaceBendStiffness x h^3 (h = surfaceThickness),
            #   not affected by Young's modulus; with the attribute unauthored the sheet has next to no bending at all.
            surface["surfaceBendStiffness"] = RSS_BEND_PER_EDGE * bend * rss_edge / (PHYSX_BEND_H3 * h_m ** 3)
        elif mode == "capped" and bend > 0:  # plate bending D = E h^3 / 12(1-nu^2); edge_ke [N m/rad] stands in for D
            # Capped at the stretch modulus: an isotropic plate's bending modulus is its Young's modulus, and an
            # uncapped D/h^3 for a 0.5 mm card came to 4e13 Pa, which tore PhysX's sheet through the table.
            surface["surfaceBendStiffness"] = min(12.0 * (1.0 - nu * nu) * bend / h_m ** 3, young)
        self.__dict__.setdefault("cloth_report", {})[path] = {
            "rss": {"tri_ke": ke, "tri_ka": ka, "edge_ke": bend, "thickness_m": h_m,
                    "areal_density": float(getattr(mat, "areal_density", 0.2) or 0.2),
                    "zero_rest_angle": bool(getattr(mat, "zero_rest_angle", True)), "median_edge_m": rss_edge},
            "written": {"youngsModulus": young, "poissonsRatio": nu, "density": density, **surface},
            "superdex_shell": ({**shell, "bending_D_Nm": shell_d, "sim_edge_m": sim_edge, "rest_bend": rest_mode, "iterations": iters}
                               if shell is not None else None),
            "bend_capped_at_E": mode == "capped" and bend > 0 and 12.0 * (1.0 - nu * nu) * bend / h_m ** 3 > young,
            "sim_points": int(len(now)), "sim_triangles": int(len(tri)), "split_k": k, "render": render,
            "sim_mesh": sim_path}
        dm = self._deformable_material(f"{path}_physics_material", young=young, poisson=nu, density=density,
                                       friction=float(getattr(mat, "friction", 0.5) or 0.5), surface=surface)
        self._bind_deformable_material(body_prim if render == "skinned" else prim, dm)
        self._cloth_attachments(sim_path, h, parts, pq, spec)
        if render == "skinned":
            self.__dict__.setdefault("deformable_sim_paths", {})[path] = sim_path
        return True

    def _set_particles(self, h, spec_name: str, set_name: str) -> np.ndarray | None:
        sets = getattr(h, "sets", {}) or {}
        for key in (f"{spec_name}/{set_name}", set_name):
            if key in sets:
                return np.asarray(sets[key], np.int64).reshape(-1)
        return None

    def _cloth_attachments(self, path, h, parts, pq, spec) -> None:
        """RoboSimStudio holds cloth two ways; both become OmniPhysicsVtxXformAttachment prims:
        * ``pinned="<set>"``: that particle set fixed in place -> attached to a static anchor Xform (world frame);
        * ``held_by=<body>`` + the ``held`` set: riding a body -> attached to that rigid body, at the offsets the
          particles had when the scene was exported. Without these a glued carton flap falls off (78 cm)."""
        from pxr import Gf, Sdf, UsdGeom

        name = getattr(spec, "name", "") or path.rsplit("/", 1)[-1]
        local_of = {int(g): i for i, g in enumerate(parts)}
        jobs = []
        pinned = getattr(spec, "pinned", "") or ""
        for set_name in ([pinned] if isinstance(pinned, str) and pinned else list(pinned or [])):
            idx = self._set_particles(h, name, set_name)
            if idx is not None and len(idx):
                jobs.append((f"pinned_{set_name}", idx, None))
        held_by = getattr(spec, "held_by", "") or ""
        if held_by:
            idx = self._set_particles(h, name, "held")
            body = next((b for b, lab in enumerate(self.body_label) if lab.rsplit("/", 1)[-1] == held_by
                         or lab.endswith(held_by)), None)
            if idx is not None and len(idx) and body is not None and body in self.body_path:
                jobs.append((f"held_by_{held_by}", idx, body))
            else:
                self.unsupported[f"cloth {name!r} held by {held_by!r}: holder or held set not found"] += 1
        # Newton particle-body attachments: tape and labels stuck ``on=`` a body (RoboSimStudio's bonds), tape pull
        # tabs, anything else built with add_attachment_particle_body. Each enabled one ties its particle to a point
        # fixed in the body. Not exported before: a label stuck on a housing fell 21 cm in Isaac.
        att_p = self._np_cached("attachment_particle_body_particle")
        if att_p is not None and len(att_p):
            att_b = self._np_cached("attachment_particle_body_body")
            att_on = self._np_cached("attachment_particle_body_enabled")
            att_pt = self._np_cached("attachment_particle_body_body_point")
            covered = set().union(*(set(map(int, j[1])) for j in jobs)) if jobs else set()
            mine = np.isin(att_p, parts) & (att_on.astype(bool) if att_on is not None else True)
            for body in sorted(set(int(b) for b in att_b[mine])):
                rows = np.flatnonzero(mine & (att_b == body))
                rows = np.array([r for r in rows if int(att_p[r]) not in covered], np.int64)
                if not len(rows):
                    continue
                if body >= 0 and body not in self.body_path:
                    self.unsupported[f"cloth {name!r} attached to body {body}: body not exported"] += 1
                    continue
                label = "bonded_world" if body < 0 else f"bonded_{self.body_path[body].rsplit('/', 1)[-1]}"
                jobs.append((label, att_p[rows].astype(np.int64), body if body >= 0 else None, att_pt[rows]))
                covered |= set(map(int, att_p[rows]))
                self.counts["particle_body_attachments"] += len(rows)
        # RoboSimStudio holds a particle still by giving it zero mass ("a static cloth fixture"); a pinned set may
        # be implemented that way too. Every massless vertex not already held is pinned in place.
        mass = np.asarray(self._np_cached("particle_mass"))[parts]
        massless = parts[mass <= 0.0]
        covered = set().union(*(set(map(int, j[1])) for j in jobs)) if jobs else set()
        rest_massless = np.array([g for g in massless if int(g) not in covered], np.int64)
        if len(rest_massless):
            jobs.append(("pinned_massless", rest_massless, None))
        self.__dict__.setdefault("fully_pinned", [])
        if len(set(map(int, parts)) - set().union(*(set(map(int, j[1])) for j in jobs) if jobs else set())) == 0:
            self.fully_pinned.append(path)
        for job in jobs:
            label, idx, body = job[:3]
            given = job[3] if len(job) > 3 else None  # body-frame points from the model's own attachments
            keep = [k for k, g in enumerate(idx) if int(g) in local_of]
            vtx = [local_of[int(idx[k])] for k in keep]
            if not vtx:
                continue
            idx = np.asarray(idx, np.int64)[keep]
            world = pq[idx].astype(float)
            if given is not None:
                given = np.asarray(given, float)[keep]
                if body is None:
                    world = given  # a world attachment's point is a world point
            if given is not None and body is not None:
                local = given
                src1 = self.body_path[body]
            elif body is None:
                anchor = f"{ROOT}/Static/{name}_{label}_anchor"
                UsdGeom.Xform.Define(self.stage, anchor)
                src1, local = anchor, world
            else:
                q = np.asarray(self.body_q[body], float)
                rot_inv = _quat_conj(q[3:7])
                local = np.array([_quat_rotate(rot_inv, w - q[:3]) for w in world])
                src1 = self.body_path[body]
            att = self.stage.DefinePrim(f"{path}_{label}_attachment", "OmniPhysicsVtxXformAttachment")
            if str(label).startswith("held_by_"):
                att.SetCustomDataByKey("rss:held_by", str(src1))  # held cloth keeps touching its holder (_attachment_filters)
            att.CreateRelationship("omniphysics:src0").SetTargets([Sdf.Path(path)])
            att.CreateRelationship("omniphysics:src1").SetTargets([Sdf.Path(src1)])
            att.CreateAttribute("omniphysics:vtxIndicesSrc0", Sdf.ValueTypeNames.IntArray).Set(vtx)
            att.CreateAttribute("omniphysics:localPositionsSrc1", Sdf.ValueTypeNames.Point3fArray).Set(
                [Gf.Vec3f(*map(float, p)) for p in local])
            att.CreateAttribute("omniphysics:attachmentEnabled", Sdf.ValueTypeNames.Bool).Set(True)
            self.counts["cloth_attachments"] += 1
            if label.startswith("bonded_") and body is not None and _spec_is(spec, "TapeSpec"):
                self._tape_stick(spec, self._entity_of(name), path, src1, str(att.GetPath()), len(vtx), idx)

    def _entity_of(self, name: str):
        """The scene entity behind a spec name (``self.sim[name].entity``), or None."""
        try:
            return self.sim[name].entity
        except Exception:  # noqa: BLE001
            return None

    def _load_film_sheets(self) -> dict:
        """{film path: mechanism names} for every surface film the mechanism runtime reads a load off: a stick's sheet
        (its attachment's src0) and a soft join's / snap's / plug's patch film (params.soft, kind surface)."""
        out: dict = {}
        for d in self.mechanism_descriptors:
            params = d.get("params") or {}
            soft = params.get("soft") or {}
            path = None
            if d.get("type") == "stick":
                atts = params.get("attachments") or []
                att = atts[0] if atts and isinstance(atts[0], str) else (atts[0].get("path") if atts and isinstance(atts[0], dict) else None)
                prim = self.stage.GetPrimAtPath(att) if att else None
                tg = prim.GetRelationship("omniphysics:src0").GetTargets() if prim else []
                path = str(tg[0]) if tg else (d.get("bodies") or [None])[0]
            elif soft.get("attachment") and soft.get("kind") == "surface":
                path = soft.get("path")
            if path:
                out.setdefault(str(path), []).append(str(d.get("name")))
        return out

    def _load_film_iterations(self) -> None:
        """Solver iterations for every film the mechanism runtime reads a load off (STICK_FILM_CONV_C0): the runtime reads
        a bond's / patch's load as the film's own membrane force, so PhysX must honour the film's E h; at the default 16
        iterations it stretched 9.5-335x more. PhysX steps every surface film at the scene's highest count, so the other
        sheets get it too. The film's written E, density, thickness and its median edge (cloth report)."""
        from pxr import Sdf
        hz = float(getattr(self, "physics_hz", None) or 240.0)
        rep = getattr(self, "cloth_report", {})
        for path, names in sorted(self._load_film_sheets().items()):
            key = path if path in rep else next((k for k, v in rep.items() if (v or {}).get("sim_mesh") == path), path)
            r = rep.get(key) or {}
            w = r.get("written") or {}
            prim = self.stage.GetPrimAtPath(key)  # the deformable body prim (iterations live there, as for shells)
            sim = self.stage.GetPrimAtPath(r.get("sim_mesh") or key)
            edge = None
            if sim:  # the simulated mesh's median edge (rest shape when written)
                P = sim.GetAttribute("omniphysics:restShapePoints").Get() or sim.GetAttribute("points").Get()
                T = sim.GetAttribute("omniphysics:restTriVtxIndices").Get() or sim.GetAttribute("faceVertexIndices").Get()
                try:
                    P = np.asarray(P, float).reshape(-1, 3); T = np.asarray(T, int).reshape(-1, 3)
                    e = np.concatenate([np.linalg.norm(P[T[:, i]] - P[T[:, (i + 1) % 3]], axis=1) for i in range(3)])
                    edge = float(np.median(e))
                except Exception:  # noqa: BLE001
                    edge = None
            young, rho, h_m = w.get("youngsModulus"), w.get("density"), w.get("surfaceThickness")
            if not prim or not (young and rho and h_m and edge):
                self.unsupported[f"load film {path!r} ({', '.join(names)}): no written E / density / thickness / edge to set its iterations"] += 1
                continue
            alpha = float(young) * float(h_m) / (hz * hz * float(rho) * float(h_m) * float(edge) ** 2)
            c = STICK_FILM_CONV_C0 * (alpha / STICK_FILM_CONV_ALPHA0) ** STICK_FILM_CONV_P
            need = int(np.ceil(np.sqrt(c / STICK_FILM_SOFTNESS_TOL)))
            n = int(min(PHYSX_MAX_ITERATIONS, max(16, need)))
            a = prim.GetAttribute("physxDeformableBody:solverPositionIterationCount")
            old = int(a.Get()) if a and a.IsValid() and a.Get() is not None else 0
            n = max(n, old)
            prim.AddAppliedSchema("PhysxBaseDeformableBodyAPI")
            prim.CreateAttribute("physxDeformableBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(n))
            soft = 1.0 + c / n ** 2
            r["stick_film"] = {"alpha": alpha, "iterations_needed": need, "predicted_softness": soft, "physics_hz": hz,
                               "median_edge_m": float(edge), "iterations": int(n), "mechanisms": names}
            self.counts["stick_film_iterations"] += 1
            if need > PHYSX_MAX_ITERATIONS:
                self.unsupported[f"load film {path!r}: PhysX needs ~{need} iterations to honour its E h at {hz:.0f} Hz "
                                 f"(max {PHYSX_MAX_ITERATIONS}): ~{soft:.2f}x softer"] += 1

    def _tape_stick(self, spec, h, sheet: str, body: str, att_path: str, bonds: int, particles=None) -> None:
        """rss.tape -> an rss ``stick`` (2026-11-14, user-approved): the tape's bonds on ``body`` (the attachment just
        written) get a stick descriptor, so the mechanism runtime peels them as RoboSimStudio's tape does.

        RoboSimStudio (robosimstudio_materials/tape.py, opening adhesion): every bond is a spring of ``tack x cell
        area`` N/m that lets go once the sheet has lifted off the face by more than ``break_opening`` along the face's
        normal (shear never breaks one), and stays broken. So: ``hold_n_per_m`` = tack x cell area, break force =
        hold x break_opening (the runtime's release stretch is then break_opening), ``peel_law`` "opening" with the
        face normal in the body's frame (the entity's ``normal``), no re-stick. Contact adhesion (bonds formed where
        pressed, ipc-toolkit's law; ``stuck=False`` tapes and labels) holds a bond with RoboSimStudio's own spring
        (``bond area x contact_stiffness``, the model's attachment stiffness) up to the material's ``strength`` x
        bond area, which is ipc-toolkit's peak pull, and makes new bonds where the sheet is pressed on (``restick``).
        The bonds the export's settle made are kept, since they are the twin's start, but now as PEELABLE bonds,
        not a permanent weld (019ff5e2: adhesive_label had been welded to red_device). Not modelled: the ipc
        force's decay from its peak at ``peak_opening`` to zero at ``reach``. The bond lets go at the peak."""
        from pxr import UsdGeom

        mat = getattr(spec, "material", None)
        law = str(getattr(mat, "adhesion", "opening") or "opening")
        tack, brk_open = float(getattr(mat, "tack", 0.0) or 0.0), float(getattr(mat, "break_opening", 0.0) or 0.0)
        across, along = (float(v) for v in getattr(spec, "cell", (0.0, 0.0)))
        restick = False
        if law == "contact":
            strength = float(getattr(mat, "strength", 0.0) or 0.0)
            if strength <= 0.0:  # adhesion off: no bond forms and every bond lets go
                self.stage.GetPrimAtPath(att_path).GetAttribute("omniphysics:attachmentEnabled").Set(False)
                self.notes.append(f"tape {spec.name!r}: contact adhesion with strength 0, settle bonds not exported")
                return
            ks = None
            k_all = self._np_cached("attachment_particle_body_stiffness")
            att_p = self._np_cached("attachment_particle_body_particle")
            if k_all is not None and att_p is not None and particles is not None and len(particles):
                ks = np.asarray(k_all, float)[np.isin(att_p, np.asarray(particles))]
            area = getattr(h, "bond_area", None)
            area = np.asarray(area if area is not None else (), float).reshape(-1)
            a_bond = float(np.median(area)) if area.size else across * along
            if ks is not None and ks.size:
                hold = float(np.median(ks))
            else:
                from robosimstudio_materials.tape import contact_stiffness
                hold = a_bond * float(contact_stiffness(mat, float(mat.particle_radius)))
            brk_force, reach, restick = strength * a_bond, float(getattr(mat, "reach", 0.0) or 0.0), True
        elif law == "opening":
            if tack <= 0.0 or brk_open <= 0.0:
                return  # no bond strength: RoboSimStudio's bonds never let go, the plain attachment is that
            hold = tack * across * along
            brk_force, reach = hold * brk_open, brk_open
        else:
            self.unsupported[f"tape {spec.name!r}: {law} adhesion not mapped to a stick (plain attachment)"] += 1
            return
        if hold <= 0.0:
            self.unsupported[f"tape {spec.name!r}: no bond stiffness, not mapped to a stick"] += 1
            return
        normal = getattr(h, "normal", None)
        params = {"hold_n_per_m": hold, "reach_m": reach or brk_force / hold, "restick": restick, "sheet": sheet,
                  "attachments": [att_path], "bonds": int(bonds), "peel_law": "opening", "adhesion": law}
        if normal is not None and np.linalg.norm(np.asarray(normal, float)) > 0:
            n = np.asarray(normal, float).reshape(3)
            params["opening_normal_local"] = [float(v) for v in n / np.linalg.norm(n)]
        else:
            self.notes.append(f"tape {spec.name!r}: no face normal on the entity; the stick peels by stretch")
        UsdGeom.Scope.Define(self.stage, f"{ROOT}/Mechanisms")
        scope = self.names(f"{ROOT}/Mechanisms", f"{spec.name}_{body.rsplit('/', 1)[-1]}", "mechanism")
        UsdGeom.Scope.Define(self.stage, scope)
        descriptor = {"schema": "rss-mechanism/1", "name": scope.rsplit("/", 1)[-1], "type": "stick",
                      "bodies": [sheet, body], "initial_state": "stuck",
                      "states": {"stuck": {"joints": []}, "peeled": {"joints": []}},
                      "break": {"force": brk_force, "torque": None, "from_state": "stuck", "to_state": "peeled"},
                      "triggers": {}, "params": params, "source": "rss.tape"}
        self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(descriptor))
        self.mechanism_descriptors.append(descriptor)
        self.counts["mechanisms"] += 1
        self.counts["tape_sticks"] += 1

    # Newton model.mpm per-particle arrays -> NewtonMPMMaterialAPI attributes (newton_usd_schemas, Isaac 6.2).
    _MPM_ATTRS = {"young_modulus": "youngsModulus", "poisson_ratio": "poissonsRatio", "friction": "internalFriction",
                  "yield_pressure": "yieldPressure", "tensile_yield_ratio": "tensileYieldRatio",
                  "yield_stress": "yieldStress", "hardening": "hardening", "hardening_rate": "hardeningRate",
                  "softening_rate": "softeningRate", "dilatancy": "dilatancy", "viscosity": "viscosity",
                  "damping": "elasticDamping"}

    def _mpm_solver(self):
        """The live MPM solver RoboSimStudio stepped the grains with, or None.

        fix 2026-11-13: matched by class (``isinstance`` of Newton's ``SolverImplicitMPM``), not by the type's name.
        RoboSimStudio's solver is ``SolverMPM`` (a subclass), so the name test never matched and every export wrote
        the 4 mm fallback: GX011574 runs at 6 mm and its exported heaps did not rest in Newton (grain_check)."""
        import gc

        try:
            from newton.solvers import SolverImplicitMPM
        except Exception:  # noqa: BLE001
            return None
        for o in gc.get_objects():
            try:
                if isinstance(o, SolverImplicitMPM) and hasattr(o, "config"):
                    return o
            except Exception:  # noqa: BLE001
                continue
        return None

    def _mpm_voxel_size(self) -> float:
        """The voxel size RoboSimStudio's MPM solver runs at (registered default 4 mm): read off the live solver."""
        o = self._mpm_solver()
        v = float(getattr(getattr(o, "config", None), "voxel_size", 0) or 0) if o is not None else 0.0
        return v if v > 0 else 0.004

    # Config fields Newton's NewtonMPMSceneAPI reads (SolverImplicitMPM.Config.create_from_usd), by USD attribute
    # Only the voxel size is carried as a Newton field (2026-11-13): writing the twin's solver iterations and cell cap too
    # (max_iterations 50, max_active_cell_count 32768 on 019ff073's drink) made a resting liquid leak under the 60 Hz
    # grain gate, where Newton's defaults (250 iterations, no cap) hold it. Kept empty on purpose; see the comparison.
    _MPM_SCENE_ATTRS: dict = {}

    def _mpm_scene_attrs(self, scene) -> None:
        """The rest of the solver's setup on the scene: the Config fields Newton reads from USD where they differ from
        Newton's defaults, and RoboSimStudio's own post-step (``project_outside`` / ``project_gap`` / ``step_hz``,
        which Newton's schema has no attribute for) as ``rss:mpm:*`` custom attributes -- grain_check applies them."""
        from pxr import Sdf

        o = self._mpm_solver()
        if o is None:
            return
        try:
            from newton.solvers import SolverImplicitMPM
            default = SolverImplicitMPM.Config()
        except Exception:  # noqa: BLE001
            default = None
        for field, (attr, kind) in self._MPM_SCENE_ATTRS.items():
            v = getattr(o.config, field, None)
            if v is None or (default is not None and v == getattr(default, field, None)):
                continue
            try:
                if kind == "int":
                    scene.CreateAttribute(attr, Sdf.ValueTypeNames.Int).Set(int(v))
                else:
                    scene.CreateAttribute(attr, Sdf.ValueTypeNames.Float).Set(float(v))
            except Exception:  # noqa: BLE001
                continue
        scene.CreateAttribute("rss:mpm:projectOutside", Sdf.ValueTypeNames.Bool).Set(bool(getattr(o, "project_outside_after_step", False)))
        gap = getattr(o, "project_gap", None)
        if gap is not None:
            scene.CreateAttribute("rss:mpm:projectGap", Sdf.ValueTypeNames.Float).Set(float(gap))
        hz = getattr(o, "step_hz", None)
        if hz:
            scene.CreateAttribute("rss:mpm:stepHz", Sdf.ValueTypeNames.Float).Set(float(hz))

    def _granular(self, path, parts, pq, spec) -> bool:
        """A heap of grains (Newton implicit MPM in RoboSimStudio) as Newton MPM points, in the format of
        newton/tests/assets/mpm_two_prims.usda: Points + NewtonPointsDeformableSimAPI + PhysicsDeformableBodyAPI,
        an MPM material copied value for value from model.mpm, owned by the stage's physics scene, which gets
        NewtonMPMSceneAPI. PhysX does not simulate it; Isaac's Newton backend (or newton.ModelBuilder.add_usd) does."""
        from pxr import Gf, Sdf, UsdGeom, UsdShade, Vt

        mp = getattr(self.model, "mpm", None)
        if mp is None:
            return False
        pts = UsdGeom.Points.Define(self.stage, path)
        prim = pts.GetPrim()
        for api in ("MaterialBindingAPI", "NewtonPointsDeformableSimAPI", "PhysicsDeformableBodyAPI"):
            prim.AddAppliedSchema(api)
        pts.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pq[parts].astype(np.float32)))
        try:
            qd = self.sim.pipeline.state_0.particle_qd.numpy()[parts]
            pts.CreateVelocitiesAttr(Vt.Vec3fArray.FromNumpy(qd.astype(np.float32)))
        except Exception:  # noqa: BLE001
            pass
        radius = self._np_cached("particle_radius")
        mass = self._np_cached("particle_mass")
        pts.CreateWidthsAttr(Vt.FloatArray.FromNumpy((2.0 * np.asarray(radius)[parts]).astype(np.float32)))
        prim.CreateAttribute("physics:masses", Sdf.ValueTypeNames.FloatArray).Set(
            Vt.FloatArray.FromNumpy(np.asarray(mass)[parts].astype(np.float32)))
        p = pq[parts]
        pts.CreateExtentAttr([tuple(map(float, p.min(0))), tuple(map(float, p.max(0)))])
        pts.CreateDisplayColorAttr(self._deformable_color(spec))
        scene_path = f"{ROOT}/PhysicsScene"
        prim.CreateRelationship("physics:simulationOwner").SetTargets([Sdf.Path(scene_path)])
        mat = UsdShade.Material.Define(self.stage, f"{path}_mpm_material")
        mprim = mat.GetPrim()
        mprim.AddAppliedSchema("NewtonMPMMaterialAPI")
        first = int(parts[0])
        for src, dst in self._MPM_ATTRS.items():
            arr = getattr(mp, src, None)
            if arr is None:
                continue
            v = float(np.asarray(arr.numpy() if hasattr(arr, "numpy") else arr)[first])
            if np.isfinite(v):
                mprim.CreateAttribute(f"newton:mpm:{dst}", Sdf.ValueTypeNames.Float).Set(v)
        density = getattr(getattr(spec, "material", None), "density", None)
        if density:
            mprim.CreateAttribute("physics:density", Sdf.ValueTypeNames.Float).Set(float(density))
        prim.CreateRelationship("material:binding:physics").SetTargets([mat.GetPath()])
        scene = self.stage.GetPrimAtPath(scene_path)
        if "NewtonMPMSceneAPI" not in scene.GetAppliedSchemas():
            scene.AddAppliedSchema("NewtonMPMSceneAPI")
            scene.CreateAttribute("newton:mpm:voxelSize", Sdf.ValueTypeNames.Float).Set(self._mpm_voxel_size())
            self._mpm_scene_attrs(scene)
            self.notes.append("grains are Newton implicit-MPM points (NewtonMPMSceneAPI on the physics scene): run them "
                              "with Isaac's Newton backend or newton.ModelBuilder.add_usd + SolverImplicitMPM; "
                              "PhysX ignores them.")
        self.counts["grains"] += len(parts)
        return True

    def _inset_soft_overlaps(self, pq: np.ndarray, rest: np.ndarray, handles: dict, specs: dict):
        """Volume deformables that start inside one another are shrunk just clear of each other (soft_inset.py,
        dev/foam 2026-11-07): PhysX blasts interpenetrating volume deformables, and SuperDex rests soft on soft at or
        inside the surface. ``RSS_SOFT_INSET=0`` disables; ``RSS_SOFT_INSET_CLEAR_M`` sets the clearance (0.4 mm)."""
        import os as _os

        if _os.environ.get("RSS_SOFT_INSET", "1") == "0" and _os.environ.get("RSS_SOFT_VOLUME_REST_FIT", "1") == "0":
            return pq, rest
        from .soft_inset import inset_overlaps

        local = -np.ones(int(self.model.particle_count), np.int64)
        bodies, parts_of, rests = {}, {}, {}
        for name, h in handles.items():
            parts = np.asarray(getattr(h, "particles", []), np.int64).reshape(-1)
            if not len(parts) or self._deformable_kind(h, specs.get(name), parts) != "volume":
                continue
            tets = self._tets_of(parts)
            if not len(tets):
                continue
            local[parts] = np.arange(len(parts))
            bodies[name] = (np.asarray(pq[parts], np.float64), local[tets])
            parts_of[name] = parts
            rests[name] = np.asarray(rest[parts], np.float64)
        if len(bodies) < 2:
            return pq, rest
        moved, moved_rest, report = {}, {}, {"pairs": 0}
        if _os.environ.get("RSS_SOFT_INSET", "1") != "0":
            try:
                moved, moved_rest, report = inset_overlaps(
                    bodies, float(_os.environ.get("RSS_SOFT_INSET_CLEAR_M", "4e-4")), rests)
            except Exception as error:  # noqa: BLE001 - a diagnostic step must never fail an export
                self.notes.append(f"soft overlap inset skipped: {type(error).__name__}: {error}")
        reset = []
        for a, b in report.get("merged", []):
            # A body that tunnelled into another in the settle cannot be inset apart: start the one built higher where
            # it was built (its rest layout, as for an escaped body), if that start is clear of every other volume body.
            up = a if rests[a][:, 2].mean() >= rests[b][:, 2].mean() else b
            from .soft_inset import _inside, _merged

            clear = all(not _merged(rests[up], bodies[o][0], bodies[o][1]) and not _inside(rests[up], bodies[o][0], bodies[o][1]).any()
                        for o in bodies if o != up)
            if clear:
                moved[up] = rests[up]
                moved_rest[up] = rests[up]  # as built: current and rest shape alike, unstrained
                bodies[up] = (rests[up], bodies[up][1])
                reset.append(up)
        if report.get("merged"):
            self.counts["soft_merged_pairs"] = len(report["merged"])
            self.counts["soft_merged_reset_to_built"] = len(reset)
            self.notes.append(f"volume deformables merged into one another in the settle (tunnelled): {report['merged']}; "
                              f"started as built: {reset}" + ("" if len(reset) == len(report["merged"]) else
                                                              " (the rest left merged: their built start is not clear)"))
        if moved:
            pq = np.array(pq, copy=True)
            rest = np.array(rest, copy=True)
            for name, pts in moved.items():
                pq[parts_of[name]] = pts.astype(pq.dtype)
                if name in moved_rest:
                    rest[parts_of[name]] = moved_rest[name].astype(rest.dtype)
                bodies[name] = (np.asarray(pts, np.float64), bodies[name][1])
            self.counts["soft_overlap_inset_bodies"] = len(moved)
        # PhysX also blasts volume deformables that start much closer than their rest distance (restOffset_a +
        # restOffset_b): 15 pads 0.2 mm apart flew 1.7 m at 0.5 mm offsets and stood (6 mm) at 0.05 mm; 0.8 mm
        # apart stood at 0.5 mm. So a volume body near another starts with restOffset = SHARE x that clearance.
        if _os.environ.get("RSS_SOFT_VOLUME_REST_FIT", "1") != "0":
            from .soft_inset import clearances

            share = float(_os.environ.get("RSS_SOFT_VOLUME_REST_SHARE", "0.25"))
            floor = float(_os.environ.get("RSS_SOFT_VOLUME_REST_FLOOR_M", "2.5e-5"))
            fit = {}
            for name, d in clearances(bodies).items():
                if np.isfinite(d):
                    fit[name] = max(floor, share * max(d, 0.0))
            self.soft_volume_rest_fit = fit
            if fit:
                self.counts["soft_volume_rest_fit"] = len(fit)
        if report["pairs"] or report.get("merged"):
            self.soft_overlap_inset = report
            self.notes.append(
                f"{report['pairs']} pair(s) of volume deformables started interpenetrating (deepest "
                f"{report['max_overlap_m'] * 1e3:.3f} mm; SuperDex rests soft on soft at or inside the surface): "
                f"{len(moved)} inset just clear (largest {max(moved and report['bodies'].values() or [0]) * 1e3:.3f} mm)"
                + (f"; left overlapping (too deep): {report['too_deep']}" if report["too_deep"] else ""))
        return pq, rest

    def _volume_deformable(self, path, parts, pq, rest, spec) -> bool:
        from pxr import Gf, UsdGeom, UsdPhysics, Vt

        tets = self._tets_of(parts)
        if not len(tets):
            return False
        local = -np.ones(int(self.model.particle_count), np.int64)
        local[parts] = np.arange(len(parts))
        tl = local[tets]
        tm = UsdGeom.TetMesh.Define(self.stage, path)
        tm.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pq[parts].astype(np.float32)))
        tm.CreateTetVertexIndicesAttr([Gf.Vec4i(*map(int, t)) for t in tl])
        tm.GetSurfaceFaceVertexIndicesAttr().Set(UsdGeom.TetMesh.ComputeSurfaceFaces(tm))
        p = pq[parts]
        tm.CreateExtentAttr([tuple(map(float, p.min(0))), tuple(map(float, p.max(0)))])
        tm.CreateDisplayColorAttr(self._deformable_color(spec))
        prim = tm.GetPrim()
        prim.AddAppliedSchema("OmniPhysicsDeformableBodyAPI")
        prim.AddAppliedSchema("OmniPhysicsVolumeDeformableSimAPI")
        from pxr import Sdf

        prim.CreateAttribute("omniphysics:restShapePoints", Sdf.ValueTypeNames.Point3fArray).Set(
            Vt.Vec3fArray.FromNumpy(rest[parts].astype(np.float32)))
        prim.CreateAttribute("omniphysics:restTetVtxIndices", Sdf.ValueTypeNames.Int4Array).Set(
            [Gf.Vec4i(*map(int, t)) for t in tl])
        # Bind pose = rest shape (fixer 7d, 2026-11-14). omni.physx 110.4 embeds the rest shape in the bind pose; with
        # none it takes the START points and rescales the rest shape uniformly by maxextent(points)/maxextent(rest), so
        # a body exported (or goal-written) bent, coiled or folded came back as its rest shape shrunk to that size (a
        # folded wrist weight x0.549, J 0.16; a coiled tube at 0.48 of its volume). The rest shape is unchanged.
        prim.AddAppliedSchema("OmniPhysicsDeformablePoseAPI:default")
        prim.CreateAttribute("deformablePose:default:omniphysics:points", Sdf.ValueTypeNames.Point3fArray).Set(
            Vt.Vec3fArray.FromNumpy(rest[parts].astype(np.float32)))
        prim.CreateAttribute("deformablePose:default:omniphysics:purposes", Sdf.ValueTypeNames.TokenArray).Set(
            ["bindPose"])
        self.counts["volume_bind_pose"] += 1
        UsdPhysics.CollisionAPI.Apply(prim)
        mat = getattr(spec, "material", None)
        self._deformable_offsets(prim, 1e-3)  # a volume's surface is its boundary: a thin layer, not a radius
        fit = getattr(self, "soft_volume_rest_fit", {}).get(getattr(spec, "name", None))
        if fit is not None:
            from pxr import Sdf as _Sdf

            r0 = float(prim.GetAttribute("physxCollision:restOffset").Get())
            c0 = float(prim.GetAttribute("physxCollision:contactOffset").Get())
            r = min(r0, float(fit))
            prim.GetAttribute("physxCollision:restOffset").Set(r)
            prim.GetAttribute("physxCollision:contactOffset").Set(c0 - 2.0 * (r0 - r))
        dm = self._deformable_material(f"{path}_physics_material",
                                       young=float(getattr(mat, "young", 5.0e4) or 5.0e4),
                                       poisson=min(0.49, float(getattr(mat, "poisson", 0.3) or 0.3)),
                                       density=float(getattr(mat, "density", 60.0) or 60.0),
                                       friction=float(getattr(mat, "friction", 0.6) or 0.6))
        self._bind_deformable_material(prim, dm)
        self.counts["tetrahedra"] += len(tl)
        return True

    # .................................................. cameras and look
    def _cameras(self) -> None:
        from pxr import Gf, UsdGeom

        from robosimstudio.solvers.render.rtx import _usd_camera_matrix, usd_film_back

        cams = getattr(self.sim, "cameras", ())
        cams = cams() if callable(cams) else cams
        if not cams:
            return
        UsdGeom.Scope.Define(self.stage, f"{ROOT}/Cameras")
        self.camera_names = []
        for spec in cams:
            try:
                world = spec.pose_on_body(self.body_q)
            except Exception:  # noqa: BLE001
                world = spec.pose_on_body(None)
            path = self.names(f"{ROOT}/Cameras", spec.name, "camera")
            cam = UsdGeom.Camera.Define(self.stage, path)
            film = usd_film_back(spec)
            cam.CreateFocalLengthAttr(film["focal_length"])
            cam.CreateHorizontalApertureAttr(film["horizontal_aperture"])
            cam.CreateVerticalApertureAttr(film["vertical_aperture"])
            cam.CreateHorizontalApertureOffsetAttr(film["horizontal_aperture_offset"])
            cam.CreateVerticalApertureOffsetAttr(film["vertical_aperture_offset"])
            cam.CreateClippingRangeAttr(Gf.Vec2f(float(spec.near), max(float(spec.far), 100.0)))
            UsdGeom.Xformable(cam).AddTransformOp().Set(Gf.Matrix4d(*_usd_camera_matrix(np.asarray(world)).flatten().tolist()))
            cam.GetPrim().SetCustomDataByKey("rss:resolution", Gf.Vec2i(int(spec.width), int(spec.height)))
            self.camera_names.append(spec.name)

    def _look(self) -> None:
        from pxr import Gf, UsdGeom, UsdLux

        from robosimstudio.solvers.render import rtx

        look = getattr(self.sim, "look", None)
        cell = None
        try:
            from robosimstudio.scene.registry import find_cell

            cell = find_cell(self.sim.scene.handles.scene_name)
        except Exception:  # noqa: BLE001
            pass
        center = tuple(float(v) for v in getattr(cell, "center", (0.0, 0.0, 0.0))[:2]) if cell is not None else (0.0, 0.0)
        key = float(getattr(look, "key_intensity", None) or 1.0)
        ambient = getattr(look, "ambient", None)
        ambient = float(np.mean(ambient)) if ambient is not None else 0.3
        if self.opts.include_lights:
            if getattr(look, "environment", None) == "lab":
                rtx._add_lab_lights(self.stage, center=center, surface_z=self.surface_z,
                                    environment_map=getattr(look, "environment_map", "") or "", key=key, ambient=ambient)
            else:
                dome = UsdLux.DomeLight.Define(self.stage, f"{ROOT}/Lights/dome")
                dome.CreateIntensityAttr(1000.0 * ambient / 0.3)
                env_map = getattr(look, "environment_map", "") or ""
                if env_map:
                    dome.CreateTextureFileAttr(rtx._environment_map_path(env_map))
                    dome.CreateTextureFormatAttr(UsdLux.Tokens.latlong)
                sun = UsdLux.DistantLight.Define(self.stage, f"{ROOT}/Lights/key")
                sun.CreateIntensityAttr(3000.0 * key)
                sun.CreateAngleAttr(1.0)
                d = np.asarray(getattr(look, "light_direction", None) or (0.3, 0.2, -1.0), float)
                d /= np.linalg.norm(d)
                # A distant light shines down its -Z.
                q = _quat_from_two([0.0, 0.0, -1.0], d)
                UsdGeom.Xformable(sun).AddOrientOp().Set(_quat_xyzw_to_gf(q))
                for i, (fd, fi) in enumerate(getattr(look, "fill_lights", None) or ()):
                    fill = UsdLux.DistantLight.Define(self.stage, f"{ROOT}/Lights/fill_{i}")
                    fill.CreateIntensityAttr(3000.0 * float(fi))
                    fd = np.asarray(fd, float) / np.linalg.norm(fd)
                    UsdGeom.Xformable(fill).AddOrientOp().Set(_quat_xyzw_to_gf(_quat_from_two([0, 0, -1.0], fd)))
        scenery = getattr(look, "scenery", None)
        if self.opts.include_scenery and scenery:
            try:
                from robosimstudio.core.render.scenery import get_scenery

                builder = get_scenery(scenery) if isinstance(scenery, str) else scenery
                builder(rtx._StageKit(self.stage, self.library, cell=cell, surface_z=self.surface_z))
            except Exception as exc:  # noqa: BLE001
                self.notes.append(f"scenery {scenery!r} not exported: {exc}")

    # .................................................. assets
    def _localize_assets(self) -> None:
        """Copy every file the stage references into ``textures/`` and point at it relatively."""
        from pxr import Sdf

        tex_dir = self.out / "textures"
        copied: dict[str, str] = {}
        for prim in self.stage.Traverse():
            for attr in prim.GetAttributes():
                if attr.GetTypeName() != Sdf.ValueTypeNames.Asset:
                    continue
                val = attr.Get()
                if not val or not val.path:
                    continue
                src = Path(val.resolvedPath or val.path)
                if not src.is_absolute() or not src.exists():
                    if not (self.out / val.path).exists():
                        self.notes.append(f"missing asset {val.path!r} on {prim.GetPath()}")
                    continue
                if self.out in src.parents:
                    rel = src.relative_to(self.out).as_posix()
                else:
                    rel = copied.get(str(src))
                    if rel is None:
                        tex_dir.mkdir(exist_ok=True)
                        h = hashlib.sha1(str(src).encode()).hexdigest()[:8]
                        dst = tex_dir / f"{src.stem}_{h}{src.suffix}"
                        shutil.copy2(src, dst)
                        rel = dst.relative_to(self.out).as_posix()
                        copied[str(src)] = rel
                attr.Set(Sdf.AssetPath(f"./{rel}"))
        self.counts["assets_copied"] = len(copied)

    # .................................................. manifest
    def _manifest(self) -> dict[str, Any]:
        rss_rev = ""
        try:
            import robosimstudio

            repo = Path(robosimstudio.__file__).resolve().parents[1]
            rss_rev = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True,
                                     timeout=10).stdout.strip()
        except Exception:  # noqa: BLE001
            pass
        names = []
        try:
            names = list(self.sim.names())
        except Exception:  # noqa: BLE001
            pass
        manifest = {
            "schema": SCHEMA,
            "stage": self.stage_path.name,
            "up_axis": "Z",
            "meters_per_unit": 1.0,
            "physics_hz": self.physics_hz,
            "solver": str(self.opts.solver_type or "TGS").upper(),
            "gpu_capacities": getattr(self, "gpu_capacities", {}),
            "fully_pinned_deformables": sorted(getattr(self, "fully_pinned", [])),
            "cloth": getattr(self, "cloth_report", {}),
            "soft_rest_fit": getattr(self, "soft_rest_fit", {}),
            "escaped_deformables": getattr(self, "escaped_deformables", {}),
            "rope_bodies": sorted(getattr(self, "rope_bodies", set())),
            "rods": getattr(self, "rods", {}),
            "joint_targets": getattr(self, "joint_targets", {}),
            "joint_friction_efforts": getattr(self, "joint_friction_efforts", {}),
            # bodies RoboSimStudio's settle threw out of the scene (exported as built), with how far: a twin defect
            "escaped_bodies": {self.body_path.get(i, str(i)): m for i, m in getattr(self, "escaped", {}).items()},
            "soft_overlap_inset": getattr(self, "soft_overlap_inset", {}),
            "soft_volume_rest_fit_m": {k: round(float(v), 7) for k, v in getattr(self, "soft_volume_rest_fit", {}).items()},
            "world": self.opts.world,
            "robosimstudio_rev": rss_rev,
            "counts": dict(self.counts),
            "articulations": self.articulation_roots,
            "joints": self.joint_paths,
            "cameras": getattr(self, "camera_names", []),
            "objects": names,
            "body_poses_xyz_xyzw": self.body_poses,
            # rss-mechanism/1 descriptors: joins and snaps between two parts (/root/Mechanisms/<name>)
            "mechanisms": getattr(self, "mechanism_descriptors", []),
            # the rss_mechanisms runtime controller version the descriptors target
            "mechanisms_runtime": _mechanisms_runtime_version(),
            # what RoboSimStudio's runtime had each one in when the stage was written (the stage starts it initial)
            "mechanism_states_at_export": getattr(self, "mechanism_states_at_export", {}),
            "unsupported": dict(self.unsupported),
            "particle_sets": self._particle_sets_manifest(),
            "notes": self.notes,
            "options": dataclasses.asdict(self.opts),
            "versions": _version_stamp(self.counts),
        }
        (self.out / "manifest.json").write_text(json.dumps(manifest, indent=2))
        return manifest


def _mechanisms_runtime_version() -> str:
    try:
        import rss_mechanisms

        return str(rss_mechanisms.__version__)
    except Exception:  # noqa: BLE001 - the controller package is optional here
        return "0.2.0"


def export_sim(sim, out_dir: str | Path, options: ExportOptions | None = None) -> dict[str, Any]:
    """Write ``sim``'s current state to ``out_dir`` as an Isaac-loadable USD stage plus ``manifest.json``."""
    return _Exporter(sim, Path(out_dir), options or ExportOptions()).run()


def _version_stamp(counts) -> dict:
    """What produced this export, and which version-specific workarounds it applied (2026-11-06). The workarounds are
    tuned to the Isaac/PhysX the delivery gates run (6.2, GPU dynamics, TGS); a different version must re-check them."""
    import os
    here = Path(__file__).resolve().parent
    fp = {}
    for f in ("usd_export.py", "isaac_check.py", "grain_check.py", "roundtrip.py", "validate.py"):
        try:
            fp[f] = hashlib.sha256((here / f).read_bytes()).hexdigest()[:16]
        except OSError:
            pass
    return {
        "exporter_sha256_16": fp,
        "gates_target": {"isaac_sim": "6.2.0", "physx_pipeline": "GPU", "solver": "TGS"},
        "workarounds": {
            "articulation_link_break_limits": {
                "applied_to_joints": int(counts.get("articulation_link_break_limits_scaled", 0)),
                "why": "PhysX (Isaac 6.2, GPU, TGS) sums a maximal joint's force over position iterations when a body "
                       "is an articulation link; breakForce/breakTorque scaled by that count, physical limit in "
                       "customData rss:break_force_n / rss:break_torque_nm",
            },
            "screw_host_filter": {"applied_to_screws": int(counts.get("screw_host_filtered", 0))},
            "screw_light_stiffening": {"applied_to_screws": int(counts.get("screws_light_stiffened", 0)),
                                       "below_axial_inertia": SCREW_LIGHT_INERTIA, "iterations": SCREW_LIGHT_ITERATIONS,
                                       "carrier_min_inertia": SCREW_CARRIER_MIN_INERTIA},
            "soft_rest_cap_m": os.environ.get("RSS_SOFT_REST_CAP_M", "default"),
            "soft_rest_fit": {"applied_to_deformables": int(counts.get("soft_rest_offset_fitted", 0)),
                              "share": os.environ.get("RSS_SOFT_REST_FIT_SHARE", "0.45"),
                              "min_m": os.environ.get("RSS_SOFT_REST_MIN_M", "1e-4"),
                              "enabled": os.environ.get("RSS_SOFT_REST_FIT", "1") != "0"},
        },
    }
