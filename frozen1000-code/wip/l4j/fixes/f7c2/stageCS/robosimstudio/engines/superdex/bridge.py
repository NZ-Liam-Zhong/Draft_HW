# SPDX-License-Identifier: Apache-2.0
"""The co-simulation bridge: one SuperDex scene per world of one host island.

What happens per control step, in order, all outside the CUDA graph:

1. This control step's Newton body poses are read for every mirrored shape --
   directly off the state by default, since the tick runs after the substeps
   and zero-lag coupling is worth one small device read; ``pose_source=
   "snapshot"`` trades a control period of staleness for the free batched
   host copy instead.
2. The mirrors are driven through those poses across ``substeps`` internal
   SuperDex steps, linearly interpolated -- the engine derives surface
   velocity from consecutive transforms, so interpolation is what friction
   sees as a sweep rather than a teleport. A pin that rides a body
   (:meth:`SuperdexBridge.ride`) is swept with them.
3. The deformed vertex positions are read back zero-copy, velocities are
   finite-differenced (SuperDex exposes no per-node velocity getter), and both
   Newton states' ``particle_q``/``particle_qd`` ranges are assigned -- both,
   so the substep double-buffer swap can never resurrect a stale copy.

The bridge is built from the finalized ``newton.Model`` plus a JSON-able
recipe (the manifest's host-island record), never from specs or entities --
the same construction the repro runner performs, so live and replayed scenes
share one build path.

A replicated model (``recipe["num_worlds"] > 1``) gets **one scene per world**,
each solved on its own: world ``w``'s actors, mirrors, pins and rest state all
live in ``scenes[w]``, and the tick steps every scene in turn. This is what
keeps a wave's physics the serial physics -- see :class:`SuperdexBridge`.
"""

from __future__ import annotations

import logging
import os
import warnings
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from itertools import repeat
from pathlib import Path
from typing import Any, ClassVar

import numpy as np

from robosimstudio.core.math import quat_to_mat
from robosimstudio.engines.cosim import CosimRig
from robosimstudio.engines.feedback import WrenchAccumulator
from robosimstudio.engines.geometry import actor_builder, actor_geometry, builders_for, register_actor_builder
from robosimstudio.engines.pose import compose, lerp_pose

from .mirror import build_mirror_actors

__all__ = ["SuperdexBridge", "ensure_initialized"]

log = logging.getLogger(__name__)

_ENGINE = {"threads": None}
"""Process-global engine state: the worker-thread count ``initialize`` ran with."""

_FOREIGN = -2
"""``contact_points``' body index for a side this island cannot name."""

_CONTACT_VECTORS = ("pos", "normal", "force", "v_soft", "v_other")


def _implicit_ridden_contact() -> bool:
    """Kill switch ``ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit``: a ridden stand-in's soft contact back on the ramped path."""
    return os.environ.get("ROBOSIMSTUDIO_RIDDEN_CONTACT", "implicit").strip().lower() != "explicit"


def _no_contacts(n: int = 0) -> dict[str, np.ndarray]:
    """The columns :meth:`SuperdexBridge.contact_points` returns, uninitialised."""
    out: dict[str, np.ndarray] = {name: np.empty((n, 3), dtype=np.float64) for name in _CONTACT_VECTORS}
    out["area"] = np.empty(n, dtype=np.float64)
    out["gap"] = np.empty(n, dtype=np.float64)
    out["body"] = np.empty(n, dtype=np.int64)
    return out


def _handle_value(actor) -> int:
    """An actor's engine handle as a plain int, the way ``pin_nodes`` takes it."""
    get_handle = getattr(actor, "get_handle", None)
    handle = get_handle() if callable(get_handle) else actor
    return int(handle.value)


def ensure_initialized(threads: int = -1):
    """Import and initialize SuperDex once per process; return the module.

    ``initialize``/``shutdown`` are process-global and thread-affine, and a
    shutdown from the wrong thread aborts -- so nothing here ever calls
    ``shutdown``; the process exit releases the engine. The first caller's
    thread count wins and later differing requests are logged rather than
    honoured, which is the honest reading of a process-global knob.

    Raises:
        ImportError: Naming the ``[superdex]`` extra when the wheel is absent.
    """
    try:
        import superdex.physics as physics
    except ImportError as error:
        raise ImportError(
            "the 'superdex' backend needs the superdex-physics wheel: install the [superdex] extra "
            "(uv sync --extra superdex), or [cpu] on a machine without a GPU, where SuperDex serves every "
            "cloth, bag, rope and soft body (pip install 'robosimstudio[cpu]'). It ships for Python 3.12 only."
        ) from error
    if not physics.is_initialized():
        # -1 is every core: right for one process, but several on one host (a batch of pages) then each start a
        # full pool and oversubscribe the CPU. ROBOSIMSTUDIO_SUPERDEX_THREADS caps the default for this process.
        env_threads = os.environ.get("ROBOSIMSTUDIO_SUPERDEX_THREADS", "").strip()
        if int(threads) == -1 and env_threads.lstrip("-").isdigit():
            threads = int(env_threads)
        physics.initialize(num_worker_threads=int(threads))
        _ENGINE["threads"] = int(threads)

        def _forward(channel, tag, message, code):
            del code
            level = logging.WARNING if "WARN" in str(channel).upper() else logging.ERROR
            if "INFO" in str(channel).upper() or "VERBOSE" in str(channel).upper():
                level = logging.DEBUG
            log.log(level, "superdex[%s]: %s", tag, message)

        physics.set_log_callback(_forward)
    elif _ENGINE["threads"] is not None and int(threads) != _ENGINE["threads"]:
        log.debug("superdex already initialized with %d worker threads; ignoring %d", _ENGINE["threads"], threads)
    return physics


def _root_matrix(actor) -> tuple[np.ndarray, np.ndarray]:
    """``(R, t)`` of an actor's root transform: local -> its scene's world."""
    root = actor.get_root_transform()
    x, y, z, w = (float(v) for v in root.rotation.tolist())
    rot = np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )
    return rot, np.asarray(list(root.translation), float)


# **A shell's contact surface is a cloud of spheres**, not its triangles. SuperDex
# tests the colliding shell's per-triangle quadrature samples (``contact_element_type``)
# against spheres of ``particle_radius`` on the collider's samples, which are its
# *vertices* unless ``collider_triangle_element_type`` says otherwise. On a cell much
# wider than the radius that is a sparse bed of beads: a sample misses them, or meets
# one off-centre and slides into the gap. Two 1 mm cards (R 0.5 mm) one over the
# other, shifted by a third of a cell, held apart only up to these cell edges
# (``f7c2/stack/rig/sc.py``, scan2): default 5R (P1Q3 on vertices), P1Q6 5-6R,
# P1Q7 8-10R, P1Q12 12R, P1Q16 12R (16R half-held); the same multiples at R 1 mm.
# Separate shells meet through the same test, so stacked cards of one sheet and a
# bag's two layers alike fell coincident at the engine's sampling on 17 mm / 14.5 mm
# cells (8b05e381, fc14daef), whatever the radius or self_contact said. So: a shell
# whose cell is wider than the default's reach gets matching P1Q12 samples on both
# sides, and one wider than that is reported with the cells it would need.
_SAMPLE_REACH = {"DEFAULT": 5.0, "P1Q1": 3.0, "P1Q3": 5.0, "P1Q6": 5.0, "EXPERIMENTAL_P1Q7": 8.0,
                 "EXPERIMENTAL_P1Q12": 12.0, "EXPERIMENTAL_P1Q16": 12.0}
"""Largest cell edge, in particle radii, at which a shell's samples held a shifted card (measured, see above)."""


def _shell_contact_samples(physics, shell_params, params, rest, tris, name) -> str | None:
    """Pick a shell's contact sampling from its cell and radius; return the element type set, if any.

    ``contact_samples`` on the params names an ``ActorBoundaryElementType`` outright
    (both sides); unstated, the engine default stays wherever it reaches the cell.
    ``ROBOSIMSTUDIO_SHELL_SAMPLES=0`` keeps the engine default everywhere.
    """
    radius = float(shell_params.point_cloud_collider.radius)
    tri = np.asarray(tris, dtype=np.int64).reshape(-1, 3)
    if radius <= 0.0 or not len(tri):
        return None
    pts = np.asarray(rest, dtype=np.float64).reshape(-1, 3)
    edges = np.concatenate([pts[tri[:, 1]] - pts[tri[:, 0]], pts[tri[:, 2]] - pts[tri[:, 1]], pts[tri[:, 0]] - pts[tri[:, 2]]])
    cell = float(np.median(np.linalg.norm(edges, axis=1)))
    stated = params.get("contact_samples")
    if stated is not None:
        chosen = str(stated).upper()
    elif os.environ.get("ROBOSIMSTUDIO_SHELL_SAMPLES", "1") == "0" or cell <= _SAMPLE_REACH["DEFAULT"] * radius:
        return None
    else:
        chosen = "EXPERIMENTAL_P1Q12"
    element = _named(physics.ActorBoundaryElementType, chosen, "contact_samples")
    shell_params.contact_element_type = element
    shell_params.point_cloud_collider.collider_triangle_element_type = element
    reach = _SAMPLE_REACH.get(chosen, 12.0)
    log.info("shell %r: cell %.1f mm = %.1f particle radii -> contact samples %s on both sides", name, cell * 1e3, cell / radius, chosen)
    if cell > reach * radius:
        log.warning(
            "shell %r: cell %.1f mm is %.0f particle radii (%.2f mm); its contact samples (%s) hold a layer "
            "against another only up to %.0f radii, so layers and bodies resting on it can pass through. "
            "Refine its cells about %.1fx (or state a radius from the real thickness that covers them).",
            name, cell * 1e3, cell / radius, radius * 1e3, chosen, reach, cell / (reach * radius),
        )
    return chosen


def _root_reader(actor):
    """Node positions in the scene's world frame through an actor's root as it stands.

    A shell's root is its centroid (:meth:`SuperdexBridge.build_shell`); a skinned soft body's moves.
    Read at every call, a shell's too, though nothing moves it now: held from the build, the
    ``01_cloth/02_engines`` towel's read went from 13 to 5.6 us a control step, where the tick's
    2.1-2.3 ms and the control step's 6.6-6.9 ms are inside their run-to-run spread either way
    (``c4_root.py``, five runs each, GPU 6), and a root moved later would have read stale.
    """

    def read() -> np.ndarray:
        rot, t = _root_matrix(actor)
        local = np.asarray(actor.get_node_positions_local(), dtype=np.float64).reshape(-1, 3)
        return local @ rot.T + t

    return read


def _named(enum: Any, name: str, option: str) -> Any:
    """The member of one of the engine's enums that ``name`` spells, in any case.

    An unknown name is refused with the names there are, not a bare
    ``AttributeError`` from deep inside the build. ``COUNT`` is the enum's own
    sentinel, not an option.
    """
    members = {key: value for key, value in enum.__members__.items() if key != "COUNT"}
    member = members.get(str(name).upper())
    if member is None:
        raise ValueError(f"superdex {option} {name!r} is not one of {', '.join(k.lower() for k in members)}")
    return member


def _contact_params(physics, params: dict, *, penalty: float, friction: float, padding: float) -> Any:
    """One actor's SuperDex ``ContactParams`` from its host params.

    The three figures every builder always stated, plus the three the engine's
    defaults were silently deciding. Each of those is ``None`` unless the
    entity states it, and ``None`` keeps the engine's own value, so a spec that
    says nothing builds exactly what it built before.

    * ``contact_threshold`` -- ``penalty_threshold_default`` [m], the distance
      at which the penalty *starts*. **The collider's value governs the pair**
      (measured: a free block on a static box rests 0.98 mm up with the
      threshold set on the block, 0.000 mm with it set on the box). The
      engine's 1 mm is a stand-off, and a connector with 0.15 mm of clearance
      in its jack is pressed by every wall at once -- 250 N of phantom grip.
    * ``contact_smoothing`` -- ``penalty_smoothing_half_distance`` [m].
    * ``friction_falloff`` -- ``friction_falloff_vel`` [m/s]: below it friction
      is proportional to slip speed, so there is no static friction at all.
    """
    contact = physics.ContactParams(
        penalty_coefficient=float(params.get("contact_penalty", penalty)),
        coulomb_friction_coefficient=float(params.get("friction", friction)),
        penalty_threshold_extra_padding=float(params.get("contact_padding", padding)),
    )
    for key, attr in (
        ("contact_threshold", "penalty_threshold_default"),
        ("contact_smoothing", "penalty_smoothing_half_distance"),
        ("friction_falloff", "friction_falloff_vel"),
    ):
        value = params.get(key)
        if value is not None:
            setattr(contact, attr, float(value))
    return contact


SOFT_COLLIDER_SMOOTHING_M = 1.0e-4
"""Cap [m] on ``penalty_smoothing_half_distance`` of a soft body that is a collider (an SDF) (dev/foam, 2026-11-07).

On a deformable SDF collider SuperDex starts the penalty **at the surface**: ``penalty_threshold_default`` and
``penalty_threshold_extra_padding`` have no effect there (measured, 019fe9aa's 74 x 156 x 6 mm foam pads stacked
on the bench: bit-identical pitch for a threshold of -1, 0, 0.2, 1, 2.3 and 4 mm, padding 0-3 mm, a collider-less
upper pad). Only the smoothing moves the contact, and it moves it *inside*: a resting pad sinks into the one below by
about 0.3-0.45 x the smoothing (0.2 mm: 0.05-0.09 mm, pitch 5.92-5.95 mm; 1 mm: 0.19-0.23 mm; 3 mm: 0.45-0.56 mm;
None = the engine's 5 mm: 0.67-0.85 mm, pitch 5.23 mm; 0: 0.0005 mm). So no authored stand-off survives the settle
and every stack packs at or inside the surface. Capped at 1e-4 m, 019fe9aa's stacks rest 0.023-0.049 mm deep (0.05-0.10
at its 0.2 mm), as still as before (worst drift 1.19 mm in 100 steps). A lower cap rests closer (2e-5 m: 8-15 um) but
is stiff at impact: 019fe9aa's near-stack top pad, wedged under a static shell, was left 4 mm up after the settle at
2e-5 and 5e-5 m and dropped 4.3 mm in the next 100 steps (a rest-gate failure); 1e-4 m left it 0.19 mm. Note a
15-pad drop from 2.2 mm gaps tunnelled one pad into another at every smoothing from 2e-5 to 2e-4 m but 0: author
stacks in contact, not apart. ``ROBOSIMSTUDIO_SOFT_COLLIDER_SMOOTHING`` overrides the cap; ``off`` keeps the stated value."""

_LOG = logging.getLogger(__name__)
_WARNED_THRESHOLD: set[str] = set()


def _soft_collider_smoothing() -> float | None:
    raw = os.environ.get("ROBOSIMSTUDIO_SOFT_COLLIDER_SMOOTHING", "").strip().lower()
    if raw in ("off", "none"):
        return None
    try:
        return float(raw) if raw else SOFT_COLLIDER_SMOOTHING_M
    except ValueError:
        return SOFT_COLLIDER_SMOOTHING_M


def _note_soft_threshold(name: str, params: dict) -> None:
    """Once per body: a soft body's contact_threshold / contact_padding sets no gap to another deformable."""
    if name in _WARNED_THRESHOLD:
        return
    _WARNED_THRESHOLD.add(name)
    stated = {k: params[k] for k in ("contact_threshold", "contact_padding") if params.get(k) is not None}
    _LOG.info(
        "soft body %r states %s: on SuperDex these set no gap between it and another deformable resting on it (a "
        "soft collider's contact starts at its surface). Stack soft bodies in contact, not apart.", name, stated)


WELD_COINCIDENCE = 1.0e-3
"""How close a node-to-node weld's two nodes must be at rest, as a fraction of the local node spacing.

The engine's deformable-to-deformable constraint has no rest offset: a gap at
rest is closed by the first step. Measured on a cable joined into a 15 x 15 x
10 mm lattice: the joined nodes leave at about 1.1 m/s per millimetre of gap
and the body is dragged about a third of it, so the 8.7-16.6 mm gaps a
nearest-node join used to accept launched the body's nodes at 21 m/s and moved
it 34 mm. Nodes built at one point sit 0.06 um apart (float32 rounding near
1 m), and a thousandth of the spacing -- 10 um on that lattice, 1 um on a 1 mm
mesh -- admits that rounding while capping the launch near 0.01 m/s. Under a
0.06 mm spacing it no longer would, so :data:`WELD_FLOAT32_ULPS` floors it.
"""

WELD_FLOAT32_ULPS = 4
"""The floor under :data:`WELD_COINCIDENCE`: float32 units in the last place of a pair's largest coordinate.

The rest layouts are float32 (Newton's ``particle_q``), so two nodes built at
one point can differ by the rounding of each coordinate -- at most one ULP per
axis, sqrt(3) ULPs across three. Measured on that joined cable and lattice at
eight placements (z up to 2.25 m, x and y off the bench centre): every joined
pair either equal or one ULP apart on one axis (0.0596 um at x = 0.6 m). Four
ULPs is 0.24 um at 0.95 m and 0.48 um past 1 m -- a launch of about 0.5 mm/s
at the 1.1 m/s per millimetre above -- where a purely relative tolerance
would refuse those coincident nodes on any mesh finer than 0.06 mm.
"""


class SuperdexBridge:
    """One SuperDex scene, its actors, and the per-control-step tick.

    Args:
        model: The finalized Newton model -- rest positions, tets, materials,
            shape geometry all come from here.
        recipe: The manifest's host-island record: ``island`` (name),
            ``gravity`` [3], ``actors`` (per deformable entity:
            ``{"name", "kind", "particle_start", "particle_count", "params"}``)
            and ``mirrors`` (per Newton shape:
            ``{"shape", "body", "two_way"}``; ``body: -1`` is world-fixed).
        substeps: SuperDex steps per control step.
        threads: Worker threads for ``initialize`` -- first caller wins.
        feedback: ``"auto"`` harvests contact wrenches for two-way mirrors;
            ``"off"`` never does.
        pose_source: ``"fresh"`` (default) or ``"snapshot"`` -- see the module
            docstring's step 1.
        mirror_friction_falloff: ``friction_falloff_vel`` [m/s] for every
            mirror -- the speed at which regularised friction reaches its
            Coulomb cap, below which a held object creeps. It reaches no
            contact while the mirrors are static: SuperDex then uses the
            deformable's falloff. See
            :func:`~robosimstudio.engines.superdex.mirror.build_mirror_actors`.
        mirror_smoothing: ``penalty_smoothing_half_distance`` [m] for every
            mirrored collider -- see :func:`build_mirror_actors`. The engine's
            own 5 mm lets a fingertip sit 2 mm inside a foam block; this
            defaults to the 0.5 mm at which it rests on the surface instead.
        mirror_threshold: ``penalty_threshold_default`` [m] for every mirror,
            or ``None`` for the engine's 1 mm stand-off. See
            :func:`build_mirror_actors`.
        mirror_padding: ``penalty_threshold_extra_padding`` [m] for every
            mirror, which the engine adds only against a point-cloud actor (a
            rod). 0 keeps the engine's own. See :func:`build_mirror_actors`.
        mirror_exact_boxes: Mirror boxes as exact ``BOX`` colliders, not SDFs.
        integration: The engine's time integrator by name (``"bdf2"``...), or
            ``None`` for its backward Euler. See ``SolverSuperdex.open``.

    **Actor builders.** Each recipe actor is built by whatever
    :func:`~robosimstudio.engines.geometry.register_actor_builder` holds for
    ``("superdex", kind)``, called as ``build(bridge, record, particle_q,
    tet_indices, tet_materials)``. This bundle registers ``tet`` and ``shell``
    (:attr:`BUILDERS`); a domain pack that ships another kind registers its own
    from the pack, and the lookup imports the packs before it refuses a kind. A
    builder returns the actor's entry -- ``name``, ``actor``, ``read`` (a
    callable giving the nodes' world positions ``[count, 3]``), ``start``,
    ``count`` and ``prev`` (the rest positions, in the engine's precision) --
    and may use what the bridge offers every builder: :attr:`physics`,
    :attr:`model`, :attr:`recipe`, :meth:`scene_of`, :meth:`actor_root`,
    :meth:`root_reader`, :meth:`contact_params`, :meth:`build_shell` (the shell
    builder, under a kind's own defaults), and :attr:`actors`, the entries built
    before it (each stamped with its ``entity`` and ``world``).

    **One scene per world.** A replicated model superimposes its worlds at the
    origin, which is right for Newton -- its broadphase pairs within a world --
    and impossible in one host scene, which has no world axis to pair within:
    sixteen sponges and sixteen grippers at the same coordinates are one pile.
    The first cut laid the worlds out ten metres apart in a single scene, and
    that had a subtler cost than the offsets it needed on every read and write:
    **one scene is one Newton solve**, with one iteration cap
    (``non_linear_solver.max_iter``, 4 by default and ``STOPPED`` at it on
    every contact step) and one line search shared by every world's contacts.
    Per-world accuracy therefore fell with the world count -- the same recorded
    grasp of a 9 g sponge, mirrors at 1 mm/s friction falloff, held 4/4 at four
    worlds, 8/8 at eight and 3/12 at twelve; raising the cap to 48 held 12/12 at
    36 ms per world-step, slower than the serial 28 ms. Each world now has its
    own scene and therefore serial's own four iterations, so what a wave
    measures about a grasp is what the serial env measures, and a world's
    divergence is that world's alone. The cost is ``W`` solves per control step
    instead of one larger one, and they run side by side (see ``_lanes``):
    twelve worlds of a surface-preparation scene step in 110 ms against the shared scene's
    113 ms, and 320 ms with the lanes stepped one after another. The engine
    keeps every scene's state resident and hands out handles that are unique
    across scenes.
    """

    def __init__(
        self,
        model: Any,
        recipe: dict,
        *,
        substeps: int = 1,
        threads: int = -1,
        feedback: str = "auto",
        pose_source: str = "fresh",
        mirror_smoothing: float = 5.0e-4,
        mirror_friction_falloff: float = 1.0e-2,
        mirror_threshold: float | None = None,
        mirror_padding: float = 0.0,
        mirror_exact_boxes: bool = True,
        linear_solver: str | None = None,
        preconditioner: str | None = None,
        newton_iterations: int | None = None,
        linear_iterations: int | None = None,
        integration: str | None = None,
    ) -> None:
        physics = ensure_initialized(threads)
        self.physics = physics
        self.model = model
        self.recipe = recipe
        self.substeps = max(1, int(substeps))
        self.feedback = str(feedback)
        self.pose_source = str(pose_source)
        self.mirror_smoothing = float(mirror_smoothing)
        self.mirror_friction_falloff = float(mirror_friction_falloff)
        self.mirror_threshold = None if mirror_threshold is None else float(mirror_threshold)
        self.mirror_padding = float(mirror_padding)
        self.mirror_exact_boxes = bool(mirror_exact_boxes)
        self.num_worlds = max(1, int(recipe.get("num_worlds", 1)))
        self.rig: CosimRig | None = None  # built once the mirrors are known
        self._diverged_logged: set[int] = set()
        self._diverged_worlds: list[bool] = [False] * self.num_worlds
        self._mirror_bodies: dict[int, int] | None = None  # actor handle -> newton body
        island = recipe.get("island", "soft")
        gravity = [float(v) for v in recipe.get("gravity", (0.0, 0.0, -9.81))]
        self.scenes: list[Any] = []
        """One engine scene per world, indexed by world. See the class docstring."""
        for world in range(self.num_worlds):
            scene = physics.create_scene(f"rss:{island}" if self.num_worlds == 1 else f"rss:{island}#w{world}")
            scene.set_gravity(gravity)
            self._tune_solver(scene, linear_solver, preconditioner, newton_iterations, linear_iterations, integration)
            self.scenes.append(scene)
        # One lane per world at tick time: a world's mirrors are posed and its
        # scene stepped on a thread of its own. Both calls release the GIL, and
        # the engine's solves overlap -- twelve surface-preparation scenes step in
        # 22 ms side by side against 106 ms one after another (each scene's
        # solve is small and leaves the engine's own worker pool mostly idle).
        self._lanes = (
            ThreadPoolExecutor(max_workers=self.num_worlds, thread_name_prefix="superdex")
            if self.num_worlds > 1
            else None
        )
        self.actors: list[dict] = []
        self._actors_per_world: dict[int, int] = {}
        for record in recipe.get("actors", ()):
            world = int(record.get("world", 0))
            self._actors_per_world[world] = self._actors_per_world.get(world, 0) + 1
        particle_q = model.particle_q.numpy()
        tet_indices = model.tet_indices.numpy().reshape(-1, 4) if model.tet_count else np.zeros((0, 4), np.int64)
        tet_materials = model.tet_materials.numpy() if model.tet_count else np.zeros((0, 3))
        for record in recipe.get("actors", ()):
            kind = str(record.get("kind", "tet"))
            build = actor_builder("superdex", kind)
            if build is None:
                raise NotImplementedError(
                    f"superdex actor kind {kind!r} for {record.get('name')!r} is not built here; "
                    f"this engine builds {builders_for('superdex')}. "
                    "Reading a kind off the model is engines.geometry.register_actor_kind; building it on "
                    "this engine is engines.geometry.register_actor_builder('superdex', kind, build)."
                )
            entry = build(self, record, particle_q, tet_indices, tet_materials)
            # Stamped here rather than in each builder: which entity an actor is
            # and which world it belongs to are properties of the *record*, and
            # every builder agreeing to copy two fields is that many chances to
            # disagree. ``name`` stays whatever the builder made it -- it is what
            # the engine shows in a log -- and the lookup below uses these.
            entry.setdefault("entity", str(record.get("entity", record.get("name", ""))))
            entry["world"] = int(record.get("world", 0))
            self.actors.append(entry)

        self.welds: list[Any] = []
        """The engine constraints that join one actor's nodes to another's -- see :meth:`_build_welds`."""
        self._build_welds()

        # Which deformables a mirror can possibly touch. A replicated model's
        # worlds are separate scenes, so a collider in world 3 against the
        # sponge in world 7 is not even a pair the engine knows, and the wrench
        # harvest below would otherwise ask it ``mirrors x actors`` times a step
        # -- at twelve worlds, 33 thousand engine calls a step of which eleven
        # twelfths are known zero.
        self.actors_by_world: dict[int, list[dict]] = {}
        for entry in self.actors:
            self.actors_by_world.setdefault(int(entry["world"]), []).append(entry)

        # Per-sample contact records, for a caller that needs to know WHERE a
        # deformable is being pressed and not only how hard. Registered here
        # rather than on demand because a query must be live BEFORE the step
        # that fills it: a lazy first call would read a step that computed
        # none, which is a zero that looks like an answer. Measured free --
        # 1.0-1.5 ms/step with it and 1.6 ms without, inside one scene's own
        # run-to-run spread.
        for entry in self.actors:
            actor = entry["actor"]
            if actor.is_query_supported(physics.QueryType.CONTACT_POINTS):
                actor.register_query(physics.QueryType.CONTACT_POINTS)
                entry["contacts"] = actor.get_contact_points_world

        self.mirrors = build_mirror_actors(
            physics,
            self.scenes,
            model,
            shapes=list(recipe.get("mirrors", ())),
            contact_smoothing=self.mirror_smoothing,
            friction_falloff=self.mirror_friction_falloff,
            contact_threshold=self.mirror_threshold,
            contact_padding=self.mirror_padding,
            exact_boxes=self.mirror_exact_boxes,
            dynamic=self._dynamic_bodies(model, list(recipe.get("mirrors", ()))),
        )
        if any(m.dynamic for m in self.mirrors):
            # A dynamic mirror meets the deformables only: the rigid solver already has every rigid contact it makes.
            for scene in self.scenes:
                scene.enable_layer_contact_symmetric("mirror:dynamic", "mirror", False)
                scene.enable_layer_contact_symmetric("mirror:dynamic", "mirror:dynamic", False)
            # Its static stand-in touches nothing until it is switched to (:meth:`_settle_ridden`).
            for mirror in self.mirrors:
                if mirror.twin is not None:
                    self._contacts_of(mirror.twin, mirror.world, False)
        self._moving_bodies = sorted({m.body for m in self.mirrors if m.moving})
        self.rig = CosimRig(self._moving_bodies, substeps=self.substeps, pose_source=self.pose_source)
        self._rest_state: list | None = None  # one captured state per scene
        self._pins: dict[int, list] = {}
        self._pin_world: dict[int, int] = {}
        """Which world each pin was made for, so re-aiming one needs no argument."""
        self._riders: dict[int, tuple[int, np.ndarray]] = {}
        """Pin -> ``(Newton body, its nodes' targets [n, 3] in that body's frame)``: the pins the tick aims."""
        self._rider_prev: dict[int, np.ndarray] = {}
        """Each ridden body's pose at the end of the last tick: where this tick's sweep starts."""
        self._pin_seq = 0
        self._books()

        # Contact-wrench feedback: for every two-way *moving* mirror, the force
        # the deformables exert on it is harvested per pair and handed back as
        # a Newton ``body_f`` wrench -- (force, torque) about the body's COM,
        # world frame, applied by the solver's rigid_force stage across the
        # NEXT control step's substeps. A zero-order hold with one step of lag,
        # which is what an eager-phase coupling can honestly offer.
        self.feedback_enabled = (
            self.feedback != "off"
            and any(m.two_way and m.moving for m in self.mirrors)
            and int(getattr(model, "body_count", 0)) > 0
        )
        self.apply_wrenches = None
        """Set by the owning solver: ``(wrench[n_bodies, 6] float32) -> None``."""
        if self.feedback_enabled:
            for entry in self.actors:
                entry["actor"].register_query(physics.QueryType.TOTAL_CONTACT_FORCE)
            self._acc = WrenchAccumulator(
                model,
                alpha=float(recipe.get("feedback_alpha", 0.35)),
                dv_max=float(recipe.get("feedback_dv_max", 0.5)),
            )
            # Transient shaping, and it is load bearing, not taste: the penalty
            # force at first contact is stiff (a millimetre of overlap across a
            # palm-sized face is tens of newtons) and a zero-order hold applies
            # it for a whole control step after the surfaces may already have
            # separated -- explicit Euler on a stiff spring, which launched a
            # 63 g cube at 8 m/s in the first integration test.
            self.feedback_alpha = self._acc.alpha
            self.feedback_dv_max = self._acc.dv_max

    # ------------------------------------------------------------------ build
    def _tune_solver(
        self,
        scene: Any,
        linear: str | None,
        preconditioner: str | None,
        iterations: int | None,
        linear_iterations: int | None = None,
        integration: str | None = None,
    ) -> None:
        """The engine's linear solve and time integrator, by name, or its own choice where ``None``.

        The engine picks ``AUTO`` with a per-actor preconditioner, which is
        right for foam. Against stiff polymer (E ~ 1e8-1e9) under 1e10 penalties
        that choice runs its 1000-iteration cap on every Newton step: measured
        on a scene of three clips, a plug and a cable, 419 ms per control step
        at the default, 145 ms at ``CG`` + ``BLOCK_JACOBI``, 179 ms at
        ``MINRES``, and 8.1 s at the sparse direct ``LDLT``.
        """
        if all(v is None for v in (linear, preconditioner, iterations, linear_iterations, integration)):
            return
        params = scene.get_solver_params()
        if integration is not None:
            params.integration_method = _named(self.physics.IntegrationMethod, integration, "integration")
        if linear is not None:
            params.linear_solver.solver_type = _named(self.physics.LinearSolverType, linear, "linear_solver")
        if preconditioner is not None:
            params.linear_solver.preconditioner_type = _named(
                self.physics.PreconditionerType, preconditioner, "preconditioner"
            )
        if iterations is not None:
            params.non_linear_solver.max_iter = int(iterations)
        if linear_iterations is not None:
            # A cap, not a tolerance: an inexact Newton step is still a Newton
            # step, and an uncapped CG spent 1000 iterations on every contact.
            params.linear_solver.max_iter = int(linear_iterations)
            # Hitting a cap that was set on purpose is not news: the engine
            # otherwise logs it on every Newton step, thousands of lines a second.
            params.linear_solver.verbosity = self.physics.VerbosityLevel.ERROR
            params.non_linear_solver.verbosity = self.physics.VerbosityLevel.ERROR
        scene.set_solver_params(params)

    def _shares_world(self, record: dict) -> bool:
        """Whether another deformable actor lives in this record's world.

        What ``collider="auto"`` asks: a soft body alone with the mirrors needs
        no collider of its own (its samples find theirs), and an SDF mapped
        through the deformation is not free; a soft body sharing its scene with
        a cable or another body is one those can only touch if it has one.
        """
        return self._actors_per_world.get(int(record.get("world", 0)), 0) > 1

    def _kept_out(self, record: dict) -> list[str]:
        """The other deformables in this record's world that pass through it, a body on a rigid core.

        Such a body has no collider, so it touches another deformable only
        where its own surface samples meet that one's collider, and only a soft
        body's SDF is one they meet: measured, a 60 x 60 x 30 mm block on a
        rigid core held a soft brick with an SDF (29.63 mm up, 29.82 mm on the
        plain block) and let a cable, a sheet and a brick with no collider
        through to 3.65, 0.94 and 0.83 mm (32.15, 29.08 and 29.71 mm on the
        plain block). So every actor of that world but a soft body that will
        have an SDF -- stated, or ``"auto"`` off a rigid core, which resolves to
        one here -- and but one welded to it with contact switched off, which
        the weld keeps apart anyway (a cable moulded into a plug). A kind
        another package builds is named: its collider is not known here.
        """

        def name(r: dict) -> str:
            return str(r.get("entity", r.get("name", "")))

        def welded(a: dict, b: dict) -> bool:
            welds = a.get("params", {}).get("welds", ())
            return any(str(w.get("to")) == name(b) and not bool(w.get("contact", False)) for w in welds)

        def has_sdf(r: dict) -> bool:
            params = r.get("params", {})
            collider = str(params.get("collider", "auto"))
            core = np.asarray(params.get("rigid_core", ())).size > 0
            return str(r.get("kind", "tet")) == "tet" and not core and collider in ("sdf", "auto")

        world = int(record.get("world", 0))
        return [
            name(other)
            for other in self.recipe.get("actors", ())
            if int(other.get("world", 0)) == world
            and name(other) != name(record)
            and not has_sdf(other)
            and not welded(other, record)
            and not welded(record, other)
        ]

    def _entry(self, entity: str, world: int = 0) -> dict:
        for entry in self.actors:
            if entry.get("entity", entry["name"]) == entity and int(entry.get("world", 0)) == int(world):
                return entry
        raise KeyError(
            f"no superdex actor for entity {entity!r} in world {world}; has {[e.get('entity') for e in self.actors]}"
        )

    def _build_welds(self) -> None:
        """Join actors that an entity said are one piece: a cable moulded into its plug.

        Stated per actor as ``params["welds"]``, each ``{"to": entity, "nodes":
        [local], "stiffness", "damping", "contact"}``: every listed node of this
        actor is tied by a node-to-node constraint to the **nearest node of the
        other actor at rest**, and contact between the two is switched off --
        the welded run lies *inside* the other body, which would otherwise push
        it out with every sample. Built here, after every actor exists and
        before the rest state is captured, so a reset restores a composition
        that still has them.

        Nearest-at-rest is chosen here rather than by the engine's
        ``find_closest`` because that flag is refused unless the first actor is
        a soft body, and a cable is not.

        **Only coincident nodes are joined node to node.** That constraint has
        no rest offset, so each pair must already meet, within
        :data:`WELD_COINCIDENCE` of the local node spacing (and never less than
        :data:`WELD_FLOAT32_ULPS` of float32 rounding), and no two listed nodes
        may share a partner -- otherwise :meth:`_check_coincident` raises.
        A body on a rigid core takes the other branch, which keeps every node's
        rest offset to the core.
        """
        for entry in list(self.actors):
            record = next(
                (
                    r
                    for r in self.recipe.get("actors", ())
                    if str(r.get("entity", r.get("name"))) == entry.get("entity", entry["name"])
                    and int(r.get("world", 0)) == int(entry["world"])
                ),
                None,
            )
            if record is None:
                continue
            for weld in record.get("params", {}).get("welds", ()):
                other = self._entry(str(weld["to"]), int(entry["world"]))
                scene = self.scene_of(entry["world"])
                # The rest layouts, which every entry carries as ``prev``: a soft
                # actor's position query has nothing to answer before a step.
                mine = np.asarray(entry["prev"], dtype=np.float64).reshape(-1, 3)
                theirs = np.asarray(other["prev"], dtype=np.float64).reshape(-1, 3)
                nodes = np.asarray(weld.get("nodes", ()), dtype=np.int64)
                nearest = np.asarray(
                    [int(np.argmin(np.linalg.norm(theirs - mine[node], axis=1))) for node in nodes], dtype=np.int64
                )
                if "link" not in other:
                    self._check_coincident(entry, other, nodes, nearest, mine, theirs)
                for node, partner in zip(nodes, nearest, strict=True):
                    if "link" in other:
                        # A node-to-node constraint onto a skinned soft body --
                        # onto its core or off it -- silently switched off every
                        # contact the welded cable had: the fingers passed
                        # through it and it never left its rest pose (measured
                        # both ways). The weld goes to the rigid core's link.
                        self.welds.append(
                            scene.create_deformable_node_to_rigid_constraint(
                                stiffness=float(weld.get("stiffness", 1.0e5)),
                                damping=float(weld.get("damping", 1.0)),
                                saturation=-1.0,
                                deformable_node_index=int(node),
                                deformable_actor=entry["actor"].get_handle(),
                                rigid_actor=other["link"].get_handle(),
                                fix_to_deformable_pos=True,
                            )
                        )
                        continue
                    self.welds.append(
                        scene.create_deformable_node_to_deformable_node_constraint(
                            stiffness=float(weld.get("stiffness", 1.0e5)),
                            damping=float(weld.get("damping", 1.0)),
                            saturation=-1.0,
                            node_index_a=int(node),
                            node_index_b=int(partner),
                            actor_a=entry["actor"].get_handle(),
                            actor_b=other["actor"].get_handle(),
                        )
                    )
                if not bool(weld.get("contact", False)):
                    scene.enable_actor_contact_symmetric(
                        entry["actor"].get_handle(),
                        other["actor"].get_handle(),
                        False,
                        self.physics.IncludeNestedActors.NO,
                    )

    @staticmethod
    def _check_coincident(
        entry: dict, other: dict, nodes: np.ndarray, nearest: np.ndarray, mine: np.ndarray, theirs: np.ndarray
    ) -> None:
        """Refuse a node-to-node weld whose pairs do not already meet at rest.

        Raises:
            ValueError: Naming each pair's gap against its tolerance, and any
                partner node two listed nodes would share.
        """
        if not len(nodes):
            return
        from scipy.spatial import cKDTree  # a heavy import a registry scan must not pay for

        def spacing(points: np.ndarray, index: np.ndarray) -> np.ndarray:
            """Distance from each indexed node to the nearest other node of the same actor.

            A KD-tree, O(N) in memory: the dense (len(index), N, 3) difference
            this replaced peaked at 133 MB for 20 joined nodes on a 104k-node
            lattice (0.8 MB now). The second neighbour: the first is the node.
            """
            distance, _ = cKDTree(points).query(points[index], k=2)
            return distance[:, 1]

        gaps = np.linalg.norm(theirs[nearest] - mine[nodes], axis=1)
        relative = WELD_COINCIDENCE * np.minimum(spacing(mine, nodes), spacing(theirs, nearest))
        extent = np.maximum(np.abs(mine[nodes]).max(axis=1), np.abs(theirs[nearest]).max(axis=1))
        rounding = WELD_FLOAT32_ULPS * np.spacing(extent.astype(np.float32)).astype(np.float64)
        tolerance = np.maximum(relative, rounding)
        far = gaps > tolerance
        partners, counts = np.unique(nearest, return_counts=True)
        shared = partners[counts > 1]
        if not far.any() and not shared.size:
            return
        name, to = entry.get("entity", entry["name"]), other.get("entity", other["name"])
        problems = []
        if far.any():
            problems.append(
                f"its nodes {nodes[far].tolist()} lie "
                f"{', '.join(f'{g * 1e3:.3g}' for g in gaps[far])} mm from their nearest {to!r} nodes "
                f"{nearest[far].tolist()} (tolerance {', '.join(f'{t * 1e3:.2g}' for t in tolerance[far])} mm)"
            )
        for partner in shared:
            problems.append(f"nodes {nodes[nearest == partner].tolist()} would all weld to {to!r} node {int(partner)}")
        raise ValueError(
            f"{name!r} joins {to!r} node to node, and the engine's node-to-node weld has no rest offset: "
            f"{'; '.join(problems)}. The first step would yank each pair together. Put {to!r} on a rigid core "
            f"(SoftSpec.rigid=...), whose weld keeps every node's offset -- on this engine it then has no collider, "
            f"so a cable, a sheet or a soft body without an SDF passes through it -- or mesh it so a node sits on "
            f"each joined one."
        )

    @property
    def scene(self) -> Any:
        """The single-world scene, or a replicated model's world 0. Prefer
        :meth:`scene_of` wherever a world is known."""
        return self.scenes[0]

    def scene_of(self, world: int) -> Any:
        """The engine scene that solves ``world``."""
        return self.scenes[int(world) % self.num_worlds]

    def actor_root(self, record: dict) -> Any:
        """Where a soft body or a rod sits in its scene: identity.

        Every world has its own scene, so such an actor keeps its own rest
        coordinates and node positions read back *local* mean the Newton world
        frame -- there is nothing to translate on the way in or out. A shell
        does not sit here: :meth:`build_shell` roots every sheet and bag at its
        centroid and reads through it, and :meth:`place_actor` writes through
        whichever root an actor has.
        """
        del record
        return self.physics.TransformRT()

    def root_reader(self, actor: Any) -> Any:
        """A ``read`` for an actor's entry: its nodes in the world, through its root as it stands.

        The method form of the module's own reader, the rule :meth:`place_actor`
        writes by, so a builder outside this bundle that sets another root reads
        back the way a placement is written, as :meth:`build_shell` does.
        """
        return _root_reader(actor)

    def contact_params(self, params: dict, *, penalty: float, friction: float, padding: float) -> Any:
        """One actor's engine ``ContactParams`` from its host params; see :func:`_contact_params`.

        The method form of the module's own helper, so an actor builder that
        lives outside this bundle states contact exactly as the shell and soft
        builders do without importing the bundle to reach it.
        """
        return _contact_params(self.physics, params, penalty=penalty, friction=friction, padding=padding)

    def build_shell(self, record: dict, *, defaults: dict | None = None) -> dict:
        """A membrane as a SuperDex shell actor in a frame at its own centroid: the one shell builder.

        Triangles come off the model exactly as the render path reads them. The
        modulus is the sheet's own ``young``/``poisson`` when it states them, the
        island's ``shell_young``/``shell_poisson`` otherwise (cloth specs speak
        VBD stiffnesses, not Young/Poisson), converted by the engine's own
        helper into thickness-integrated shell stiffness plus an areal density.

        **The frame.** The engine is float32 and solves in the coordinates it
        is given, so the rest layout goes in about its centroid, the centroid
        is the root transform, and the nodes read back through the root
        (:meth:`root_reader`), the rule :meth:`place_actor` writes by. A bag
        built in bench-height world coordinates never converged, 24 ms an engine
        step against 1.6 ms about its centroid (``robosimstudio_materials.bag``,
        section 1). A flat sheet pays far less for the world frame: the
        ``01_cloth/02_engines`` towel on SuperDex (0.3 m, 20 x 20 cells, the
        YAM beside it) steps in 6.7 ms a control step at rest either way, where
        both frames converge in no Newton iteration, and in its first second,
        falling onto the bench, 0.57 iterations an engine step became 0.40 and
        the steps that converged 97 per cent instead of 80 (``p2_cloth.py``,
        GPU 6). Draped over a 10 cm cube on the engine alone, at rest: 3.4-3.9 ms
        a control step in world coordinates, 2.1-2.9 about its centroid
        (``p3_rawsheet.py``). A shell has no recentering component -- the engine
        reports ``use_recentering`` off and refuses to set it ("CRecenteringParams
        component not found") -- so the root stays where it is built, and a pin
        (:meth:`pin_nodes`) still takes its target in the world: 0.07 mm from it
        at an identity root and at a centroid one alike (``p1_facts.py``).

        **Contact** is the params' through :func:`_contact_params`: ``friction``
        (a cloth's ``ClothMaterialSpec.friction``), ``friction_falloff`` and the
        rest of that set, each unstated one at the engine's own (mu 0.5, 10 mm/s,
        a 1e9 penalty, no padding: what a shell is built with when nothing is
        said). The engine meets two surfaces at the geometric mean of their
        coefficients -- a 0.1 m sheet on a 20 degree slope crept 11.6 mm in 2 s
        at 0.2 on 1.0 and 11.7 mm at 0.447 on 0.447, 6.4 mm at 0.5 on 1.0 and at
        0.707 on 0.707 (``p5_slope.py``) -- so a towel at the fabric default of
        0.2, which this builder used to hand the engine as 0.5, meets the bench
        (1.0) at 0.45 where it met it at 0.71: what VBD's
        ``sqrt(soft_contact_mu * shape_material_mu)`` gives the same towel.
        **Damping** -- ``mass_damping`` [1/s], ``stiffness_damping`` [s] -- is
        set when stated and left at the engine's zeros otherwise.

        Args:
            record: The recipe's actor record.
            defaults: Params a kind's own builder supplies under the record's,
                which win over them: the bag's canvas (``robosimstudio_materials.bag``).
        """
        physics = self.physics
        geom = actor_geometry(self.model, {**record, "kind": "shell"})
        start, count, rest, tris = geom.start, geom.count, geom.rest, geom.tris
        params = {**(defaults or {}), **geom.params}

        thickness = float(params.get("thickness", 0.002))
        areal_density = float(params.get("areal_density", 0.3))
        # The sheet's own modulus when its fabric states one, the island's
        # otherwise. The island value is a backend parameter and therefore one
        # number for every actor on it, which is fine for a scene with one sheet
        # and wrong the moment there are two of different cloth.
        material = physics.experimental.shell_material_params_from3d_isotropic(
            float(params.get("young", self.recipe.get("shell_young", 1.0e5))),
            float(params.get("poisson", self.recipe.get("shell_poisson", 0.3))),
            areal_density / max(thickness, 1.0e-5),
            thickness,
        )
        for key, attr in (
            ("mass_damping", "mass_damping_coefficient"),
            ("stiffness_damping", "stiffness_damping_coefficient"),
        ):
            if params.get(key) is not None:
                setattr(material, attr, float(params[key]))
        centre = rest.mean(axis=0)
        shape = physics.create_tri_mesh_shape(
            coordinates=(rest - centre).ravel(),
            connectivity=tris.astype(np.int32).ravel(),
        )
        shell_params = physics.experimental.ShellActorParams(
            name=str(record.get("name", f"shell:{start}")),
            shape=shape,
            material=material,
            world_from_local=physics.TransformRT(
                rotation=physics.Quaternion(0.0, 0.0, 0.0, 1.0), translation=[float(v) for v in centre]
            ),
        )
        shell_params.point_cloud_collider.radius = float(params.get("particle_radius", 0.002))
        shell_params.point_cloud_collider.self_contact = bool(params.get("self_contact", False))
        _shell_contact_samples(physics, shell_params, params, rest, tris, str(record.get("name", "")))
        engine = shell_params.contact  # what an unstated key keeps
        shell_params.contact = _contact_params(
            physics,
            params,
            penalty=float(engine.penalty_coefficient),
            friction=float(engine.coulomb_friction_coefficient),
            padding=float(engine.penalty_threshold_extra_padding),
        )
        actor = physics.experimental.create_shell_actor(self.scene_of(record.get("world", 0)), shell_params)
        actor.register_query(physics.QueryType.NODE_POSITIONS)
        np_real = np.float64 if physics.uses_double_precision() else np.float32
        return {
            "name": str(record.get("name", "")),
            "actor": actor,
            "read": _root_reader(actor),
            "start": start,
            "count": count,
            "prev": rest.astype(np_real).copy(),
        }

    def _build_shell_actor(self, record: dict, particle_q: np.ndarray, tet_indices=None, tet_materials=None) -> dict:
        """A cloth's membrane: :meth:`build_shell` with nothing under the record's params."""
        del particle_q, tet_indices, tet_materials  # the shared reader takes them off the model
        return self.build_shell(record)

    def _build_soft_actor(
        self, record: dict, particle_q: np.ndarray, tet_indices: np.ndarray = None, tet_materials: np.ndarray = None
    ) -> dict:
        physics = self.physics
        del particle_q, tet_indices, tet_materials  # the shared reader takes them off the model
        geom = actor_geometry(self.model, {**record, "kind": "tet"})
        start, count, params, rest, tets = geom.start, geom.count, geom.params, geom.rest, geom.tets
        young, poisson = geom.young, geom.poisson

        shape = physics.create_tet_mesh_shape(
            coordinates=rest.ravel(),
            connectivity=tets.astype(np.int32).ravel(),
        )
        soft = physics.SoftActorParams()
        soft.name = str(record.get("name", f"soft:{start}"))
        soft.layer = "soft"
        # Rest coordinates are already world -- the entity baked its pose into
        # the builder -- so at one world the actor lives at identity and local IS
        # world for every read-back below. Replicated, the root carries this
        # world's placement instead, which leaves local meaning exactly what it
        # meant before: still the Newton world frame, and still what every
        # reader below expects.
        soft.world_from_local = self.actor_root(record)
        soft.shape = shape
        soft.material = physics.SoftMaterialParams(
            type=physics.SoftMaterialType.NEO_HOOKEAN,
            neo_hookean=physics.NeoHookeanMaterialParams(youngs_modulus=young, poisson_ratio=poisson),
            density=float(params.get("density", 60.0)),
            mass_damping_coefficient=float(params.get("mass_damping", 0.0)),
            stiffness_damping_coefficient=float(params.get("stiffness_damping", 5.0e-3)),
        )
        soft.contact = _contact_params(physics, params, penalty=8.0e7, friction=0.9, padding=2.0e-3)
        soft.has_gravity = True
        soft.has_inertia = True
        soft.has_stress = True
        samples = params.get("boundary_samples")
        if samples:
            soft.boundary_element_type = getattr(physics.ActorBoundaryElementType, str(samples))
        # **A soft body is created with no collider at all** unless one is asked
        # for: ``ColliderType.NONE``, which the engine documents as "other actors
        # cannot detect contact with this actor". Its own boundary samples still
        # find the mirrors, which is all a sponge between two pads needs -- and
        # why nobody saw it -- but a cable pressed into a soft clip went straight
        # through it (measured: 0.000 mm of clip deflection, contact force 0.00 N,
        # with the cable's skin 2 mm inside the clip's lips). An SDF mapped
        # through the deformation is the collider a deformable *can* have.
        collider = str(params.get("collider", "auto"))
        core = np.asarray(params.get("rigid_core", ()), dtype=np.int64)
        if core.size:
            # The skinned actor's soft params carry no collider, and its core
            # link is built with none: an SDF asked for here was silently dropped
            # and a cable fell through the body (measured: 4.59 mm off the bench
            # through a 30 mm block that holds it at 33.02 mm without the core).
            # 'none' is the only collider such a body has, so an explicit 'sdf'
            # is refused and 'auto' -- the default, which asks for the collider
            # the body *can* have -- resolves to it, and says who loses by it:
            # every deformable in its world with no SDF for its samples to meet.
            if collider == "sdf":
                raise ValueError(
                    f"soft body {soft.name!r} rides a rigid core and its material states collider='sdf', which "
                    f"this engine cannot give it: a rigid-core body is built as a soft-skinned actor, which no other "
                    f"deformable can detect; it touches another only where its own surface samples meet that one's "
                    f"collider, so a soft body with an SDF holds it and a cable, a sheet or a soft body without one "
                    f"passes through. Leave the collider at 'auto' or 'none' and accept that, or drop SoftSpec.rigid "
                    f"if one of those must touch it (a plain soft body takes the SDF)."
                )
            if collider == "auto" and (blind := self._kept_out(record)):
                warnings.warn(
                    f"soft body {soft.name!r} rides a rigid core, so it has no collider on this engine: no other "
                    f"deformable can detect it, and it touches one only where its own surface samples meet that "
                    f"one's collider (a soft body's SDF). {blind} in its world {'has' if len(blind) == 1 else 'have'} "
                    f"no SDF for those samples to meet and will pass through it; collider 'auto' resolved to 'none'. Drop "
                    f"SoftSpec.rigid if they must touch it.",
                    stacklevel=2,
                )
            return self._build_skinned_actor(record, soft, rest, tets, core, start, count)
        if collider == "auto":
            collider = "sdf" if self._shares_world(record) else "none"
        experimental = physics.experimental.ExperimentalSoftActorParams()
        experimental.use_recentering = False
        experimental.collider_type = {"sdf": physics.ColliderType.SDF, "none": physics.ColliderType.NONE}[collider]
        if collider == "sdf":
            # Another deformable rests on this SDF at or inside its surface whatever the threshold says (see
            # SOFT_COLLIDER_SMOOTHING_M): cap the smoothing, the only figure that moves that contact.
            cap = _soft_collider_smoothing()
            stated = params.get("contact_smoothing")
            if cap is not None and float(soft.contact.penalty_smoothing_half_distance) > cap:
                soft.contact.penalty_smoothing_half_distance = float(cap)
                _LOG.info("soft body %r: collider smoothing %s -> %.2g m (a soft collider has no stand-off)",
                          soft.name, "engine default" if stated is None else f"{float(stated):.2g} m", cap)
            if params.get("contact_threshold") is not None:
                _note_soft_threshold(soft.name, params)
            sdf = experimental.sdf
            resolution = params.get("sdf_resolution")
            if resolution is not None:
                sdf.resolution_mode = physics.GridSdfResolutionMode.EXPLICIT
                sdf.resolution_delta = [float(resolution)] * 3
            sdf.boundary_padding_dist = float(params.get("sdf_padding", 3.0e-3))
        actor = physics.experimental.create_soft_actor(self.scene_of(record.get("world", 0)), soft, experimental)
        # A moving local frame would put every read-back on a moving target;
        # with recentering off (above) and an identity root, node positions are
        # world. Kept for an engine build that ignores the experimental flag.
        try:
            actor.set_recentering_params(physics.RecenteringParams(use_recentering=False))
        except (physics.Error, RuntimeError):
            pass  # the experimental params already turned it off; the component is not there to set
        anchors = np.asarray(params.get("anchors", ()), dtype=np.int64)
        if anchors.size:
            # Permanent: a clip's base is part of the rail, not a pin a reset
            # might clear, and it must survive ``restore_rest``.
            actor.add_boundary_condition_nodes_world_permanent(
                node_indices=anchors.astype(np.int32), node_positions_world=rest[anchors].astype(np.float64).ravel()
            )
        actor.register_query(physics.QueryType.NODE_POSITIONS)
        np_real = np.float64 if physics.uses_double_precision() else np.float32
        return {
            "name": str(record.get("name", "")),
            "actor": actor,
            "read": actor.get_node_positions_local,
            "start": start,
            "count": count,
            "prev": rest.astype(np_real).copy(),
        }

    def _build_skinned_actor(
        self, record: dict, soft: Any, rest: np.ndarray, tets: np.ndarray, core: np.ndarray, start: int, count: int
    ) -> dict:
        """A soft body on a rigid core: SuperDex's soft-skinned actor, with one free link.

        The core's nodes are the mesh's ``constrainedNodes``, bound to a single
        rigid link on a ``FREE`` joint; the link owns the rigid motion (gravity
        and inertia evaluated on the posed nodes) and the soft solve owns only
        the deformation about it. That split is the point: free, a 1e9 Pa plug
        could not move rigidly in single precision at all.

        The engine takes constrained nodes only from a shape file, so the mesh
        goes through a ``.mochi.json`` in a scratch directory. The skeleton's
        frame sits at the core's centroid -- a rigid body's six DoFs about a
        point a metre away are not the ones to hand a single-precision solve.
        """
        import json
        import tempfile

        physics = self.physics
        params = record.get("params", {})
        centre = rest[core].mean(axis=0)
        local = rest - centre
        doc = {
            "mesh": {
                "nodesPerElement": 4,
                "coordinates": local.astype(float).ravel().tolist(),
                "connectivity": tets.astype(int).ravel().tolist(),
            },
            "constrainedNodes": core.astype(int).tolist(),
        }
        with tempfile.NamedTemporaryFile("w", suffix=".mochi.json", delete=False) as fh:
            json.dump(doc, fh)
            shape_path = fh.name
        try:
            soft.shape = physics.load_shape_from_file(file_path=shape_path, bake_scale=[1.0, 1.0, 1.0])
        finally:
            Path(shape_path).unlink(missing_ok=True)
        soft.world_from_local = physics.TransformRT()
        # The skeleton evaluates gravity and inertia on the posed nodes; the soft
        # part, only its elasticity -- the engine refuses anything else.
        soft.has_gravity = False
        soft.has_inertia = False
        soft.has_stress = True
        lo, hi = local[core].min(axis=0), np.maximum(local[core].max(axis=0), local[core].min(axis=0) + 1.0e-4)
        corners = np.array([[(lo, hi)[i >> 2 & 1][0], (lo, hi)[i >> 1 & 1][1], (lo, hi)[i & 1][2]] for i in range(8)])
        # Outward-wound triangles: the link's mass properties come from them.
        faces = np.array(
            [0, 1, 3, 0, 3, 2, 4, 6, 7, 4, 7, 5, 0, 4, 5, 0, 5, 1, 2, 3, 7, 2, 7, 6, 0, 2, 6, 0, 6, 4, 1, 5, 7, 1, 7, 3]
        )
        name = soft.name
        link = physics.ArticulatedLinkParams(
            name=f"{name}:core",
            parent_link=-1,
            shape=physics.create_tri_mesh_shape(
                coordinates=corners.astype(float).ravel(), connectivity=faces.astype(np.int32)
            ),
            layer=f"{name}:core",
            collider_type=physics.ColliderType.NONE,
            # The body's mass is its nodes'; the link is a frame, not a second body.
            density=float(params.get("core_density", 1.0)),
        )
        skeleton = physics.ArticulatedActorParams(name=f"{name}:skeleton")
        skeleton.joints = [physics.ArticulatedJointParams(name=f"{name}:free", type=physics.ArticulatedJointType.FREE)]
        skeleton.links = [link]
        skeleton.world_from_root = physics.TransformRT(translation=[float(v) for v in centre])
        skinned = self.scene_of(record.get("world", 0)).create_soft_skinned_actor(
            physics.SoftSkinnedActorParams(
                skeleton_params=skeleton,
                soft_params=[soft],
                soft_attach_links=[f"{name}:core"],
                has_gravity=True,
                has_inertia=True,
                has_stress=False,
                enable_colliding_links=False,
            )
        )
        scene = self.scene_of(record.get("world", 0))
        actor = scene.get_actor(skinned.get_nested_soft_actors()[0])
        link_actor = scene.get_actor(skinned.get_nested_link_actors()[0])
        actor.register_query(physics.QueryType.NODE_POSITIONS)
        np_real = np.float64 if physics.uses_double_precision() else np.float32
        return {
            "name": str(record.get("name", "")),
            "actor": actor,
            "skinned": skinned,
            "link": link_actor,
            "core": frozenset(int(i) for i in core),
            "read": _root_reader(actor),
            "start": start,
            "count": count,
            "prev": rest.astype(np_real).copy(),
        }

    BUILDERS: ClassVar[dict] = {
        "tet": _build_soft_actor,
        "shell": _build_shell_actor,
    }
    """The actor kinds *this bundle* builds, and how. Not the whole of what the engine can.

    The neutral half -- reading a kind off the Newton model -- is open through
    :func:`~robosimstudio.engines.geometry.register_actor_kind`. Building one is
    open the same way, through
    :func:`~robosimstudio.engines.geometry.register_actor_builder`, and these
    two are simply what the bundle registers for itself at the foot of this
    module. A kind a domain pack ships registers its own builder from the pack,
    as a function taking the bridge (see "Actor builders" on the class), and a
    kind nobody registered is refused by name rather than approximated by the
    nearest one there is.
    """

    @staticmethod
    def _dynamic_bodies(model: Any, shapes: list[dict]) -> dict[int, tuple[float, np.ndarray, np.ndarray]]:
        """The loose bodies to mirror dynamically (:class:`MirrorActor.dynamic`): a body on a free joint of its own,
        two-way, with exactly one mirrored shape, as ``{body: (mass, com, inertia)}``. ``ROBOSIMSTUDIO_DYNAMIC_MIRRORS=0``
        keeps every mirror kinematic."""
        if os.environ.get("ROBOSIMSTUDIO_DYNAMIC_MIRRORS", "1").strip() in ("0", "off", "false"):
            return {}
        if not int(getattr(model, "joint_count", 0)):
            return {}
        import newton

        kinds = model.joint_type.numpy()
        children = model.joint_child.numpy()
        free = {int(c) for c, k in zip(children, kinds, strict=True) if int(k) == int(newton.JointType.FREE)}
        count: dict[int, int] = {}
        for record in shapes:
            body = int(record.get("body", -1))
            if body >= 0:
                count[body] = count.get(body, 0) + 1
        mass = model.body_mass.numpy()
        com = model.body_com.numpy()
        inertia = model.body_inertia.numpy()
        out = {}
        for record in shapes:
            body = int(record.get("body", -1))
            if body in free and count.get(body) == 1 and bool(record.get("two_way", False)) and float(mass[body]) > 0.0:
                out[body] = (float(mass[body]), np.asarray(com[body], dtype=np.float64), np.asarray(inertia[body], dtype=np.float64))
        return out

    def _contacts_of(self, actor: Any, world: int, enable: bool) -> None:
        """Switch one mirror actor's contact with every deformable of its world on or off."""
        scene = self.scene_of(world)
        nested = self.physics.IncludeNestedActors.YES
        for entry in self.actors_by_world.get(world, ()):
            scene.enable_actor_contact_symmetric(actor.get_handle(), entry["actor"].get_handle(), bool(enable), nested)

    def _settle_ridden(self, targets: dict[int, np.ndarray]) -> None:
        """A body pins ride goes back to a kinematic mirror: its pins hold their nodes to targets the rigid solver
        places, which a body moving on its own in the engine would leave (ef6fe8df's 2 g strip under 192 fed pins
        diverged within 20 steps). Its pins' pull is handed back implicitly (:meth:`_implicit_pulls`). The switch is
        of contacts, to the static stand-in built beside it, not of actors: a captured rest state stays restorable."""
        ridden = {b for b, _ in self._riders.values()}
        mirrors = list(self.mirrors)  # a fresh list: the rig's drive plan is keyed on the list's identity
        for i, mirror in enumerate(mirrors):
            if not (mirror.dynamic and mirror.body in ridden and mirror.twin is not None):
                continue
            # The stand-in was built at the shape's local frame (the world origin, for a single-shape body) and has
            # touched nothing since. Placed at the body, at rest, before its contacts come on: written by the drive
            # instead, the move from the origin was one substep's sweep -- 0.75 m in 1/1000 s through the release
            # liner stuck to GX011526's 4 g pad, 294 N on the liner (every pin broke) and the pad sent off at 190 m/s.
            placed = compose(np.asarray(targets[mirror.body], dtype=np.float64), mirror.local)
            self._place(mirror.twin, placed)
            self._contacts_of(mirror.actor, mirror.world, False)
            self._contacts_of(mirror.twin, mirror.world, True)
            mirrors[i] = replace(mirror, actor=mirror.twin, twin=None, parked=mirror.actor, dynamic=False, prev=placed.copy())
            self._dynamic_handed.pop(mirror.body, None)
            self._dynamic_set.pop(mirror.body, None)
            log.info("superdex: body %d is ridden by pins; its mirror is kinematic", mirror.body)
        self.mirrors = mirrors
        self._mirror_bodies = None  # the stand-in's handle now names the body (contact_points' against=)

    def _place(self, actor: Any, pose: np.ndarray) -> None:
        """Put an actor at ``pose`` (x y z, qx qy qz qw) at rest: a placement, not a move through the space between."""
        physics = self.physics
        actor.set_root_transform(
            physics.TransformRT(rotation=physics.Quaternion(*[float(v) for v in pose[3:7]]), translation=[float(v) for v in pose[:3]])
        )
        actor.set_velocity([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])

    def _rigid_wrenches(self, bodies: set[int]) -> dict[int, list[tuple[np.ndarray, np.ndarray]]] | None:
        """The rigid solver's last-step contact forces on ``bodies``: ``{body: [(force on it, point)]}`` (MuJoCo's
        convention as :class:`robosimstudio.core.probes.ContactProbe` reads it: the force acts on the pair's second
        geom and its opposite on the first). ``None`` with no MuJoCo solver to read. After f7c's A1 reader."""
        solver = getattr(self, "_rigid_solver", None)
        if solver is None or getattr(solver, "mjc_geom_to_newton_shape", None) is None:
            return None
        from robosimstudio.core import mjdata

        table = solver.mjc_geom_to_newton_shape.numpy()
        table = table.reshape(1, -1) if table.ndim == 1 else table
        shape_body = self.model.shape_body.numpy()
        if mjdata.host_side(solver):
            geoms, forces, _ = mjdata.contacts(solver)
            n = len(geoms)
            points = np.asarray(solver.mj_data.contact.pos[:n], dtype=np.float64).reshape(n, 3)
            worlds = np.zeros(n, dtype=np.int64)
        else:
            import mujoco_warp as mjw
            import warp as wp

            data = solver.mjw_data
            n = min(int(data.nacon.numpy()[0]), int(data.contact.geom.shape[0]))
            if n == 0:
                return {}
            device = self.model.device
            with wp.ScopedDevice(device):
                ids = wp.array(np.arange(n, dtype=np.int32), dtype=wp.int32, device=device)
                out = wp.zeros(n, dtype=wp.spatial_vector, device=device)
                mjw.contact_force(solver.mjw_model, data, ids, True, out)
            forces = np.asarray(out.numpy()[:, :3], dtype=np.float64)
            geoms = np.asarray(data.contact.geom.numpy()[:n], dtype=np.int64)
            points = np.asarray(data.contact.pos.numpy()[:n], dtype=np.float64)
            worlds = np.asarray(data.contact.worldid.numpy()[:n], dtype=np.int64)
        found: dict[int, list] = {}
        for i in range(len(geoms)):
            row = table[min(int(worlds[i]), table.shape[0] - 1)]
            for side, sign in ((1, 1.0), (0, -1.0)):
                g = int(geoms[i][side])
                shape = int(row[g]) if 0 <= g < row.shape[0] else -1
                body = int(shape_body[shape]) if shape >= 0 else -1
                if body in bodies:
                    found.setdefault(body, []).append((sign * np.asarray(forces[i], dtype=np.float64), np.asarray(points[i], dtype=np.float64)))
        return found

    def _dynamic_tick(self, bodies: set[int], state: Any, targets: dict[int, np.ndarray], dt: float) -> None:
        """Each dynamic mirror's body as the rigid solver has it now, and the outside force it is under there.

        Over the engine's substeps the dynamic mirror meets the deformables only (its layer), so it is given the rest
        of what moves its (free) body as a force: the rigid solver's contacts on it at its last step (a table under it,
        a finger) and the fed pins' pulls handed to it at the last tick; gravity the engine applies itself. A body
        resting on a table thus rests in the engine too, instead of sinking a free fall's 2 mm per step into the
        sheet on it. Estimating the same from the body's momentum change instead made a 2 g strip under a label on
        2000 N/m bonds diverge (one step of lag on k dt^2/m ~ 1e4)."""
        model = self.model
        qd = state.body_qd.numpy()
        com_local = model.body_com.numpy()
        mass = model.body_mass.numpy()
        inertia = model.body_inertia.numpy()
        gravity = model.gravity.numpy() if hasattr(model.gravity, "numpy") else model.gravity
        gravity = np.asarray(gravity, dtype=np.float64).reshape(-1)[:3]
        self._dynamic_now = {}
        self._dynamic_out = {}
        self._dynamic_rest = {}  # the rigid contacts alone: what a placement tick starts from
        rigid = self._rigid_wrenches(bodies) or {}
        for b in bodies:
            pose = np.asarray(targets[b], dtype=np.float64)
            rot = quat_to_mat(pose[3:7])
            com = pose[:3] + rot @ np.asarray(com_local[b], dtype=np.float64)
            v = np.asarray(qd[b][:3], dtype=np.float64)
            w = np.asarray(qd[b][3:6], dtype=np.float64)
            self._dynamic_now[b] = (pose, v, w, com)
            outside = np.zeros(6)
            for force, point in rigid.get(b, ()):
                outside[:3] += force
                outside[3:] += np.cross(point - com, force)
            self._dynamic_rest[b] = outside.copy()
            pulled = self._pins_handed.get(b)
            if pulled is not None:
                outside += pulled
            self._dynamic_out[b] = outside

    def _ridden_samples(self, mirror: Any) -> dict[str, np.ndarray] | None:
        """The deformables' contact samples on a ridden body's stand-in, in the body's frame of action: ``pos``,
        ``normal`` (into the body), ``force`` (on the body), ``v_soft`` (the sample's velocity), ``gap``. ``None`` when
        a deformable in reach cannot report samples (its aggregate force then takes the explicit path)."""
        mine = _handle_value(mirror.actor)
        cols: dict[str, list] = {"pos": [], "normal": [], "force": [], "v_soft": [], "gap": []}
        for entry in self.actors_by_world.get(mirror.world, ()):
            read = entry.get("contacts")
            if read is None:
                if np.any(np.asarray(entry["actor"].get_contact_force_from_actor_world(mirror.actor), dtype=np.float64)):
                    return None
                continue
            soft = _handle_value(entry["actor"])
            for point in read():
                a, b = point.actor_a.value, point.actor_b.value
                if {a, b} != {soft, mine}:
                    continue
                normal = np.asarray(point.normal, dtype=np.float64)
                force = np.asarray(point.force, dtype=np.float64)
                if a == soft:
                    # reported with the deformable as A: normal into it, force on it
                    pos, vs = np.asarray(point.pos_a, dtype=np.float64), np.asarray(point.point_velocity_a, dtype=np.float64)
                    cols["normal"].append(-normal)
                    cols["force"].append(-force)
                else:
                    pos, vs = np.asarray(point.pos_b, dtype=np.float64), np.asarray(point.point_velocity_b, dtype=np.float64)
                    cols["normal"].append(normal)
                    cols["force"].append(force)
                cols["pos"].append(pos)
                cols["v_soft"].append(vs)
                cols["gap"].append(float(point.distance))
        if not cols["pos"]:
            return {k: np.zeros((0, 3)) if k != "gap" else np.zeros(0) for k in cols}
        return {k: np.asarray(v, dtype=np.float64) for k, v in cols.items()}

    def _dynamic_handback(self, mirror: Any, targets: dict[int, np.ndarray], dt: float) -> None:
        """A dynamic mirror's tick, handed to its body: the deformables' push is its momentum change less gravity's
        and the outside force it was given (:meth:`_dynamic_tick`), ``m (v1 - v0) / dt - m g - f_out`` and
        ``I (w1 - w0) / dt - t_out`` about the COM, straight into the body (no ramp: it is already what the body's
        inertia let it be)."""
        body = mirror.body
        pose, _v, _w, com = self._dynamic_now[body]
        v0, w0, outside = self._dynamic_set[body]
        v1 = np.asarray(mirror.actor.get_linear_velocity(), dtype=np.float64)
        w1 = np.asarray(mirror.actor.get_angular_velocity(), dtype=np.float64)
        if not (np.all(np.isfinite(v1)) and np.all(np.isfinite(w1))):
            self._dynamic_handed[body] = (np.zeros(3), np.zeros(3))
            return
        model = self.model
        m = float(model.body_mass.numpy()[body])
        gravity = model.gravity.numpy() if hasattr(model.gravity, "numpy") else model.gravity
        gravity = np.asarray(gravity, dtype=np.float64).reshape(-1)[:3]
        rot = quat_to_mat(pose[3:7])
        inertia = rot @ np.asarray(model.body_inertia.numpy()[body], dtype=np.float64).reshape(3, 3) @ rot.T
        force = m * (v1 - v0) / dt - m * gravity - outside[:3]
        torque = inertia @ (w1 - w0) / dt - outside[3:]
        self._dynamic_handed[body] = (force, torque)
        self._acc.add(body, force, com, pose, torque=torque, direct=True)

    # ------------------------------------------------------------------ wiring
    @property
    def _wrench_ema(self) -> np.ndarray:
        """The feedback filter's state, exposed for inspection in tests."""
        return self._acc.ema

    def attach_pipeline(self, pipeline: Any) -> None:
        """Hand the bridge the pipeline whose states it writes. Idempotent."""
        self.rig.attach_pipeline(pipeline)
        # The rigid solver whose last-step contact wrench is part of a fed body's outside force (:meth:`_implicit_pulls`).
        program = getattr(pipeline, "program", None)
        self._rigid_solver = getattr(program, "mujoco_solver", None) if program is not None else None

    def _contact_rows(self, bodies: set[int]) -> dict[int, list[tuple]] | None:
        """The rigid solver's last-step contacts on each of ``bodies``: ``{body: [(point, normal, t1, t2, mu, other, gap)]}``.

        ``normal`` points into ``body`` (MuJoCo's frame normal runs from the pair's first geom to its second), ``other``
        is the Newton body on the far side (-1 for static), ``gap`` MuJoCo's signed distance. ``None`` when there is
        no MuJoCo solver to read.
        """
        solver = getattr(self, "_rigid_solver", None)
        if solver is None or getattr(solver, "mjc_geom_to_newton_shape", None) is None:
            return None
        from robosimstudio.core import mjdata

        table = solver.mjc_geom_to_newton_shape.numpy()
        table = table.reshape(1, -1) if table.ndim == 1 else table
        shape_body = self.model.shape_body.numpy()
        if mjdata.host_side(solver):
            found = solver.mj_data.contact
            n = int(solver.mj_data.ncon)
            if n == 0:
                return {}
            geoms = np.asarray(found.geom[:n], dtype=np.int64).reshape(n, 2)
            frames = np.asarray(found.frame[:n], dtype=np.float64).reshape(n, 3, 3)
            points = np.asarray(found.pos[:n], dtype=np.float64).reshape(n, 3)
            mus = np.asarray(found.friction[:n], dtype=np.float64).reshape(n, -1)[:, 0]
            gaps = np.asarray(found.dist[:n], dtype=np.float64).reshape(n)
            worlds = np.zeros(n, dtype=np.int64)
        else:
            data = solver.mjw_data
            n = min(int(data.nacon.numpy()[0]), int(data.contact.geom.shape[0]))
            if n == 0:
                return {}
            geoms = np.asarray(data.contact.geom.numpy()[:n], dtype=np.int64)
            frames = np.asarray(data.contact.frame.numpy()[:n], dtype=np.float64).reshape(n, 3, 3)
            points = np.asarray(data.contact.pos.numpy()[:n], dtype=np.float64)
            mus = np.asarray(data.contact.friction.numpy()[:n], dtype=np.float64).reshape(n, -1)[:, 0]
            gaps = np.asarray(data.contact.dist.numpy()[:n], dtype=np.float64)
            worlds = np.asarray(data.contact.worldid.numpy()[:n], dtype=np.int64)
        rows: dict[int, list[tuple]] = {}
        for i in range(n):
            row = table[min(int(worlds[i]), table.shape[0] - 1)]
            ends = []
            for side in (0, 1):
                g = int(geoms[i][side])
                shape = int(row[g]) if 0 <= g < row.shape[0] else -1
                ends.append(int(shape_body[shape]) if shape >= 0 else -1)
            for side, sign in ((1, 1.0), (0, -1.0)):
                body = ends[side]
                if body in bodies:
                    other = ends[1 - side]
                    rows.setdefault(body, []).append(
                        (points[i], sign * frames[i][0], frames[i][1], frames[i][2], float(mus[i]), other, float(gaps[i]))
                    )
        return rows

    @staticmethod
    def _solve_pressed(
        a: np.ndarray,
        b: np.ndarray,
        jac: np.ndarray,
        floor: np.ndarray,
        mus: np.ndarray,
        soft_jac: np.ndarray,
        soft_floor: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        """:meth:`_solve_contacted` with frictionless one-row constraints ``soft_jac v >= soft_floor`` (a stand-in's
        contact samples, often hundreds) beside the rigid triples. Returns ``v1`` and the soft rows' impulse as a
        6-vector. The body's velocity is six numbers, so few samples can bind at once: the solve runs on the rigid
        triples and the samples found binding (an active set), adding every sample the answer still violates until
        none is; with no row violated at the free solution, that is the solution."""
        nc = len(floor)
        active: list[int] = []
        if nc:
            v, lam = SuperdexBridge._pgs(a, b, jac, floor, mus)
        else:
            v, lam = np.linalg.solve(a, b), np.zeros(0)
        scale = max(float(np.max(np.abs(soft_floor))), float(np.max(np.abs(soft_jac @ v))), 1.0e-9)
        while len(active) < len(soft_floor):
            short = soft_floor - soft_jac @ v
            short[active] = -np.inf
            worst = np.flatnonzero(short > 1.0e-9 * scale)
            if not len(worst):
                break
            # the most violated first, a handful at a time: a face pressing evenly binds through few of its samples
            active += [int(k) for k in worst[np.argsort(-short[worst])][:6]]
            rows = np.zeros((3 * (nc + len(active)), 6))
            rows[: 3 * nc] = jac
            rows[3 * nc :: 3] = soft_jac[active]
            v, lam = SuperdexBridge._pgs(
                a, b, rows, np.concatenate([floor, soft_floor[active]]), np.concatenate([mus, np.zeros(len(active))])
            )
        push = soft_jac[active].T @ lam[3 * nc :: 3] if active else np.zeros(6)
        return v, push

    @staticmethod
    def _pgs(a: np.ndarray, b: np.ndarray, jac: np.ndarray, floor: np.ndarray, mus: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """:meth:`_solve_contacted`'s projected Gauss-Seidel, returning the row impulses too (all-zero rows -- a
        frictionless constraint's tangents -- carry none)."""
        a_inv = np.linalg.inv(a)
        v0 = a_inv @ b
        w = jac @ a_inv @ jac.T
        lam = np.zeros(len(jac))
        nc = len(jac) // 3
        for _ in range(200):
            delta = 0.0
            for c in range(nc):
                k = 3 * c
                vel = jac[k] @ v0 + w[k] @ lam
                old = lam[k]
                lam[k] = max(0.0, old - (vel - floor[c]) / max(w[k, k], 1.0e-30))
                delta = max(delta, abs(lam[k] - old))
                if mus[c] <= 0.0:
                    continue
                for t in (k + 1, k + 2):
                    vel = jac[t] @ v0 + w[t] @ lam
                    old = lam[t]
                    lam[t] = old - vel / max(w[t, t], 1.0e-30)
                    delta = max(delta, abs(lam[t] - old))
                tang = np.hypot(lam[k + 1], lam[k + 2])
                cap = mus[c] * lam[k]
                if tang > cap:
                    lam[k + 1 : k + 3] *= cap / tang
            if delta <= 1.0e-12 * max(1.0, float(np.max(np.abs(lam)))):
                break
        return v0 + a_inv @ (jac.T @ lam), lam

    @staticmethod
    def _solve_contacted(a: np.ndarray, b: np.ndarray, jac: np.ndarray, floor: np.ndarray, mus: np.ndarray) -> np.ndarray:
        """``A v = b + J^T L`` with the contacts as constraints: per contact rows (normal, t1, t2) of ``J``, normal
        velocity ``>= floor``, ``L_n >= 0`` complementary to it, tangential impulse in the cone ``|L_t| <= mu L_n``
        (sticking inside it). Projected Gauss-Seidel on the Delassus matrix; ``A`` is 6x6."""
        a_inv = np.linalg.inv(a)
        v0 = a_inv @ b
        w = jac @ a_inv @ jac.T
        lam = np.zeros(len(jac))
        nc = len(jac) // 3
        for _ in range(100):
            delta = 0.0
            for c in range(nc):
                k = 3 * c
                vel = jac[k] @ v0 + w[k] @ lam
                old = lam[k]
                lam[k] = max(0.0, old - (vel - floor[c]) / max(w[k, k], 1.0e-30))
                delta = max(delta, abs(lam[k] - old))
                for t in (k + 1, k + 2):
                    vel = jac[t] @ v0 + w[t] @ lam
                    old = lam[t]
                    lam[t] = old - vel / max(w[t, t], 1.0e-30)
                    delta = max(delta, abs(lam[t] - old))
                tang = np.hypot(lam[k + 1], lam[k + 2])
                cap = mus[c] * lam[k]
                if tang > cap:
                    lam[k + 1 : k + 3] *= cap / tang
            if delta < 1.0e-12:
                break
        return v0 + a_inv @ (jac.T @ lam)

    def attach_states(self, states: tuple[Any, ...]) -> None:
        """Pipeline-less wiring -- the repro runner's states, both of them."""
        self.rig.attach_states(states)

    @property
    def pipeline(self) -> Any:
        """The pipeline the rig writes into. Read by the soft entity."""
        return self.rig.pipeline

    # ------------------------------------------------------------------ tick
    def tick(self, state: Any, dt: float) -> None:
        """Advance SuperDex by one control period and write the results back."""
        self._books()
        rig = self.rig
        ridden = sorted({body for body, _ in self._riders.values()})
        if ridden:  # one read for both: the mirrors' bodies and the ones a pin rides
            poses = rig.body_poses(state, sorted({*rig.bodies, *ridden}))
            targets = {b: poses[b] for b in rig.bodies}
        else:
            targets = rig.body_poses(state)
        teleport = rig.teleport
        step_dt = rig.substep_dt(dt)
        if self._riders and any(m.dynamic and m.body in {b for b, _ in self._riders.values()} for m in self.mirrors):
            self._settle_ridden(targets)
        dynamic = {m.body for m in self.mirrors if m.dynamic}
        if dynamic:
            self._dynamic_tick(dynamic, state, targets, dt)
        for sub, posed in rig.substeps_of(self.mirrors, targets):
            self._substep = sub
            if ridden:
                self._aim_riders(poses, teleport, (sub + 1.0) / self.substeps)
            if self._ties:
                self._aim_ties()
            lanes: list[list] = [[] for _ in range(self.num_worlds)]
            for mirror, pose in posed:
                lanes[mirror.world % self.num_worlds].append((mirror, pose))
            if self._lanes is None:
                self._drive_world(0, lanes[0], step_dt, teleport)
            else:
                # ``list`` so a lane's exception surfaces here rather than being
                # dropped with the future.
                list(
                    self._lanes.map(self._drive_world, range(self.num_worlds), lanes, repeat(step_dt), repeat(teleport))
                )
        rig.commit(targets)
        self._rider_prev = {b: poses[b] for b in ridden} if ridden else {}

        for world, scene in enumerate(self.scenes):
            stats = scene.get_solver_stats()
            diverged = "DIVERGED" in str(stats.convergence_status)
            self._diverged_worlds[world] = diverged
            if diverged and world not in self._diverged_logged:
                self._diverged_logged.add(world)
                log.warning(
                    "superdex island %r world %d diverged (residual %.3g); its state may be unusable",
                    self.recipe.get("island"),
                    world,
                    float(getattr(stats, "residual_norm", float("nan"))),
                )

        if self.feedback_enabled and self.apply_wrenches is not None:
            self._acc.begin()
            handed_pins: dict[int, np.ndarray] = {}
            self._soft_handed = {}
            ridden_soft: dict[int, dict[str, np.ndarray]] = {}
            for mirror in self.mirrors:
                if not (mirror.two_way and mirror.moving):
                    continue
                # A diverged step's contact records are stale by contract --
                # for that world; its neighbours' are as good as ever.
                if self._diverged_worlds[mirror.world % self.num_worlds]:
                    continue
                if mirror.dynamic:
                    # What the deformables did to the body over the tick, read off its momentum (the engine's contact
                    # force is the last substep's alone; the body met nothing else there, by its layer).
                    self._dynamic_handback(mirror, targets, dt)
                    continue
                if mirror.parked is not None and self._fed and _implicit_ridden_contact():
                    # A ridden body's stand-in: its soft contacts are internal to the same pair its pins bond (a label
                    # glued to a strip presses it where the bonds pull it), so they are handed back in the pins' solve
                    # (:meth:`_implicit_pulls`), at the same state and implicitly, not a ramped step late.
                    samples = self._ridden_samples(mirror)
                    if samples is not None:
                        ridden_soft[mirror.body] = samples
                        continue
                on_soft = np.zeros(3)
                # This world's deformables only -- see ``actors_by_world``.
                for entry in self.actors_by_world.get(mirror.world, ()):
                    on_soft += np.asarray(
                        entry["actor"].get_contact_force_from_actor_world(mirror.actor), dtype=np.float64
                    )
                if not np.any(on_soft):
                    continue
                # SuperDex reports the force on the *soft* body, and offers
                # no torque: the couple is entirely the moment arm, which
                # the accumulator takes from the shape's world frame.
                self._acc.add_at_shape(mirror.body, -on_soft, targets[mirror.body], mirror.local)
            if self._fed:
                # What the pins riding a body pull it with, at the targets they hold the nodes to -- evaluated
                # implicitly over the step they are handed back across (:meth:`_implicit_pulls`).
                for pin, pulls in self._implicit_pulls(self.pin_reactions(), poses, state, dt, ridden_soft).items():
                    body, local = self._riders[pin]
                    pose = poses[body]
                    points = pose[:3] + local @ quat_to_mat(pose[3:7]).T
                    cap = self._fed_cap.get(pin)
                    if cap is not None:
                        size = np.linalg.norm(pulls, axis=1, keepdims=True)
                        pulls = pulls * np.minimum(1.0, cap / np.maximum(size, 1.0e-12))  # noqa: PLW2901
                    for force, point in zip(pulls, points, strict=True):
                        self._acc.add(body, force, point, pose, direct=True)
                    if body in dynamic:
                        com = self._dynamic_now[body][3]
                        total = handed_pins.setdefault(body, np.zeros(6))
                        total[:3] += pulls.sum(axis=0)
                        total[3:] += np.cross(points - com, pulls).sum(axis=0)
            self._pins_handed = handed_pins
            for body, (force, torque, com) in self._soft_handed.items():
                self._acc.add(body, force, com, poses[body], torque=torque, direct=True)
            for body, samples in ridden_soft.items():
                if body in self._soft_handed or not len(samples["pos"]):
                    continue
                # no bond on it in this solve (all broken): its press, as reported, at this state
                for force, point in zip(samples["force"], samples["pos"], strict=True):
                    self._acc.add(body, force, point, poses[body], direct=True)
            self.apply_wrenches(self._acc.shape(dt))

        for entry in self.actors:
            # Through the entry's own reader rather than one call for every
            # kind: a soft actor's local nodes are world, a shell's are about
            # its centroid and come through its root, and not every actor type
            # answers ``get_node_positions_local`` at all -- the engine refuses
            # NodePositions for some and states them as a rest mesh plus a
            # per-node displacement instead. The tick has no business knowing
            # which; the builder that made the actor does.
            entry["prev"] = self.rig.write_particles(
                state, entry["start"], entry["count"], np.asarray(entry["read"]()), dt, entry["prev"]
            )

    def _drive_world(self, world: int, posed: list, step_dt: float, teleport: bool) -> None:
        """Pose one world's moving mirrors and step its scene."""
        physics = self.physics
        for mirror, pose in posed:
            if mirror.parked is not None and self._substep == 0:
                mirror.parked.set_root_transform(
                    physics.TransformRT(rotation=physics.Quaternion(*[float(v) for v in pose[3:7]]), translation=[float(v) for v in pose[:3]])
                )
                mirror.parked.set_velocity([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])
            if mirror.dynamic:
                # Set to the body as the rigid solver has it now -- pose and velocity -- once a tick, then left to the
                # engine's substeps, where it and the deformables answer each other with the body's own inertia.
                if self._substep == 0:
                    now = self._dynamic_now[mirror.body]
                    placed = compose(now[0], mirror.local)
                    mirror.prev = placed.copy()
                    mirror.actor.set_root_transform(
                        physics.TransformRT(
                            rotation=physics.Quaternion(*[float(v) for v in placed[3:7]]),
                            translation=[float(v) for v in placed[:3]],
                        )
                    )
                    lin, ang = now[1], now[2]  # the body's own velocity, on a teleport too: it is not a placed shape
                    mirror.actor.set_velocity([float(v) for v in lin], [float(v) for v in ang])
                    outside = self._dynamic_out.get(mirror.body)
                    if teleport or outside is None:
                        # A placement (the scene's start, a reset): the rigid solver's contacts are its step from the
                        # placed state, and they are what holds the body there; the pins' pulls handed at the last
                        # tick belong to the state before it. Given nothing, the engine's body free-fell the tick
                        # under whatever lay on it and was put back up through it the next (GX011526's 4 g pad on the
                        # table: dropped 2 mm with its release liner, then set 1.1 mm back into it -- the liner thrown
                        # 11 mm before its stick bonds were made, 40-75 per cent of them never made).
                        outside = self._dynamic_rest[mirror.body]
                    mirror.actor.set_external_forces_on_dofs([0, 1, 2, 3, 4, 5], [float(v) for v in outside])
                    # what this tick starts the engine's body from, for its hand-back (a teleport starts it at rest)
                    self._dynamic_set[mirror.body] = (np.asarray(lin, dtype=np.float64), np.asarray(ang, dtype=np.float64), outside)
                continue
            # A shape that has not moved since the last substep is not
            # written, and on a real cell most of them have not: an arm
            # parks, a support hand holds, and a decomposed hull set is
            # dozens of shapes on one link. This is the tick's dominant
            # cost -- measured at 83 per cent of it on a surface-preparation scene at
            # two worlds, against 4 per cent for the engine's own solve --
            # because every write is three FFI constructions, and there are
            # ``mirrors x substeps`` of them per control step.
            #
            # Skipping is exact rather than approximate: the engine holds
            # the last transform it was given, so not writing an identical
            # one changes nothing. ``teleport`` never skips, because it also
            # zeroes the velocity.
            if not teleport and np.array_equal(pose, mirror.prev):
                continue
            mirror.prev = pose.copy()
            # The pose is Newton's and goes in unchanged: this mirror's
            # scene holds only its own world, so nothing else's gripper is
            # at the same coordinates.
            mirror.actor.set_root_transform(
                physics.TransformRT(
                    rotation=physics.Quaternion(*[float(v) for v in pose[3:7]]),
                    translation=[float(v) for v in pose[:3]],
                )
            )
            if teleport:
                mirror.actor.set_velocity([0.0, 0.0, 0.0], [0.0, 0.0, 0.0])
        # This world's solve, with the whole iteration budget.
        self.scenes[world].step(step_dt)

    # --------------------------------------------------------------- contacts
    def contact_points(self, entity_name: str, *, against: int | None = None, world: int = 0) -> dict[str, np.ndarray]:
        """Where a deformable is being pressed, how hard, how fast, how wide.

        The per-sample half of what :attr:`_wrench_ema` reports in aggregate.
        Wrench feedback answers *how hard the sponge is pushed* with one vector
        per pair, which is all a rigid body's equation of motion needs; a
        surface law -- an abrasion field, a wipe, anything Preston-shaped --
        needs the same quantities *per contact patch*, and no amount of
        summing recovers them.

        Columns, all world frame, all normalised so the **deformable is side
        A** whatever order the engine reported the pair in (it may report the
        queried actor as either):

        =========  ========  =========================================
        ``pos``    (n, 3)    Contact point on the deformable [m]
        ``normal`` (n, 3)    Unit contact normal, pointing INTO the deformable
        ``force``  (n, 3)    Force ON the deformable, from the other side [N]
        ``v_soft`` (n, 3)    Velocity of the contact point on the deformable [m/s]
        ``v_other``(n, 3)    Velocity of the contact point on the other side [m/s]
        ``area``   (n,)      The sample's quadrature weight [m^2]
        ``gap``    (n,)      Signed separation [m]: positive is a gap,
                             **negative is interpenetration**
        ``body``   (n,)      Newton body of the other side
        =========  ========  =========================================

        ``gap`` is the one to reach for when a grasp looks like it is sinking
        into a deformable rather than pressing it. Nothing else here can tell
        a pad that is 3 mm inside the foam from a pad that has pushed the foam
        3 mm out of its way: both report contact, both report a force, and the
        block's bounding box is nearly the same either way.

        ``body`` is ``-1`` for a world-fixed mirror (the bench, the ground) and
        ``-2`` for anything this island cannot name -- a second deformable, or
        an actor no mirror was built for. ``against`` filters to one Newton
        body, and filters on that cheap field *before* reading any vector,
        which is most of what this costs.

        **What it costs.** SuperDex hands back a span of Python objects with no
        buffer protocol -- ``memoryview`` on one raises -- so every field is an
        attribute hop. Measured at 420 samples: ~1.3 us per vector column and
        ~7.6 us per sample for all of them, against a 0.8 ms control step on a
        bare sponge scene. Read what you need, filter early, and put the call
        behind a cadence or a proximity gate if the patch is large.

        ``area`` is the quadrature weight of the manifold the engine called
        side A, so in the rare pairing where the deformable is reported second
        it is the *collider's* sample area rather than the foam's. The two
        describe one physical patch and are the same order; nothing here
        pretends they are identical.

        Returns:
            Empty columns when this world's last step diverged -- SuperDex states
            that a diverged step's contact records may be stale, and the wrench
            path above already declines to read them.
        """
        entry = next(
            (
                e
                for e in self.actors
                if e.get("entity", e["name"]) == entity_name and int(e.get("world", 0)) == int(world)
            ),
            None,
        )
        if entry is None:
            raise KeyError(
                f"no actor named {entity_name!r} on island {self.recipe.get('island')!r}; "
                f"this island carries {[e['name'] for e in self.actors]}"
            )
        read = entry.get("contacts")
        if read is None:
            raise RuntimeError(
                f"actor {entity_name!r} does not support superdex's CONTACT_POINTS query, so "
                "per-sample contact cannot be read here; the aggregate pair force is what the "
                "feedback path harvests, through get_contact_force_from_actor_world."
            )
        if self._diverged_worlds[int(world) % self.num_worlds]:
            return _no_contacts()

        span = read()
        if not len(span):
            return _no_contacts()

        mine = _handle_value(entry["actor"])
        bodies = self._bodies_by_handle()
        keep: list[int] = []
        first_side: list[bool] = []
        hit_body: list[int] = []
        for index, point in enumerate(span):
            side_a = point.actor_a.value
            soft_is_a = side_a == mine
            other = point.actor_b.value if soft_is_a else side_a
            body = bodies.get(other, _FOREIGN)
            if against is not None and body != int(against):
                continue
            keep.append(index)
            first_side.append(soft_is_a)
            hit_body.append(body)

        n = len(keep)
        out = _no_contacts(n)
        if not n:
            return out
        pos, normal, force = out["pos"], out["normal"], out["force"]
        v_soft, v_other = out["v_soft"], out["v_other"]
        area, gap = out["area"], out["gap"]
        out["body"][:] = hit_body
        for row, (index, soft_is_a) in enumerate(zip(keep, first_side, strict=True)):
            point = span[index]
            if soft_is_a:
                pos[row] = np.asarray(point.pos_a)
                normal[row] = np.asarray(point.normal)
                force[row] = np.asarray(point.force)
                v_soft[row] = np.asarray(point.point_velocity_a)
                v_other[row] = np.asarray(point.point_velocity_b)
            else:
                # Reported the other way round: the position is B's, and the
                # force is stated ON A, so the deformable feels its negation.
                # The normal turns with it, for the same reason.
                pos[row] = np.asarray(point.pos_b)
                normal[row] = -np.asarray(point.normal)
                force[row] = -np.asarray(point.force)
                v_soft[row] = np.asarray(point.point_velocity_b)
                v_other[row] = np.asarray(point.point_velocity_a)
            area[row] = point.int_weight
            # Unsigned by the reversal: a separation is a separation whichever
            # manifold the engine called A.
            gap[row] = point.distance
        return out

    def _bodies_by_handle(self) -> dict[int, int]:
        """``{superdex actor handle: newton body}`` for every mirror. Cached.

        The body is Newton's, so a replicated model's worlds answer with their
        own -- which is what makes ``against=`` a per-world question without
        anything here having to ask which world it is being asked about. One
        table for every scene: the engine's handles carry the scene in their
        high bits and never collide across scenes.
        """
        if self._mirror_bodies is None:
            self._mirror_bodies = {_handle_value(m.actor): int(m.body) for m in self.mirrors}
        return self._mirror_bodies

    # ----------------------------------------------------------------- solver
    def solver_stats(self, world: int = 0) -> Any:
        """The engine's statistics for ``world``'s last solve."""
        return self.scene_of(world).get_solver_stats()

    def get_solver_params(self) -> Any:
        """The solver parameters every scene runs with (read off world 0)."""
        return self.scenes[0].get_solver_params()

    def set_solver_params(self, params: Any) -> None:
        """Give every world's scene the same solver parameters."""
        for scene in self.scenes:
            scene.set_solver_params(params)

    @property
    def diverged_worlds(self) -> tuple[int, ...]:
        """Which worlds' last step diverged."""
        return tuple(w for w, bad in enumerate(self._diverged_worlds) if bad)

    # ------------------------------------------------------------------- pins
    def pin_nodes(
        self,
        entity_name: str,
        nodes: np.ndarray,
        targets: np.ndarray,
        *,
        stiffness: float = 2000.0,
        damping: float = 10.0,
        world: int = 0,
    ) -> int:
        """Pin an actor's nodes to drivable world targets; returns a pin id.

        The host-engine half of a cloth attachment: where a Newton island's pin
        rewrites ``particle_q`` in ``post_solve``, a host island pins through
        the engine's own compliant node constraints, so the pinned patch still
        argues with contact and inertia instead of teleporting.

        Args:
            entity_name: Which actor's nodes (the entity's name).
            nodes: Global model particle indices, as the callers already hold.
            targets: World positions ``[n, 3]``, in Newton's frame, which is
                also every scene's frame. Whatever the actor's root: the engine
                takes a node constraint's target in the world, so a sheet built
                about its centroid is pinned as a sponge at identity is.
            world: Which world's actor. 0 when nothing replicated it.
        """
        self._books()
        entry = next(
            e for e in self.actors if e.get("entity", e["name"]) == entity_name and int(e.get("world", 0)) == int(world)
        )
        scene = self.scene_of(world)
        actor = entry["actor"]
        handle_fn = getattr(actor, "get_handle", None)
        handle = handle_fn() if callable(handle_fn) else actor
        constraints = []
        # A builder whose actor has fewer nodes than particles states ``nodes``: a
        # closed rod's last particle is its seam, node 0 drawn again.
        wrap = int(entry["nodes"]) if "nodes" in entry else None
        for node, target in zip(np.asarray(nodes, dtype=np.int64), np.asarray(targets, dtype=np.float64), strict=True):
            local = int(node - entry["start"])
            constraints.append(
                scene.create_deformable_node_position_constraint(
                    stiffness=float(stiffness),
                    damping=float(damping),
                    saturation=-1.0,
                    node_index=local % wrap if wrap else local,
                    position=[float(v) for v in target],
                    actor=handle,
                )
            )
        self._pin_seq += 1
        self._pins[self._pin_seq] = constraints
        self._pin_world[self._pin_seq] = int(world)
        self._pin_nodes[self._pin_seq] = (str(entity_name), np.asarray(nodes, dtype=np.int64).copy(), float(stiffness))
        return self._pin_seq

    def set_pin_targets(self, pin: int, targets: np.ndarray) -> None:
        """Re-aim one pin's constraints, in the order they were created.

        The targets are Newton's, like the ones :meth:`pin_nodes` took. A pin
        that rides a body (:meth:`ride`) is re-aimed by the tick, which
        overwrites these at its next substep.
        """
        for constraint, target in zip(self._pins[pin], np.asarray(targets, dtype=np.float64), strict=True):
            constraint.set_target_position([float(v) for v in target])

    def _books(self) -> None:
        """The pins' bookkeeping beyond ``_pins``: made once, here or by the first pin of a bridge built bare."""
        if "_pin_nodes" in self.__dict__:
            return
        self._pin_nodes: dict[int, tuple[str, np.ndarray, float]] = {}
        """Pin -> ``(entity, its nodes as model particle indices, stiffness)``: what a fed-back pin reads."""
        self._fed: set[int] = set()
        """Riding pins whose pull on their nodes is handed back to the body they ride (:meth:`ride`)."""
        self._fed_cap: dict[int, float] = {}
        """A fed-back pin's most force [N] one node hands back, when it has one (:meth:`ride`)."""
        self._fed_warned = False
        self._dynamic_handed: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        """Dynamic mirror body -> the deformables' push handed to it at the last tick (:meth:`_dynamic_handback`)."""
        self._dynamic_out: dict[int, np.ndarray] = {}
        self._pins_handed: dict[int, np.ndarray] = {}
        self._dynamic_set: dict[int, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        """Dynamic mirror body -> the velocity and outside force this tick started its engine body with."""
        """Dynamic mirror body -> the fed pins' wrench about its COM handed to it at the last tick."""
        self._ties: dict[int, tuple[str, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]] = {}
        """Pin -> ``(entity, a nodes, b nodes, offsets [n, 3], rest [2n, 3], frames [n])``: node pairs held at an
        offset (:meth:`tie`)."""
        self._tie_mid: dict[int, np.ndarray] = {}
        self._tie_lead: dict[int, np.ndarray] = {}
        """A tie's pairs' midpoints where the last engine step started from: how far they move a step."""

    # ------------------------------------------------------------------ ties
    def tie(
        self,
        entity_name: str,
        a: np.ndarray,
        b: np.ndarray,
        *,
        stiffness: float = 500.0,
        damping: float = 10.0,
        offsets: np.ndarray | None = None,
        rest: np.ndarray | None = None,
        frames: np.ndarray | None = None,
        world: int = 0,
    ) -> int:
        """Hold each node ``a[i]`` at ``offsets[i]`` from node ``b[i]`` of one actor, both ways; returns a pin id.

        A weld between two patches of one deformable -- a bag's two lips sealed shut -- inside the engine's own
        implicit solve, so a pull on either side reaches the other without a step of lag between two solvers.
        Every engine substep the tick aims each node's constraint at its pair's midpoint, less (or plus) half the
        offset turned the way its frame has turned since ``rest``: the pair is pulled back to its offset, and the
        patch as a whole moves, turns and bends freely. ``frames[i]`` groups the pairs that turn together (the
        best-fit rotation of their nodes from ``rest``), one group by default; a seal groups each column of the
        mouth, so a lip that curls is not read as pulled. Each side's constraint pulls with ``stiffness`` times
        half the pair's stretch (:meth:`tie_stretch`). ``offsets`` (``a - b``, world) and ``rest`` (``[a; b]``)
        default to where the nodes are now: tie them again after a reset with the ones they were first tied
        with. :meth:`unpin` ends it.
        """
        entry = self._entry(entity_name, world)
        a = np.asarray(a, dtype=np.int64).reshape(-1)
        b = np.asarray(b, dtype=np.int64).reshape(-1)
        now = np.asarray(entry["read"](), dtype=np.float64).reshape(-1, 3)
        start = int(entry["start"])
        if offsets is None:
            offsets = now[a - start] - now[b - start]
        if rest is None:
            rest = np.concatenate([now[a - start], now[b - start]])
        frames = np.zeros(len(a), dtype=np.int64) if frames is None else np.asarray(frames, dtype=np.int64).reshape(-1)
        offsets = np.asarray(offsets, dtype=np.float64).reshape(-1, 3)
        rest = np.asarray(rest, dtype=np.float64).reshape(-1, 3)
        targets = self._tie_targets(now[a - start], now[b - start], offsets, rest, frames)
        pin = self.pin_nodes(
            entity_name, np.concatenate([a, b]), targets, stiffness=stiffness, damping=damping, world=world
        )
        self._ties[pin] = (str(entity_name), a, b, offsets, rest, frames)
        return pin

    @staticmethod
    def _tie_turn(xa: np.ndarray, xb: np.ndarray, rest: np.ndarray, frames: np.ndarray) -> np.ndarray:
        """Per pair, the best-fit rotation of its frame's nodes from ``rest`` to now (Kabsch): ``[n, 3, 3]``."""
        n = len(xa)
        now = np.concatenate([xa, xb])
        out = np.empty((n, 3, 3))
        for frame in np.unique(frames):
            pairs = np.flatnonzero(frames == frame)
            nodes = np.concatenate([pairs, pairs + n])
            p, q = rest[nodes] - rest[nodes].mean(axis=0), now[nodes] - now[nodes].mean(axis=0)
            u, _, vt = np.linalg.svd(p.T @ q)
            d = np.sign(np.linalg.det(vt.T @ u.T)) or 1.0
            out[pairs] = vt.T @ np.diag([1.0, 1.0, d]) @ u.T
        return out

    @classmethod
    def _tie_targets(
        cls,
        xa: np.ndarray,
        xb: np.ndarray,
        offsets: np.ndarray,
        rest: np.ndarray,
        frames: np.ndarray,
        lead: np.ndarray | None = None,
    ) -> np.ndarray:
        turned = np.einsum("nij,nj->ni", cls._tie_turn(xa, xb, rest, frames), offsets)
        mid = 0.5 * (xa + xb) + (0.0 if lead is None else lead)
        return np.concatenate([mid + 0.5 * turned, mid - 0.5 * turned])

    def tie_stretch(
        self,
        entity_name: str,
        a: np.ndarray,
        b: np.ndarray,
        offsets: np.ndarray,
        rest: np.ndarray,
        frames: np.ndarray | None = None,
        *,
        world: int = 0,
        turned: bool = False,
    ) -> np.ndarray | tuple[np.ndarray, np.ndarray]:
        """How far each pair is from its offset now, ``(a - b) - R offsets`` ``[n, 3]`` [m], ``R`` as :meth:`tie` turns it.

        Tied or not: a tie's pull on each side is ``stiffness`` times half of it, and a pair untied reads how far
        it is from closing again. ``turned``: also ``R offsets``, the offsets as the pairs hold them now.
        """
        entry = self._entry(entity_name, world)
        now = np.asarray(entry["read"](), dtype=np.float64).reshape(-1, 3)
        start = int(entry["start"])
        xa, xb = now[np.asarray(a, dtype=np.int64) - start], now[np.asarray(b, dtype=np.int64) - start]
        frames = np.zeros(len(xa), dtype=np.int64) if frames is None else np.asarray(frames, dtype=np.int64)
        rest = np.asarray(rest, dtype=np.float64).reshape(-1, 3)
        held = np.einsum(
            "nij,nj->ni", self._tie_turn(xa, xb, rest, frames), np.asarray(offsets, np.float64).reshape(-1, 3)
        )
        return ((xa - xb) - held, held) if turned else (xa - xb) - held

    def set_tie_offsets(self, pin: int, offsets: np.ndarray) -> None:
        """Hold a tie's pairs at other offsets (in its rest frame, as :meth:`tie` took them) from the next substep."""
        entity, a, b, _, rest, frames = self._ties[int(pin)]
        self._ties[int(pin)] = (entity, a, b, np.asarray(offsets, dtype=np.float64).reshape(-1, 3), rest, frames)

    def tie_offsets_now(
        self,
        entity_name: str,
        a: np.ndarray,
        b: np.ndarray,
        rest: np.ndarray,
        frames: np.ndarray | None = None,
        *,
        world: int = 0,
    ) -> np.ndarray:
        """Each pair's offset ``a - b`` now, turned back into its rest frame: tied there, nothing pulls ``[n, 3]``."""
        entry = self._entry(entity_name, world)
        now = np.asarray(entry["read"](), dtype=np.float64).reshape(-1, 3)
        start = int(entry["start"])
        xa, xb = now[np.asarray(a, dtype=np.int64) - start], now[np.asarray(b, dtype=np.int64) - start]
        frames = np.zeros(len(xa), dtype=np.int64) if frames is None else np.asarray(frames, dtype=np.int64)
        turn = self._tie_turn(xa, xb, np.asarray(rest, dtype=np.float64).reshape(-1, 3), frames)
        return np.einsum("nji,nj->ni", turn, xa - xb)

    TIE_LEAD_MAX = 2.0e-3
    """The most [m] a tie leads its pairs' midpoints by in one engine step (:meth:`_aim_ties`)."""

    TIE_LEAD_SMOOTHING = 0.05
    """The weight of one engine step's travel in a tie's lead (:meth:`_smoothed_lead`): the lead is the travel's
    running mean over about ``1 / TIE_LEAD_SMOOTHING`` steps, not the last step's travel. Led by the raw last step,
    a tie aimed each node a further step along whatever way it had just moved -- negative damping: a bag sealed
    shut at rest picked up its own engine noise, buzzed at 0.1-0.2 m/s and hopped off the bench within a second
    (fix 2026-11-13; every closed seal on SuperDex). A hand's steady pull still leads it by its full travel."""

    def _smoothed_lead(self, pin: int, travel: np.ndarray) -> np.ndarray:
        """One tie's lead from its pairs' midpoints' last travel: a running mean of it, capped at TIE_LEAD_MAX."""
        a = float(self.TIE_LEAD_SMOOTHING)
        prev = self._tie_lead.get(pin)
        lead = travel.copy() if prev is None or prev.shape != travel.shape else (1.0 - a) * prev + a * travel
        if prev is None:
            lead *= a  # starting from rest: no step's travel is trusted alone
        self._tie_lead[pin] = lead
        size = np.linalg.norm(lead, axis=1, keepdims=True)
        return lead * np.minimum(1.0, self.TIE_LEAD_MAX / np.maximum(size, 1.0e-12))

    def _aim_ties(self) -> None:
        """Every tie at its pairs' midpoints, from where the engine left the nodes: once per engine substep.

        Aimed at where the midpoints will be, not where they are: each led by its own last step's travel (at
        most :data:`TIE_LEAD_MAX`). Aimed where they are, a pair moving at ``v`` was held ``v dt`` behind --
        a drag on the whole mouth, and as a hand drew the lip up 60 mm/s the bottom lip lagged the top one by
        it and read 1.2-1.9 N of pull across three points (``verify_rss.py``) that nothing was pulling with.
        """
        positions: dict[tuple[str, int], np.ndarray] = {}
        for pin, (entity, a, b, offsets, rest, frames) in self._ties.items():
            world = self._pin_world.get(pin, 0)
            entry = self._entry(entity, world)
            key = (entity, world)
            if key not in positions:
                positions[key] = np.asarray(entry["read"](), dtype=np.float64).reshape(-1, 3)
            now, start = positions[key], int(entry["start"])
            xa, xb = now[a - start], now[b - start]
            mid = 0.5 * (xa + xb)
            last = self._tie_mid.get(pin)
            lead = None
            if last is not None and not self.rig.teleport:
                lead = self._smoothed_lead(pin, mid - last)
            self._tie_mid[pin] = mid
            self.set_pin_targets(pin, self._tie_targets(xa, xb, offsets, rest, frames, lead))

    def ride(
        self, pin: int, body: int, local: np.ndarray, *, feedback: bool = False, feedback_cap: float | None = None
    ) -> None:
        """Carry one pin on a Newton body: its targets are ``local`` ``[n, 3]`` in the body's frame.

        Aimed by :meth:`tick` before **every engine substep**, from the body's
        pose swept through the control step the way the mirrors' are -- so the
        nodes keep up with a moving hand. Re-aimed once a control step from the
        outside instead, from the hand as it stood before the step, they
        trailed it by that step's travel: 5.2 mm at 0.3 m/s on the cable demo.
        Calling it again moves the offsets. :meth:`unpin` ends the ride.

        ``feedback``: the body feels the nodes too. Each node's constraint pulls
        it toward its target with ``stiffness`` times their gap, so the body is
        pulled toward the node with the same force, at the target; the tick hands
        that back as a ``body_f`` wrench the way it hands back the contact
        wrenches (:meth:`pin_reactions`), shaped by the same filter and cap. Read
        at the end of the engine's step, a node's gap is what its load stretches
        the constraint by -- the bag's weight on a strip it hangs from, a hand's
        pull through the cloth -- not the step's travel, which the implicit solve
        has already taken up. It needs the island's wrench feedback (a two-way
        mirror on a moving body), and says so once when there is none.

        The hand-back is explicit, a step behind, so it is for nodes that follow
        their body freely -- a label on a box -- and not for a light body the
        cloth holds back: a 2 g strip riding a bag's lip, the pull fed back each
        control step at 2000 N/m a node, was flung off in a few steps
        (``K dt^2 / m`` in the hundreds). ``feedback_cap`` bounds what one node
        hands back [N]: a bond's strength, past which it would have let go.
        """
        self._books()
        if pin not in self._pins:
            raise KeyError(f"no pin {pin}")
        local = np.asarray(local, dtype=np.float64).reshape(-1, 3)
        if len(local) != len(self._pins[pin]):
            raise ValueError(f"pin {pin} holds {len(self._pins[pin])} nodes; {len(local)} offsets given")
        self._riders[int(pin)] = (int(body), local)
        if feedback and int(body) >= 0:
            self._fed.add(int(pin))
            if feedback_cap is not None:
                self._fed_cap[int(pin)] = float(feedback_cap)
            if not (self.feedback_enabled and self.apply_wrenches is not None) and not self._fed_warned:
                self._fed_warned = True
                warnings.warn(
                    f"superdex island {self.recipe.get('island')!r}: a pin rides body {body} with feedback, but the "
                    "island hands no wrenches back (no two-way mirror on a moving body); the body will not feel it",
                    stacklevel=2,
                )
        else:
            self._fed.discard(int(pin))

    def pin_pull(self, pin: int, positions: dict[str, np.ndarray] | None = None) -> np.ndarray | None:
        """What one riding pin's constraints pull its body with now: ``[n, 3]`` per node [N], or ``None``.

        ``stiffness * (node - target)``, the target where the body held it at the end of the last tick, the
        nodes where that tick left them: one consistent reading whenever it is taken. ``None`` for a pin
        that does not ride a body or has not been ticked yet. ``positions`` caches each entity's node
        positions (``{entity: [count, 3]}``, world) for a caller reading several pins.
        """
        if pin not in self._pins or pin not in self._riders or pin not in self._pin_nodes:
            return None
        entity, nodes, stiffness = self._pin_nodes[pin]
        body, local = self._riders[pin]
        pose = self._rider_prev.get(body)
        if pose is None:
            return None
        entry = self._entry(entity, self._pin_world.get(pin, 0))
        positions = {} if positions is None else positions
        if entity not in positions:
            positions[entity] = np.asarray(entry["read"](), dtype=np.float64).reshape(-1, 3)
        target = pose[:3] + local @ quat_to_mat(pose[3:7]).T
        return stiffness * (positions[entity][nodes - int(entry["start"])] - target)

    def _implicit_pulls(
        self,
        reactions: dict[int, np.ndarray],
        poses: dict[int, np.ndarray],
        state: Any,
        dt: float,
        soft: dict[int, dict[str, np.ndarray]] | None = None,
    ) -> dict[int, np.ndarray]:
        """The fed pins' pulls as backward Euler hands them to their bodies over the next control step.

        The hand-back is a zero-order hold one step late, so it is explicit Euler on the bond springs: stable only
        while ``K dt^2 / m`` is well under one. A 2 g strip on a bag's lip and a liner at 50 Hz is in the hundreds,
        and its inertia about its long axis (~4e-8 kg m^2) is smaller still: ef6fe8df's strip flipped in 3-5 steps
        and flew metres. Here each body's bonds are taken implicitly: with ``M`` its 6x6 mass (world inertia), ``Kg =
        sum k_i J_i^T J_i`` the bonds' stiffness at their points (``J_i = [I, -[r_i]x]``), ``f`` their pulls now and
        ``F`` its weight, the body's velocity
        at the end of the step is ``v1 = (M + dt^2 Kg)^-1 (M v + dt (F + f))`` and each bond hands back its pull at
        that end: ``f_i - k_i dt (v1 + w1 x r_i)``, with the rigid solver's last-step contacts on the body as
        constraints on ``v1`` (:meth:`_solve_contacted`). Same springs, same equilibrium (a body at rest on its bonds feels
        exactly its load: ``v1 = 0`` there), no new numbers; for a heavy body (``k dt^2 / m`` small) it is ``f_i``.
        A body with no mass (static, kinematic) is handed its pulls as they are.

        ``soft`` (:meth:`_ridden_samples`) are the deformables' contact samples on a ridden body's stand-in, SuperDex's
        own per-sample force at the same state as the pulls. They enter like the bonds: their force in ``F``, and their
        stiffness -- the engine's contact, far stiffer than a bond -- as what it is in the limit, a constraint: the
        body may not close on a sample faster than its gap allows (the sample's own normal velocity less
        ``gap / dt``). Their hand-back is the reported force plus the constraint's impulse over the step, stored in
        ``self._soft_handed`` ``{body: (force, torque, com)}``. A label glued to a 2 g strip presses it where its bonds
        pull it; handed back a ramped step late, the press fought the implicit pulls (bond pull 64-512x the strip's
        weight, never at rest).
        """
        if not hasattr(self, "_soft_handed"):
            self._soft_handed = {}
        if not reactions or dt <= 0.0:
            return reactions
        model = self.model
        mass = model.body_mass.numpy()
        inertia = model.body_inertia.numpy()
        com_local = model.body_com.numpy()
        qd = state.body_qd.numpy()
        gravity = model.gravity.numpy() if hasattr(model.gravity, "numpy") else model.gravity
        gravity = np.asarray(gravity, dtype=np.float64).reshape(-1)[:3]
        by_body: dict[int, list[int]] = {}
        for pin in reactions:
            by_body.setdefault(self._riders[pin][0], []).append(pin)
        out = dict(reactions)
        contacts = self._contact_rows(set(by_body))
        if contacts is None:
            if not getattr(self, "_warned_no_contacts", False):
                self._warned_no_contacts = True
                log.warning("fed pins: no MuJoCo solver to read contact wrenches from; outside force is gravity alone")
            contacts = {}
        for body, pins in by_body.items():
            m = float(mass[body])
            if not m > 0.0:
                continue
            pose = poses[body]
            rot = quat_to_mat(pose[3:7])
            com = pose[:3] + rot @ np.asarray(com_local[body], dtype=np.float64)
            big_m = np.zeros((6, 6))
            big_m[:3, :3] = m * np.eye(3)
            big_m[3:, 3:] = rot @ np.asarray(inertia[body], dtype=np.float64).reshape(3, 3) @ rot.T
            stiff = np.zeros((6, 6))
            force = np.zeros(6)
            arms: dict[int, tuple[np.ndarray, float]] = {}
            for pin in pins:
                local = self._riders[pin][1]
                k = float(self._pin_nodes[pin][2])
                r = pose[:3] + local @ rot.T - com
                arms[pin] = (r, k)
                pulls = reactions[pin]
                force[:3] += pulls.sum(axis=0)
                force[3:] += np.cross(r, pulls).sum(axis=0)
                # sum_i k J_i^T J_i, J_i = [I, -[r_i]x]: [[nI, -[S]x], [[S]x, sum(|r|^2 I - r r^T)]] times k
                n, s1 = len(r), r.sum(axis=0)
                cross_s = np.array([[0.0, -s1[2], s1[1]], [s1[2], 0.0, -s1[0]], [-s1[1], s1[0], 0.0]])
                stiff[:3, :3] += k * n * np.eye(3)
                stiff[:3, 3:] += -k * cross_s
                stiff[3:, :3] += k * cross_s
                stiff[3:, 3:] += k * (np.einsum("ij,ij->", r, r) * np.eye(3) - r.T @ r)
            # The outside force is gravity; the rigid solver's last-step contacts enter as what they are, constraints
            # (no motion into a support, friction cone), so a heavy body resting on a table hands its bonds f' = f.
            # Taken as a force instead they count the support's reaction to last step's hand-back twice and ratchet
            # (a 2 g strip pinned to the table under its lifted label). The soft contacts are handed back on their
            # own (ramped) path, and counting them here as well made the bonds push the body into the sheet that
            # pressed it (a 2 g strip under a label: 0 -> 20 N of contact in two steps).
            rest = np.zeros(6)
            rest[:3] = m * gravity
            v = np.asarray(qd[body], dtype=np.float64)[:6]
            touching = contacts.get(body) if contacts else None
            pressed = soft.get(body) if soft else None
            n_rigid = 0
            if pressed is not None and len(pressed["pos"]):
                arms_c = pressed["pos"] - com
                f_soft = pressed["force"].sum(axis=0)
                t_soft = np.cross(arms_c, pressed["force"]).sum(axis=0)
                force[:3] += f_soft
                force[3:] += t_soft
            if touching or (pressed is not None and len(pressed["pos"])):
                jac, floor, mus = [], [], []
                for point, normal, t1, t2, mu, other, gap in touching or ():
                    arm = point - com
                    for d in (normal, t1, t2):
                        jac.append(np.concatenate([d, np.cross(arm, d)]))
                    # the far body's point velocity (static: none), and the gap the body may close this step
                    far = 0.0
                    if other >= 0 and float(mass[other]) > 0.0:
                        po = poses[other] if other in poses else None
                        vo = np.asarray(qd[other], dtype=np.float64)[:6]
                        if po is not None:
                            co = po[:3] + quat_to_mat(po[3:7]) @ np.asarray(com_local[other], dtype=np.float64)
                            far = float(normal @ (vo[:3] + np.cross(vo[3:], point - co)))
                        else:
                            far = float(normal @ vo[:3])
                    floor.append(far - max(gap, 0.0) / dt)
                    mus.append(mu)
                n_rigid = len(floor)
                a_mat, b_vec = big_m + dt * dt * stiff, big_m @ v + dt * (rest + force)
                if pressed is not None and len(pressed["pos"]):
                    normals = pressed["normal"]
                    # one row per sample, frictionless: the sample's friction is in its reported force already
                    soft_jac = np.concatenate([normals, np.cross(arms_c, normals)], axis=1)
                    soft_floor = np.einsum("ij,ij->i", normals, pressed["v_soft"]) - np.maximum(pressed["gap"], 0.0) / dt
                    v1, push = self._solve_pressed(
                        a_mat, b_vec, np.asarray(jac).reshape(-1, 6), np.asarray(floor), np.asarray(mus), soft_jac, soft_floor
                    )
                    self._soft_handed[body] = (f_soft + push[:3] / dt, t_soft + push[3:] / dt, com)
                else:
                    v1 = self._solve_contacted(a_mat, b_vec, np.asarray(jac), np.asarray(floor), np.asarray(mus))
            else:
                v1 = np.linalg.solve(big_m + dt * dt * stiff, big_m @ v + dt * (rest + force))
            for pin in pins:
                r, k = arms[pin]
                out[pin] = reactions[pin] - k * dt * (v1[:3] + np.cross(v1[3:], r))
        return out

    def pin_reactions(self) -> dict[int, np.ndarray]:
        """:meth:`pin_pull` of every fed-back pin: ``{pin: [n, 3]}``."""
        positions: dict[str, np.ndarray] = {}
        out = {pin: self.pin_pull(pin, positions) for pin in sorted(self._fed)}
        return {pin: pull for pin, pull in out.items() if pull is not None}

    def _aim_riders(self, poses: dict[int, np.ndarray], teleport: bool, t: float) -> None:
        """Every riding pin onto its body, ``t`` of the way through this control step."""
        for pin, (body, local) in self._riders.items():
            now = poses[body]
            pose = now if teleport or body not in self._rider_prev else lerp_pose(self._rider_prev[body], now, t)
            self.set_pin_targets(pin, pose[:3] + local @ quat_to_mat(pose[3:7]).T)

    def has_pin(self, pin: int) -> bool:
        """Whether ``pin`` still stands: :meth:`unpin`, :meth:`unpin_all` and :meth:`restore_rest` each end one."""
        return int(pin) in self._pins

    def unpin(self, pin: int) -> None:
        self._books()
        scene = self.scene_of(self._pin_world.pop(int(pin), 0))
        self._riders.pop(int(pin), None)
        self._fed.discard(int(pin))
        self._fed_cap.pop(int(pin), None)
        self._pin_nodes.pop(int(pin), None)
        self._ties.pop(int(pin), None)
        self._tie_mid.pop(int(pin), None)
        self._tie_lead.pop(int(pin), None)
        for constraint in self._pins.pop(pin, ()):
            scene.destroy_constraint(constraint)

    def unpin_all(self) -> None:
        for pin in list(self._pins):
            self.unpin(pin)

    # ------------------------------------------------------------------ reset
    def place_actor(self, entity: str, world: int, positions: np.ndarray) -> bool:
        """Teleport one world's actor onto ``positions``; ``False`` if it has none.

        The channel a *drawn* deformable needs. An actor's rest coordinates are
        read off ``model.particle_q`` when this bridge is built, which is once,
        before any episode is known -- so a task whose foam is somewhere new
        every episode used to have to rebuild the model to say so. It can say it
        here instead: the lattice is the same lattice, rigidly moved, which is
        what a placement *is*, and a soft body's rest shape is invariant under
        one.

        ``positions`` is this actor's nodes in the Newton world frame, in the
        order the model holds them. They are written through the actor's own
        root transform: identity for a soft body (recentering is off), so local
        **is** world there, and the centroid for a sheet or a bag, which
        :meth:`build_shell` solves about its own middle in float32 and reads
        back through the root (:meth:`root_reader`).

        Velocities go to zero and ``prev`` is refreshed from what the engine
        reports back, because a teleport is not motion: the first speed reading
        after one must not be the jump. The mirrors are marked for teleport for
        the same reason ``restore_rest`` marks them.

        A rod is refused by name, as a body on a rigid core is: the engine takes
        node positions on a soft body or a shell only, and a rod's builder moves
        its nodes once, as it is built, by holding them.
        """
        rows = np.asarray(positions, dtype=np.float64).reshape(-1, 3)
        touched: list[dict] = []
        moved = False
        for entry in self.actors_by_world.get(int(world), ()):
            if entry.get("entity") != str(entity):
                continue
            if "skinned" not in entry and entry["actor"].get_type() == self.physics.ActorType.ROD:
                # Asked anyway, the engine raises from inside ("CDisplacementSlice ... required"), open or closed.
                raise NotImplementedError(
                    f"{entity!r} is a rod: SuperDex sets the nodes of a soft body or a shell only, "
                    "so a rod starts where its spec lays it"
                )
            if len(rows) != int(entry["count"]):
                raise ValueError(f"{entity!r} in world {world} has {entry['count']} nodes, given {len(rows)}")
            actor = entry["actor"]
            if "skinned" in entry:
                # Its nodes are the skeleton's pose plus a deformation; a placement is a skeleton pose.
                raise NotImplementedError(f"{entity!r} has a rigid core: place it by its skeleton, not its nodes")
            rot, offset = _root_matrix(actor)  # local -> world, so world -> local is its inverse
            actor.set_node_positions_local(((rows - offset) @ rot).ravel())
            actor.set_node_velocities_local(np.zeros(rows.size, dtype=np.float64))
            touched.append(entry)
            moved = True
        if moved:
            # The registered queries still hold what the actor looked like before
            # the write, so a read here would hand back the OLD nodes -- silently,
            # and ``prev`` would then be a whole placement behind, which reads as
            # a metre-per-second slide on the first control step. ``restore_rest``
            # refreshes for the same reason and says so; this is that line.
            self.scene_of(world).step(0.0)
            for entry in touched:
                entry["prev"] = np.ascontiguousarray(
                    np.asarray(entry["read"]()).reshape(-1, 3), dtype=entry["prev"].dtype
                )
            self.rig.mark_teleport()
        return moved

    def capture_rest(self) -> None:
        """Record every scene's current state as what a reset returns to."""
        if self._rest_state is not None:
            for scene, rest in zip(self.scenes, self._rest_state, strict=True):
                scene.release_state(rest)
        self._rest_state = [scene.capture_state() for scene in self.scenes]

    def restore_rest(self) -> None:
        """Return every scene to its captured rest; the next tick teleports mirrors."""
        if self._rest_state is None:
            return
        # Restore demands the composition the capture saw: pins created since
        # are extra constraints and must go first, not survive the episode.
        self.unpin_all()
        for scene, rest in zip(self.scenes, self._rest_state, strict=True):
            scene.restore_state(rest, release_immediately=False)
            scene.step(0.0)  # refresh queries without advancing state
        for entry in self.actors:
            positions = np.asarray(entry["read"]()).reshape(-1, 3)
            entry["prev"] = np.ascontiguousarray(positions, dtype=entry["prev"].dtype)
        self.rig.mark_teleport()
        self._diverged_logged.clear()
        self._diverged_worlds = [False] * self.num_worlds
        if self.feedback_enabled and self.apply_wrenches is not None:
            self.apply_wrenches(self._acc.zero())


_CONSUMES = {
    # What each builder above actually reads off ``HostActor.params``; the
    # composer warns on anything an actor states outside its kind's set.
    # ``welds`` is read by ``_build_welds``, which joins every kind's stated
    # nodes alike: a weld stated on a sheet holds a second sheet hung off it
    # at 0.000 mm after a second, which falls 4.9 m without it, and on a bag
    # the same (``c1_shell_weld.py``; ``tests/test_superdex_sheet.py``).
    "shell": (
        "areal_density",
        "contact_padding",
        "contact_samples",
        "contact_penalty",
        "contact_smoothing",
        "contact_threshold",
        "friction",
        "friction_falloff",
        "mass_damping",
        "particle_radius",
        "poisson",
        "self_contact",
        "stiffness_damping",
        "thickness",
        "welds",
        "young",
    ),
    "tet": (
        "anchors",
        "boundary_samples",
        "collider",
        "contact_padding",
        "contact_penalty",
        "contact_smoothing",
        "contact_threshold",
        "density",
        "friction",
        "friction_falloff",
        "mass_damping",
        "rigid_core",
        "sdf_padding",
        "sdf_resolution",
        "stiffness_damping",
        "welds",
    ),
}
for _kind, _build in SuperdexBridge.BUILDERS.items():
    register_actor_builder(
        "superdex", _kind, _build, consumes=_CONSUMES[_kind], summary=f"SuperDex builds a {_kind} actor."
    )
del _kind, _build
