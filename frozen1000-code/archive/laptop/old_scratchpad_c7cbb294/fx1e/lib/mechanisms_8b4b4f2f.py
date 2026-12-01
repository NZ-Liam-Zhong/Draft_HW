# SPDX-License-Identifier: Apache-2.0
"""Building a scene's mechanisms: one MuJoCo weld row per join, between the two parts' bodies.

Called by the compiler once every entity has built and before the model is
finalized -- the one window in which both ends of a weld exist and rows can
still be added (the window a robot's vacuum cups use, ``after_scene_built``).
Each :class:`~robosimstudio.specs.mechanism.MechanismSpec` becomes one row of
Newton's ``mujoco:equality_constraint`` table: type WELD, body 1 the part ``a``
and body 2 the part ``b`` (-1, the world, for a static part), ``relpose`` the
two bodies' relative pose as built (``b`` in ``a``'s frame: the mated pose),
enabled iff the initial state is the joined one.
:class:`~robosimstudio.core.mechanisms.Mechanisms` switches it from there.

A plug is a snap whose row is as stiff as a screw's (:data:`SCREW_ROW`). A screw gets three rows: the seated weld (at its seated pose: the as-built pose,
less ``travel`` along the axis) and the two threaded ones -- WELD rows with
``torquescale`` 0, each pinning one point of the screw's axis (its origin, and
``anchor_len`` along it) to the hole's axis -- and its free joint's rotational
dofs carry the thread friction while it is threaded.

A seal (``rss.seal``) has no row: its two lips' mouth nodes are tied in pairs
in the host engine (``SuperdexBridge.tie``), one tie per point, laid out here
(:func:`seal_ties`) and made once the scene is ready. A stick (``rss.stick``)
has no row either: its bonds are pins from the sheet's nodes to the nearest
points of the body's colliders (:func:`stick_pins`), laid where the settled
sheet lies.

A latch (``rss.latch``) has no row and no joint of its own: it reads a key that
is already built -- an asset's own joint, found by its name among the joints of
the entity it names (:func:`latch_joint`), or a button's joint -- and the
screen shapes whose colour it sets are found here (:func:`screen_shapes`).

A join, snap or plug may name a soft part on one side (an entity with
particles and no body: a SuperDex sponge, soft body, sheet or rod). It has no
row either: :func:`soft_patch` lays out a patch of the soft part's nodes (the
ones within ``reach`` of the rigid part's surface where the two are joined, or
``nodes``) held at their places in the rigid part's frame by one host-engine
pin that rides its body, made once the scene is ready. Soft-to-soft is refused.

A button and a switch (``rss.button``, ``rss.switch``) have no row either: their
part is built on a real joint instead of a free one. While the part's entity
builds, :func:`mounting` stands in for ``builder.add_body`` and adds the link on
a prismatic (a button) or revolute (a switch) joint at the pose it is built at,
with its stops as joint limits and its spring as MuJoCo's passive joint spring
(``mujoco:dof_passive_stiffness`` about ``mujoco:dof_springref``); the
entity's own free-joint coordinates are then disowned (it has none to write
at a reset). A static device (or none) is the world, so the joint's parent is
the world where the part stands. A device that moves -- a hand-held drill, a
phone turned over, a breaker carried in a batch, a link of an articulated
printer or a hinged cabinet door -- is the joint's parent instead: the part is
built right after its device (:func:`order_for_mounts`) and its joint appended
to the device's articulation, so MuJoCo steps it as a child of the device's
body and it travels with it. :func:`add_mechanism_rows` turns off the part's
contacts with its device (it travels into its housing).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

import newton
import numpy as np

from robosimstudio.core.math import quat_to_mat
from robosimstudio.core.mechanisms import Mechanism, Pin, SealPoint, relative_pose
from robosimstudio.specs.mechanism import SOFT_HOLD, SOFT_REACH, SOFT_TRAVEL

__all__ = [
    "SCREW_ROW",
    "add_mechanism_rows",
    "body_surface",
    "latch_joint",
    "screen_shapes",
    "device_mounts",
    "mounting",
    "nearest_on_body",
    "order_for_mounts",
    "resolve_part",
    "seal_ties",
    "soft_patch",
    "stick_pins",
]

SCREW_ROW = {"mujoco:eq_solref": (0.004, 1.0), "mujoco:eq_solimp": (0.9999, 0.9999, 0.001, 0.5, 2.0)}
"""A screw's rows: as stiff as MuJoCo goes, and a linear spring. A weld's stiffness is an acceleration, so
what it holds scales with the body's inertia, and a screw is light: on a 20 g bolt (2.5e-7 kg m^2 about its
axis) the default row (0.02 s, impedance 0.9 -> 0.95 over 1 mm) gives way 3 rad under 0.01 N m. At two
steps' time constant (MuJoCo's floor at 500 Hz) and a flat impedance of 0.9999 (MuJoCo's ceiling) it holds
0.025 N m within 0.4 mrad and a 1 N side push within 1 um, and the load reads straight off the stretch (a
steep impedance curve makes that inversion ill-conditioned). What it holds per radian of twist is about
``1.6e8 * I_axis`` N m, so a crack torque far above that (N m on a gram-scale screw) shows as a visible twist
before it cracks."""


DEVICE_STEPS = 4.0
"""A button's or switch's joint carries armature ``|k| (DEVICE_STEPS dt)^2``: its spring's period is then at least
``2 pi DEVICE_STEPS`` solver steps, whatever the cap weighs. A 5 g key on a 1100 N/m spring rings at 75 Hz, and
at 500 Hz its spring, its stop's preload and a finger's push went unstable; with the armature (~70 g on that key,
along its push only) it holds within 0.05 mm of its stop at rest and reads the spring within 0.05 mm under a push
(``tests/test_mechanism_device_cpu.py``). A finger pushing it feels that much more inertia, which at hand speeds
is a few hundredths of a newton."""

LIMIT_STIFFNESS = 256.0
"""A device joint's stops are ``LIMIT_STIFFNESS * |k|`` stiff (critically damped against the armature): with the
armature above that is a stop ringing at a quarter of the solver rate, and a button's preload of half its press
force sinks it a 128th of its trigger depth into its stop."""


def screw_links(specs: Sequence[Any]) -> dict[str, dict[str, str]]:
    """Entity name -> {part body -> host body} for every ``rss.screw`` whose part names a body (``"entity/body"``).

    Such a part may be a link of an articulated asset (a terminal screw on its spindle joint); the asset cuts
    it loose from its joints at import, so the screw holds a free body (:func:`~robosimstudio.scene.build.imports.
    detach_bodies`). The host is the body ``into`` names when it is in the same asset (``""`` otherwise, or for
    the asset's root), so a part cut loose from a link rides that link. An asset that is not articulated, or a
    body that is already free, is unaffected (nothing holds it).
    """
    out: dict[str, dict[str, str]] = {}
    for spec in specs:
        if getattr(spec, "type", "") != "screw":
            continue
        entity, _, body = str(spec.b).partition("/")
        if not body:
            continue
        host_entity, _, host_body = str(spec.a or "").partition("/")
        out.setdefault(entity, {})[body] = host_body if host_entity == entity else ""
    return out


def device_mounts(specs: Sequence[Any]) -> dict[str, Any]:
    """Part name -> the button or switch that puts it on a joint; refuses a part two of them name."""
    out: dict[str, Any] = {}
    for spec in specs:
        if getattr(spec, "type", "") not in ("button", "switch"):
            continue
        part = str(spec.b).partition("/")[0]
        if part in out:
            raise ValueError(f"{spec.type} {spec.name!r}: {part!r} is already {out[part].name!r}'s part")
        out[part] = spec
    return out


def order_for_mounts(specs: Sequence[Any], mounts: dict[str, Any]) -> list[Any]:
    """``specs`` (things to build, each with a ``name``) with every button's or switch's part right after its device.

    A part on a moving device is a link of the device's articulation, whose joints must be contiguous: nothing
    may build between the device and its parts. A part whose device is not among ``specs`` (a static device,
    built with the scenery, or the world) keeps its place.
    """
    specs = list(specs)
    names = [str(getattr(s, "name", "")) for s in specs]
    parts = {
        part: str(spec.a).partition("/")[0]
        for part, spec in mounts.items()
        if spec.a and str(spec.a).partition("/")[0] in names and part in names
    }
    if not parts:
        return specs
    out = [s for s in specs if str(getattr(s, "name", "")) not in parts]
    for part, device in parts.items():
        if device in parts:
            raise ValueError(f"{mounts[part].type} {mounts[part].name!r}: its device {device!r} is itself a mounted part")
    for part, device in sorted(parts.items(), key=lambda kv: names.index(kv[0]), reverse=True):
        at = next(i for i, s in enumerate(out) if str(getattr(s, "name", "")) == device)
        out.insert(at + 1, specs[names.index(part)])
    return out


def _mount_parent(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any) -> int:
    """The body a button's or switch's joint hangs off: its device's, if that moves; -1 (the world) if it does not.

    Raises:
        ValueError: The device moves but has not been built yet (it must build before its parts).
    """
    if not spec.a:
        return -1
    device_name = str(spec.a).partition("/")[0]
    if not any(getattr(e, "name", None) == device_name for e in entities):
        return -1  # not built in this loop: scenery, which is static
    device = resolve_part(builder, entities, spec.a, spec.name)
    return -1 if _is_static(builder, device) else int(device)


def _append_to_articulation(builder: newton.ModelBuilder, spec: Any, parent: int, joint: int) -> int:
    """Put ``joint`` (a part's, on ``parent``) in the articulation ``parent`` is a link of; returns its index."""
    owner = next(
        (j for j, c in enumerate(builder.joint_child) if int(c) == parent and int(builder.joint_articulation[j]) >= 0),
        None,
    )
    if owner is None:
        raise ValueError(
            f"{spec.type} {spec.name!r}: its device {spec.a!r} is a body in no articulation, so its part cannot be "
            "a link of it"
        )
    art = int(builder.joint_articulation[owner])
    if int(builder.articulation_end[art]) != int(joint):
        raise ValueError(
            f"{spec.type} {spec.name!r}: something was built between its device {spec.a!r} and its part {spec.b!r}; "
            "a part on a moving device must build right after it (its joint joins the device's articulation)"
        )
    builder.articulation_end[art] = int(joint) + 1
    builder.joint_articulation[joint] = art
    return art


@contextmanager
def mounting(
    builder: newton.ModelBuilder,
    entity: Any,
    mounts: dict[str, Any],
    mounted: dict[str, dict],
    *,
    sim_dt: float,
    entities: Sequence[Any] = (),
) -> Iterator[None]:
    """While ``entity`` builds, its first ``add_body`` is a link on the joint of the button or switch naming it.

    ``mounted[mechanism name]`` gets ``{"body", "joint", "articulation", "parent"}``. The entity's free-joint
    coordinates (``coord_start``/``dof_start``) are disowned once it has built: its part has none, and a reset
    writing seven of them over its one would corrupt every coordinate after it.

    ``entities`` are the ones built so far. A device among them that moves is the joint's parent (the part
    joins its articulation); a static one, or none, is the world.
    """
    spec = mounts.get(getattr(entity, "name", None))
    if spec is None:
        yield
        return
    import warp as wp

    made: dict[str, int] = {}
    original = builder.add_body

    def add_body(*, xform=None, label=None, **kwargs):
        if made:
            return original(xform=xform, label=label, **kwargs)
        parent = _mount_parent(builder, entities, spec)
        body = int(builder.add_link(xform=xform, label=label, **kwargs))
        pose = wp.transform_identity() if xform is None else xform
        if parent >= 0:
            # the part's rest pose in its device's frame: the joint rides the device
            p = np.asarray(pose, dtype=np.float64).reshape(7)
            rel = relative_pose(np.asarray(builder.body_q[parent], dtype=np.float64).reshape(7), p)
            pose = wp.transform(wp.vec3(*map(float, rel[:3])), wp.quat(*map(float, rel[3:7])))
        joint = _device_joint(builder, spec, body, pose, float(sim_dt), label or spec.name, parent=parent)
        if parent >= 0:
            art = _append_to_articulation(builder, spec, parent, joint)
        else:
            builder.add_articulation([joint], label=f"{label or spec.name}_articulation")
            art = int(builder.articulation_count) - 1
        made.update(body=body, joint=int(joint), articulation=art, parent=parent)
        return body

    def disown() -> None:
        for attribute in ("coord_start", "dof_start"):
            if made and hasattr(entity, attribute):
                setattr(entity, attribute, -1)

    def write_initial_q(*args, **kwargs):
        # A rigid entity seeds its free joint's seven coordinates here, inside its own build: not this one's.
        if made:
            return disown()
        return seed(*args, **kwargs)

    seed = getattr(entity, "write_initial_q", None)
    builder.add_body = add_body
    if callable(seed):
        entity.write_initial_q = write_initial_q
    try:
        yield
    finally:
        del builder.add_body
        if callable(seed):
            del entity.write_initial_q
    if made:
        mounted[spec.name] = made
        disown()


def _device_joint(
    builder: newton.ModelBuilder, spec: Any, body: int, pose: Any, dt: float, label: str, *, parent: int = -1
) -> int:
    """The button's prismatic or the switch's revolute joint from ``parent`` (the world, or a moving device's
    body) to ``body`` where it is built; ``pose`` is the part's rest pose in ``parent``'s frame."""
    import warp as wp

    stiffness, rest = spec.spring
    armature = abs(stiffness) * (DEVICE_STEPS * dt) ** 2
    limit_ke = LIMIT_STIFFNESS * abs(stiffness)
    common = {
        "child": body,
        "axis": tuple(float(v) for v in spec.axis),
        "limit_ke": limit_ke,
        "limit_kd": 2.0 * float(np.sqrt(limit_ke * armature)),
        "armature": armature,
        "damping": 2.0 * float(np.sqrt(abs(stiffness) * armature)),
        "friction": 0.0,
        "label": f"{label}_{spec.type}",
        "custom_attributes": {
            key: value
            for key, value in {"mujoco:dof_passive_stiffness": stiffness, "mujoco:dof_springref": rest}.items()
            if key in builder.custom_attributes
        },
    }
    if len(common["custom_attributes"]) != 2:
        raise ValueError(
            f"{spec.type} {spec.name!r}: its spring is MuJoCo's passive joint spring, and this arrangement registers "
            "no MuJoCo backend; build the scene with physics=rss.MUJOCO_500HZ"
        )
    if spec.type == "button":
        return int(
            builder.add_joint_prismatic(
                parent=int(parent),
                parent_xform=pose,
                child_xform=wp.transform_identity(),
                limit_lower=0.0,
                limit_upper=float(spec.throw),
                **common,
            )
        )
    pivot = wp.transform(tuple(float(v) for v in spec.pivot), wp.quat_identity())
    off, on = spec.ends
    return int(
        builder.add_joint_revolute(
            parent=int(parent),
            parent_xform=wp.transform_multiply(pose, pivot),
            child_xform=pivot,
            limit_lower=float(off),
            limit_upper=float(on),
            **common,
        )
    )


def _entity(entities: Sequence[Any], name: str, mechanism: str) -> Any:
    entity = next((e for e in entities if getattr(e, "name", None) == name), None)
    if entity is None:
        names = sorted(str(getattr(e, "name", "")) for e in entities)
        raise KeyError(f"mechanism {mechanism!r}: no part called {name!r} in the scene; it has {names}")
    return entity


def _particles(entity: Any, mechanism: str) -> np.ndarray:
    owned = getattr(entity, "owned_particles", None)
    particles = np.asarray(owned() if callable(owned) else [], dtype=np.int64).reshape(-1)
    if not len(particles):
        raise ValueError(f"mechanism {mechanism!r}: {entity.name!r} has no particles to hold; name a sheet or a bag")
    return particles


def seal_ties(entity: Any, spec: Any, start: int) -> list[SealPoint]:
    """A seal's points: each its pairs of lip nodes across the mouth, as the bag lays them (model indices)."""
    rows = entity.spec.seal_rows(int(spec.points), int(spec.inset))
    closed = spec.initial_state == spec.joined_state
    return [
        SealPoint(
            a_nodes=start + np.asarray(r["top"], dtype=np.int64),
            b_nodes=start + np.asarray(r["bottom"], dtype=np.int64),
            frames=np.asarray(r["columns"], dtype=np.int64),
            stiffness=float(spec.hold),
            joined=closed,
        )
        for r in rows
    ]


def nearest_on_body(model: Any, body: int, points: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The nearest point of ``body``'s colliders to each of ``points`` (all in the body's frame).

    Every collision shape on the body counts, whatever its kind -- box, sphere, capsule, cylinder, cone, a
    mesh or a convex hull -- as the triangles the host engine's collider is baked from
    (:meth:`~robosimstudio.engines.geometry.ShapeGeometry.mesh`). Returns ``(nearest [n, 3], normal [n, 3],
    distance [n])``: the normal points out of the surface toward the point (the face's where the point is on it),
    the distance is signed, negative inside.

    Raises:
        ValueError: The body has no collision shape a surface can be read off.
    """
    return nearest_on_surface(body_surface(model, body), points)


def body_surface(model: Any, body: int) -> list:
    """``body``'s colliders as trimesh pieces in its frame (what :func:`nearest_on_body` measures against).

    Raises:
        ValueError: The body has no collision shape a surface can be read off.
    """
    import trimesh

    from robosimstudio.engines.geometry import read_shape_geometry, shape_arrays

    arrays = shape_arrays(model)
    flags = model.shape_flags.numpy()
    collide = int(newton.ShapeFlags.COLLIDE_SHAPES)
    pieces = []
    for shape in np.flatnonzero(arrays["body"] == int(body)):
        if not int(flags[shape]) & collide:
            continue
        geom = read_shape_geometry(model, int(shape), arrays=arrays)
        mesh = geom.mesh() if geom is not None else None
        if mesh is None:
            continue
        vertices, faces = mesh
        local = np.asarray(geom.local, dtype=np.float64)
        vertices = local[:3] + vertices @ quat_to_mat(local[3:7]).T
        pieces.append(trimesh.Trimesh(vertices=vertices, faces=faces, process=False))
    if not pieces:
        raise ValueError(f"body {body} has no collision shape to stick to")
    return pieces


def nearest_on_surface(pieces: list, points: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """:func:`nearest_on_body` against pieces :func:`body_surface` read: ``(nearest, normal, signed distance)``."""
    import trimesh

    points = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    best = np.full(len(points), np.inf)
    nearest = np.zeros_like(points)
    normal = np.zeros_like(points)
    signed = np.zeros(len(points))
    for mesh in pieces:
        closest, distance, face = trimesh.proximity.closest_point(mesh, points)
        face_normal = np.asarray(mesh.face_normals)[face]
        away = points - closest
        inside = np.einsum("ij,ij->i", away, face_normal) < 0.0
        unit = away / np.maximum(distance, 1.0e-12)[:, None]
        # out of the surface toward the point; inside a closed shape, away from it; on it, the face's
        out = np.where((distance > 1.0e-7)[:, None], np.where(inside[:, None], -unit, unit), face_normal)
        closer = distance < best
        best[closer] = distance[closer]
        nearest[closer] = closest[closer]
        normal[closer] = out[closer]
        signed[closer] = np.where(inside, -distance, distance)[closer]
    return nearest, normal, signed


def stick_pins(entity: Any, spec: Any, body: int):
    """A stick's bonds: a callable ``(model, state) -> [Pin]`` the stepper calls once the scene is ready.

    Every node of the sheet within ``reach`` of the body's surface (a contact radius counted, inside too)
    is bonded to the nearest point of it, in the body's frame: where it rests if it lies within a contact
    radius of the surface, else (further off, or inside) a contact radius off it along its normal. One pin
    per node, so each lets go alone.
    """
    particles = _particles(entity, spec.name)
    radius = particle_radius(entity)
    restick = bool(getattr(spec, "restick", False))

    def make(model: Any, state: Any) -> list[Pin]:
        q = state.particle_q.numpy().astype(np.float64)[particles]
        if body >= 0:
            pose = state.body_q.numpy().astype(np.float64)[body]
        else:
            pose = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
        rot = quat_to_mat(pose[3:7])
        local = (q - pose[:3]) @ rot
        owner = body
        if body < 0:
            raise ValueError(f"stick {spec.name!r}: {spec.b!r} is the world; stick to a body (a static one is fine)")
        nearest, normal, distance = nearest_on_body(model, owner, local)
        near = distance <= float(spec.reach) + radius
        if restick:
            # every node may bond: the ones laid on the body now (if it is built stuck), the rest when pressed on
            stuck = near if spec.initial_state == spec.joined_state else np.zeros(len(particles), dtype=bool)
            lie = np.where((distance >= 0.0) & (distance <= radius), distance, radius)
            return [
                Pin(
                    entity=entity.name,
                    nodes=particles,
                    body=int(owner),
                    local=nearest + lie[:, None] * normal,
                    stiffness=float(spec.hold),
                    feedback=True,
                    each=True,
                    alive=stuck.copy(),
                    cap=None if spec.break_force is None else float(spec.break_force),
                    laid=stuck.copy(),
                )
            ]
        if not near.any():
            raise ValueError(
                f"stick {spec.name!r}: no node of {spec.a!r} lies within {spec.reach} m of {spec.b!r}'s surface "
                f"(nearest {float(distance.min()):.4f} m); lay the sheet on it"
            )
        # Where the settled sheet rests on it, if it touches (a contact radius off it at most): a bond that
        # pulled a resting node down to a radius it does not rest at would carry that pull at rest.
        lie = distance[near]
        offset = np.where((lie >= 0.0) & (lie <= radius), lie, radius)
        anchors = nearest[near] + offset[:, None] * normal[near]
        return [
            Pin(
                entity=entity.name,
                nodes=particles[near],
                body=int(owner),
                local=anchors,
                stiffness=float(spec.hold),
                feedback=True,
                each=True,
                cap=None if spec.break_force is None else float(spec.break_force),
            )
        ]

    return make


def contact_radius(entity: Any) -> float:
    """A soft part's contact radius [m]: its material's ``particle_radius``, else a rod's own radius (its tube's)."""
    radius = particle_radius(entity)
    if radius > 0.0:
        return radius
    spec = getattr(entity, "spec", None)
    for value in (getattr(spec, "radius", None), getattr(getattr(spec, "material", None), "cord_radius", None)):
        try:
            if value is not None and float(value) > 0.0:
                return float(value)
        except (TypeError, ValueError):
            continue
    return 0.0


def particle_radius(entity: Any) -> float:
    """A deformable's contact radius [m] (its material's ``particle_radius``), 0 when it states none."""
    return float(getattr(getattr(getattr(entity, "spec", None), "material", None), "particle_radius", 0.0) or 0.0)



def _static_frame_compose(entities, part, rel):
    """``rel`` (given in a static entity's frame) in the world: its spec xform composed with ``rel``."""
    from robosimstudio.core.mechanisms import _pose_mul
    name = str(part).partition("/")[0]
    ent = next((e for e in entities if getattr(e, "name", None) == name), None)
    xf = getattr(getattr(ent, "spec", None), "xform", None)
    if xf is None or len(tuple(xf)) != 7:
        return rel
    return _pose_mul(np.asarray(tuple(xf), dtype=np.float64), np.asarray(rel, dtype=np.float64))

def resolve_part(builder: newton.ModelBuilder, entities: Sequence[Any], part: str, mechanism: str) -> int:
    """The body a mechanism names: ``"entity"`` or ``"entity/body"``. -1 is a static entity's world.

    An entity with one body is that body; one with several is its first (its
    root) unless the part names a body, matched by the last segment of its label
    or by the whole label. An entity that owns no body (a ``slab``: shapes on the
    world) is the world.
    """
    entity_name, _, body_name = str(part).partition("/")
    entity = next((e for e in entities if getattr(e, "name", None) == entity_name), None)
    if entity is None:
        names = sorted(str(getattr(e, "name", "")) for e in entities)
        raise KeyError(f"mechanism {mechanism!r}: no part called {entity_name!r} in the scene; it has {names}")
    owned = [int(b) for b in np.asarray(entity.owned_bodies()).reshape(-1)]
    if body_name:
        labels = builder.body_label
        hits = [b for b in owned if labels[b] == body_name or labels[b].split("/")[-1] == body_name]
        if len(hits) != 1:
            raise KeyError(
                f"mechanism {mechanism!r}: {entity_name!r} has {len(hits)} bodies called {body_name!r}; "
                f"its bodies are {[labels[b] for b in owned]}"
            )
        return hits[0]
    return owned[0] if owned else -1


def _is_static(builder: newton.ModelBuilder, body: int) -> bool:
    """Whether nothing moves ``body``: the world, a kinematic or massless body, or one welded to the world."""
    if body < 0:
        return True
    if int(builder.body_flags[body]) & int(newton.BodyFlags.KINEMATIC) or float(builder.body_mass[body]) <= 0.0:
        return True
    fixed = int(newton.JointType.FIXED)
    parent_of = {
        int(c): (int(p), int(t))
        for c, p, t in zip(builder.joint_child, builder.joint_parent, builder.joint_type, strict=True)
    }
    seen = set()
    while body >= 0 and body not in seen:
        seen.add(body)
        if body not in parent_of:
            return False  # a body with no joint is free
        parent, kind = parent_of[body]
        if kind != fixed:
            return False
        body = parent
    return True


def _body_pose(builder: newton.ModelBuilder, body: int) -> np.ndarray | None:
    if body < 0:
        return None
    return np.asarray(builder.body_q[body], dtype=np.float64).reshape(7)


def _start_pose(builder: newton.ModelBuilder, body: int) -> np.ndarray | None:
    """``body``'s pose at the coordinates its joints start at: a link's, through its revolute, prismatic and fixed
    joints from the first free (or world) ancestor -- where the reset's forward kinematics puts it.

    ``builder.body_q`` is a link's pose as the asset authored it, not where its JointSpec starts it: a screw into
    a hinged lid built open (2026-11-07) would take its seat against the closed lid, and the first step's weld
    would drag it there. A body with no such joint (free, or any other kind on the way) keeps ``body_q``.
    """
    if body < 0:
        return None
    from robosimstudio.core.math import compose_xforms
    from robosimstudio.core.math import quat_from_axis_angle

    kinds = {int(newton.JointType.REVOLUTE), int(newton.JointType.PRISMATIC), int(newton.JointType.FIXED)}
    parent_joint = {int(c): j for j, c in enumerate(builder.joint_child)}
    chain, b = [], int(body)
    while b >= 0 and b in parent_joint:
        j = parent_joint[b]
        if int(builder.joint_type[j]) not in kinds:
            break
        chain.append(j)
        b = int(builder.joint_parent[j])
    if not chain or (b >= 0 and b in parent_joint and int(builder.joint_type[parent_joint[b]]) != int(newton.JointType.FREE)):
        return _body_pose(builder, body)
    pose = _body_pose(builder, b) if b >= 0 else np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
    for j in reversed(chain):
        x_p = np.asarray(builder.joint_X_p[j], dtype=np.float64).reshape(7)
        x_c = np.asarray(builder.joint_X_c[j], dtype=np.float64).reshape(7)
        motion = np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0])
        kind = int(builder.joint_type[j])
        if kind != int(newton.JointType.FIXED):
            q = float(builder.joint_q[int(builder.joint_q_start[j])])
            axis = np.asarray(builder.joint_axis[int(builder.joint_qd_start[j])], dtype=np.float64).reshape(3)
            if kind == int(newton.JointType.REVOLUTE):
                motion[3:7] = quat_from_axis_angle(axis, q)
            else:
                motion[:3] = axis * q
        inv_c = relative_pose(x_c, None)
        pose = compose_xforms(compose_xforms(compose_xforms(pose, x_p), motion), inv_c)
    return pose


def add_mechanism_rows(
    builder: newton.ModelBuilder,
    entities: Sequence[Any],
    specs: Sequence[Any],
    mounted: dict[str, dict] | None = None,
) -> list[Mechanism]:
    """Add one weld row per mechanism and return what was built.

    ``mounted`` is what :func:`mounting` built for each button and switch (its part on its joint).

    Raises:
        KeyError: A part names nothing in the scene.
        ValueError: Both parts are static (nothing for the join to hold), two
            mechanisms share a name, or the builder has no MuJoCo equality table
            (the arrangement registers no MuJoCo backend).
    """
    if not specs:
        return []
    names = [s.name for s in specs]
    if len(set(names)) != len(names):
        raise ValueError(f"two mechanisms share a name: {sorted(n for n in set(names) if names.count(n) > 1)}")
    latches = [s for s in specs if getattr(s, "type", "") == "latch"]
    specs = [s for s in specs if getattr(s, "type", "") != "latch"]
    soft = {s.name: _soft_side(builder, entities, s) for s in specs if getattr(s, "type", "") in ("join", "snap", "plug")}
    welds = [
        s.name
        for s in specs
        if getattr(s, "type", "") not in ("seal", "stick", "button", "switch") and not soft.get(s.name)
    ]
    if welds and "mujoco:equality_constraint_type" not in builder.custom_attributes:
        raise ValueError(
            f"mechanisms {welds} need MuJoCo weld rows, and this arrangement registers no MuJoCo backend; "
            "build the scene with physics=rss.MUJOCO_500HZ"
        )
    from newton.solvers import SolverMuJoCo

    defaults = {
        key: attr.default
        for key, attr in builder.custom_attributes.items()
        if getattr(attr, "frequency", None) == "mujoco:equality_constraint"
    }
    weld = int(SolverMuJoCo.EqType.WELD)

    def add_row(spec, a, b, relpose, *, enabled, anchor=(0.0, 0.0, 0.0), torquescale=1.0, label="", stiff=False):
        values = {
            **defaults,
            **(SCREW_ROW if stiff else {}),
            "mujoco:equality_constraint_type": weld,
            "mujoco:equality_constraint_objtype": 1,  # mjOBJ_BODY
            "mujoco:equality_constraint_body1": int(a),
            "mujoco:equality_constraint_body2": int(b),
            "mujoco:equality_constraint_anchor": tuple(float(v) for v in anchor),
            "mujoco:equality_constraint_relpose": tuple(float(v) for v in relpose),
            "mujoco:equality_constraint_torquescale": float(torquescale),
            "mujoco:equality_constraint_label": f"rss:mechanism/{spec.name}{label}",
            "mujoco:equality_constraint_enabled": bool(enabled),
            "mujoco:equality_constraint_world": builder.current_world,
        }
        values = {k: v for k, v in values.items() if k in builder.custom_attributes}
        indices = builder.add_custom_values(**values)
        return int(indices["mujoco:equality_constraint_type"])

    built: list[Mechanism] = []
    for spec in specs:
        if soft.get(spec.name):
            built.append(_add_soft(builder, entities, spec, soft[spec.name]))
            continue
        if getattr(spec, "soft_fields", False):
            raise ValueError(
                f"{spec.type} {spec.name!r}: nodes, reach and hold are a soft part's, and neither {spec.a!r} nor "
                f"{spec.b!r} is one (both have rigid bodies)"
            )
        if getattr(spec, "type", "") == "seal":
            built.append(_add_seal(builder, entities, spec, add_row))
            continue
        if getattr(spec, "type", "") == "stick":
            built.append(_add_stick(builder, entities, spec))
            continue
        if getattr(spec, "type", "") in ("button", "switch"):
            built.append(_add_device(builder, entities, spec, (mounted or {}).get(spec.name)))
            continue
        a = resolve_part(builder, entities, spec.a, spec.name)
        b = resolve_part(builder, entities, spec.b, spec.name)
        if a == b:
            raise ValueError(f"mechanism {spec.name!r}: {spec.a!r} and {spec.b!r} are the same body")
        if _is_static(builder, a) and _is_static(builder, b):
            raise ValueError(
                f"mechanism {spec.name!r}: both {spec.a!r} and {spec.b!r} are static, so there is nothing for "
                "it to hold; make at least one of them a free part"
            )
        if getattr(spec, "type", "") == "screw":
            # a host (or screw) that is a link stands where its joints start it, not where the asset drew it;
            # a screw part cut loose from a link rides it, so it keeps the asset's pose relative to it
            rel = relative_pose(_start_pose(builder, a), _start_pose(builder, b))
            ride = _rides(entities, spec, a)
            if ride is not None:
                rel = ride
        else:
            rel = relative_pose(_body_pose(builder, a), _body_pose(builder, b))
        if getattr(spec, "mated", None) is not None:  # parts built apart: the pose they join at, b in a's frame
            rel = np.asarray(spec.mated, dtype=np.float64)
            if a < 0:  # PROTOTYPE 2026-11-12: a body-less static part (a slab) has a frame too -- its xform;
                # `mated` is given in it, as for a body, so compose it (it was taken as a world pose: in the floor)
                rel = _static_frame_compose(entities, spec.a, rel)
        if getattr(spec, "type", "") == "screw":
            built.append(_add_screw(builder, spec, a, b, rel, add_row))
            _filter_screw_host(builder, entities, spec, a, b)
            continue
        # A plug's row is a screw's (SCREW_ROW): a connector is a gram-scale part held hard, and on the default
        # row a 2 g flex connector stretched 14 mm off its seat under 1.3 N, short of its 1.5 N break force.
        row = add_row(spec, a, b, rel, enabled=spec.initial_state == spec.joined_state, stiff=spec.type == "plug")
        built.append(Mechanism(spec=spec, body_a=int(a), body_b=int(b), row=row, rel_pose=rel))
    # Latches last: one on a button reads that button's built joint.
    for spec in latches:
        built.append(_add_latch(builder, entities, spec, built))
    return built


def latch_joint(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any) -> int:
    """The joint a latch reads: ``"entity/joint"``, one of that entity's joints (a hinge or a slide) by its name.

    Matched by the last segment of the joint's label (or the whole label) among the joints whose child is one of
    the entity's bodies.
    """
    entity_name, _, joint_name = str(spec.source).partition("/")
    entity = _entity(entities, entity_name, spec.name)
    owned = {int(b) for b in np.asarray(entity.owned_bodies()).reshape(-1)}
    labels = list(builder.joint_label)
    mine = [j for j, c in enumerate(builder.joint_child) if int(c) in owned]
    hits = [j for j in mine if labels[j] == joint_name or str(labels[j]).split("/")[-1] == joint_name]
    if len(hits) != 1:
        raise KeyError(
            f"latch {spec.name!r}: {entity_name!r} has {len(hits)} joints called {joint_name!r}; its joints are "
            f"{[str(labels[j]).split('/')[-1] for j in mine]}"
        )
    j = hits[0]
    kinds = (int(newton.JointType.REVOLUTE), int(newton.JointType.PRISMATIC))
    if int(builder.joint_type[j]) not in kinds:
        raise ValueError(
            f"latch {spec.name!r}: {spec.source!r} is not a hinge or a slide (joint type {int(builder.joint_type[j])}); "
            "a latch reads a one-coordinate key"
        )
    return j


def screen_shapes(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any) -> np.ndarray:
    """The visible shapes a latch colours: per ``screen`` entry, an entity's, one body's, or one shape's.

    ``"entity"`` is every visible shape of the entity; ``"entity/body"`` those on that body (matched as
    :func:`resolve_part` matches a body); ``"entity/body/shape"`` (or ``"entity//shape"``) the shapes whose
    label's last segment is ``shape``.
    """
    visible = int(newton.ShapeFlags.VISIBLE)
    labels = list(builder.shape_label)
    out: list[int] = []
    for part in spec.screen:
        entity_name, _, rest = str(part).partition("/")
        body_name, _, shape_name = rest.partition("/")
        entity = _entity(entities, entity_name, spec.name)
        shapes = [int(s) for s in np.asarray(entity.range.shape_indices, dtype=np.int64).reshape(-1)]
        shapes = [s for s in shapes if int(builder.shape_flags[s]) & visible]
        if body_name:
            body = resolve_part(builder, entities, f"{entity_name}/{body_name}", spec.name)
            shapes = [s for s in shapes if int(builder.shape_body[s]) == body]
        if shape_name:
            shapes = [s for s in shapes if labels[s] == shape_name or str(labels[s]).split("/")[-1] == shape_name]
        if not shapes:
            raise KeyError(
                f"latch {spec.name!r}: screen {part!r} names no visible shape; {entity_name!r} has "
                f"{sorted({str(labels[s]).split('/')[-1] for s in entity.range.shape_indices})}"
            )
        out.extend(s for s in shapes if s not in out)
    return np.asarray(out, dtype=np.int64)


def _add_latch(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any, built: Sequence[Mechanism]) -> Mechanism:
    """A latch: the key it reads (an asset's joint, or a button's), and its screen's shapes."""
    buttons = {}
    for name in ([spec.source] if spec.source_kind == "button" else []) + [b for b, _ in spec.sets]:
        key = next((m for m in built if m.name == name), None)
        if key is None or getattr(key.spec, "type", "") != "button":
            raise KeyError(f"latch {spec.name!r}: no rss.button called {name!r} in the scene")
        buttons[name] = key
    if spec.source_kind != "joint":
        key = buttons[spec.source if spec.source_kind == "button" else spec.sets[0][0]]
        joint, body_a, body_b, art = key.joint, key.body_a, key.body_b, key.articulation
    else:
        joint = latch_joint(builder, entities, spec)
        body_a, body_b = int(builder.joint_parent[joint]), int(builder.joint_child[joint])
        art = int(builder.joint_articulation[joint])
    shapes = screen_shapes(builder, entities, spec) if spec.screen else np.zeros(0, dtype=np.int64)
    m = Mechanism(
        spec=spec,
        body_a=int(body_a),
        body_b=int(body_b),
        row=-1,
        rel_pose=relative_pose(_body_pose(builder, body_a), _body_pose(builder, body_b)),
        rows=dict.fromkeys(spec.states, ()),
        joint=int(joint),
        coord=int(builder.joint_q_start[joint]),
        dof=int(builder.joint_qd_start[joint]),
        articulation=int(art),
        screen_shapes=shapes,
    )
    if getattr(spec, "stamp", None):
        _stamp_setup(builder, entities, spec, m, exclude={int(body_a), int(body_b)})
    return m


def _shape_box(builder: newton.ModelBuilder, s: int) -> tuple[np.ndarray, np.ndarray] | None:
    """A shape's box in its own frame: (centre, half extents); None for a plane. Boxes exactly, round shapes by
    their bounding box (a cylinder / capsule / cone along its z), meshes by their vertices' bounds."""
    t = int(builder.shape_type[s])
    sc = np.asarray(builder.shape_scale[s], dtype=np.float64)[:3]
    G = newton.GeoType
    if t == int(G.BOX):
        return np.zeros(3), sc.copy()
    if t == int(G.SPHERE):
        return np.zeros(3), np.full(3, sc[0])
    if t in (int(G.CYLINDER), int(getattr(G, "CONE", -99))):
        return np.zeros(3), np.array([sc[0], sc[0], sc[1]])
    if t == int(G.CAPSULE):
        return np.zeros(3), np.array([sc[0], sc[0], sc[1] + sc[0]])
    src = builder.shape_source[s]
    if src is not None and hasattr(src, "vertices"):
        v = np.asarray(src.vertices, dtype=np.float64).reshape(-1, 3) * sc
        lo, hi = v.min(0), v.max(0)
        return (lo + hi) / 2, (hi - lo) / 2
    return None


def _stamp_setup(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any, m: Mechanism, exclude: set) -> None:
    """A stamp latch (``rss.latch(stamp=...)``): its face (the stamp part's colliding shapes' lowest face, in its
    body frame), probe points across it, and every other colliding shape a probe can hit, named by its entity."""
    face_body = resolve_part(builder, entities, spec.stamp, spec.name)
    if face_body < 0:
        raise ValueError(f"latch {spec.name!r}: stamp={spec.stamp!r} is static; the stamp face must be a moving part")
    collides = int(newton.ShapeFlags.COLLIDE_SHAPES)
    owner: dict[int, str] = {}
    for e in entities:
        try:
            for b in np.asarray(e.owned_bodies()).reshape(-1):
                owner[int(b)] = str(e.name)
        except Exception:  # noqa: BLE001 - an entity with no bodies
            pass
    lo_z, foot = None, None
    cand = []
    for s in range(builder.shape_count):
        if not int(builder.shape_flags[s]) & collides:
            continue
        box = _shape_box(builder, s)
        if box is None:
            continue
        b = int(builder.shape_body[s])
        xf = np.asarray(builder.shape_transform[s], dtype=np.float64)
        centre, half = box
        if b == face_body:
            corners = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * half + centre
            from robosimstudio.core.mechanisms import _xform_points
            c = _xform_points(xf, corners)
            z = float(c[:, 2].min())
            if lo_z is None or z < lo_z:
                lo_z, foot = z, (c[:, 0].min(), c[:, 0].max(), c[:, 1].min(), c[:, 1].max())
            continue
        if b in exclude:
            continue
        label = str(builder.shape_label[s]) if s < len(builder.shape_label) else ""
        name = owner.get(b) or (label.split("/")[0] if label else f"shape_{s}")
        cand.append((b, xf, centre, half, name))
    if foot is None:
        raise ValueError(f"latch {spec.name!r}: stamp part {spec.stamp!r} has no colliding shape to be its face")
    x0, x1, y0, y1 = foot
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    pts = [(cx, cy)] + [(cx + fx * 0.6 * hx, cy + fy * 0.6 * hy) for fx in (-1, 1) for fy in (-1, 1)]
    m.stamp_body = int(face_body)
    m.stamp_points = np.array([[x, y, lo_z] for x, y in pts], dtype=np.float64)
    m.stamp_shapes = cand


def _add_device(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any, made: dict | None) -> Mechanism:
    """A button or a switch: its part already on its joint (:func:`mounting`); the device checked static, and
    the part's contacts with it off."""
    kind = spec.type
    if made is None:
        part = _entity(entities, str(spec.b).partition("/")[0], spec.name)
        raise ValueError(
            f"{kind} {spec.name!r}: {part.name!r} was not built as a free body, so it has no joint to put on; "
            "make it a free rss.box, rss.cylinder or rss.body (not static, not an articulated asset)"
        )
    body = int(made["body"])
    if resolve_part(builder, entities, spec.b, spec.name) != body:
        raise ValueError(f"{kind} {spec.name!r}: name the part by its entity alone ({spec.b!r} names another body)")
    device = resolve_part(builder, entities, spec.a, spec.name) if spec.a else -1
    parent = int(made.get("parent", -1))
    if parent >= 0 and parent != device:
        raise ValueError(f"{kind} {spec.name!r}: its part was built on body {parent}, not its device {spec.a!r}")
    if parent < 0 and not _is_static(builder, device):
        raise ValueError(
            f"{kind} {spec.name!r}: its device {spec.a!r} moves but was not built before its part, so the part "
            "could not be put on it; build the device in the same scene (a free or articulated part)"
        )
    if spec.a:
        owner = _entity(entities, str(spec.a).partition("/")[0], spec.name)
        mine = np.flatnonzero(np.asarray(builder.shape_body) == body)
        theirs = np.asarray(owner.range.shape_indices, dtype=np.int64).reshape(-1)
        for x in mine:
            for y in theirs:
                builder.add_shape_collision_filter_pair(int(x), int(y))
    joint = int(made["joint"])
    return Mechanism(
        spec=spec,
        body_a=int(device),
        body_b=body,
        row=-1,
        rel_pose=relative_pose(_body_pose(builder, device), _body_pose(builder, body)),
        rows=dict.fromkeys(spec.states, ()),
        joint=joint,
        coord=int(builder.joint_q_start[joint]),
        dof=int(builder.joint_qd_start[joint]),
        articulation=int(made["articulation"]),
    )


def _add_seal(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any, add_row) -> Mechanism:
    """A seal: no row; its points, the pairs of lip nodes the host engine ties once the scene is ready."""
    del builder, add_row
    bag = _entity(entities, spec.a, spec.name)
    if not hasattr(getattr(bag, "spec", None), "seal_rows"):
        raise TypeError(f"seal {spec.name!r}: {spec.a!r} is not a bag (rss.bag)")
    points = seal_ties(bag, spec, int(_particles(bag, spec.name)[0]))
    return Mechanism(
        spec=spec,
        body_a=-1,
        body_b=-1,
        row=-1,
        rel_pose=np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0]),
        rows=dict.fromkeys(spec.states, ()),
        points=points,
        deformable=bag.name,
    )


def _add_stick(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any) -> Mechanism:
    """A stick: no row; the layout of its bonds, made once the sheet has settled."""
    sheet = _entity(entities, spec.a, spec.name)
    _particles(sheet, spec.name)
    body = resolve_part(builder, entities, spec.b, spec.name)
    if body < 0:
        raise ValueError(
            f"stick {spec.name!r}: {spec.b!r} owns no body (a slab's shapes are the world's); stick to a body, "
            "a static rss.box or rss.body is one"
        )
    m = Mechanism(
        spec=spec,
        body_a=-1,
        body_b=int(body),
        row=-1,
        rel_pose=np.array([0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0]),
        rows=dict.fromkeys(spec.states, ()),
        deformable=sheet.name,
    )
    m.make_pins = stick_pins(sheet, spec, int(body))
    m.radius = particle_radius(sheet)
    return m


def _is_soft(entity: Any) -> bool:
    """A deformable with no rigid body of its own: it owns particles and no body."""
    owned = getattr(entity, "owned_particles", None)
    bodies = getattr(entity, "owned_bodies", None)
    if not callable(owned):
        return False
    n_particles = len(np.asarray(owned()).reshape(-1))
    n_bodies = len(np.asarray(bodies()).reshape(-1)) if callable(bodies) else 0
    return n_particles > 0 and n_bodies == 0


def _soft_side(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any) -> str:
    """Which part of a join, snap or plug is a soft part (``"a"`` or ``"b"``), or ``""`` for two rigid parts.

    Raises:
        KeyError: A part names nothing in the scene.
        ValueError: Both parts are soft (soft-to-soft is not modelled).
    """
    del builder
    sides = []
    for side, part in (("a", spec.a), ("b", spec.b)):
        name = str(part).partition("/")[0]
        entity = _entity(entities, name, spec.name)
        if _is_soft(entity):
            if "/" in str(part):
                raise ValueError(f"{spec.type} {spec.name!r}: {name!r} is a soft part, which has no bodies to name")
            sides.append(side)
    if len(sides) == 2:
        raise ValueError(
            f"{spec.type} {spec.name!r}: {spec.a!r} and {spec.b!r} are both soft parts; a join between two "
            "deformables is not modelled (one side must be a rigid body)"
        )
    return sides[0] if sides else ""


def _add_soft(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any, side: str) -> Mechanism:
    """A join, snap or plug with a soft part on ``side``: no row; its patch of nodes, held on the rigid part's
    body by host-engine pins made once the scene is ready (:func:`soft_patch`)."""
    soft = _entity(entities, str(spec.a if side == "a" else spec.b), spec.name)
    _particles(soft, spec.name)
    rigid = spec.b if side == "a" else spec.a
    body = resolve_part(builder, entities, rigid, spec.name)
    if body < 0:
        raise ValueError(
            f"{spec.type} {spec.name!r}: {rigid!r} owns no body (a slab's shapes are the world's); hold the soft part "
            "on a body -- a static rss.box or rss.body is one"
        )
    if spec.type == "plug" and side == "a":
        raise ValueError(f"plug {spec.name!r}: the socket {spec.a!r} is soft; a soft plug goes in a rigid socket")
    mated = getattr(spec, "mated", None)
    m = Mechanism(
        spec=spec,
        body_a=int(body) if side == "b" else -1,
        body_b=int(body) if side == "a" else -1,
        row=-1,
        rel_pose=np.asarray(mated, dtype=np.float64) if mated is not None else np.array([0.0, 0, 0, 0, 0, 0, 1]),
        rows=dict.fromkeys(spec.states, ()),
        deformable=soft.name,
        soft_side=side,
    )
    m.radius = contact_radius(soft)
    m.make_pins = soft_patch(soft, spec, int(body), side, m)
    return m


def _patch_indices(spec: Any, count: int) -> np.ndarray:
    """``spec.nodes`` as indices into the soft part's own nodes (negative ones counted from its last)."""
    out = []
    for n in spec.nodes:
        k = int(n) + count if int(n) < 0 else int(n)
        if not 0 <= k < count:
            raise ValueError(f"{spec.type} {spec.name!r}: node {n} is not one of its soft part's {count} nodes")
        out.append(k)
    if len(set(out)) != len(out):
        raise ValueError(f"{spec.type} {spec.name!r}: nodes names one node twice (counting from both ends)")
    return np.asarray(out, dtype=np.int64)


def soft_patch(entity: Any, spec: Any, body: int, side: str, m: Mechanism):
    """A soft join's patch: a callable ``(model, state) -> [Pin]`` the stepper calls once the scene is ready.

    Without ``mated``, the patch is held where it rests: each held node at its place in the body's frame now
    (``nodes``, or every node within ``reach`` of the body's surface). With ``mated``, the soft part as built is
    moved rigidly to its mated pose in the body's frame (its pose being the centroid of the held nodes, or of
    all its nodes, as built, with the world's axes); the held nodes are where it then puts them (``nodes``, or
    those within ``reach`` of the surface), any inside the body or nearer than a contact radius put a contact
    radius off its surface. One pin holds the whole patch, fed back to the body; ``m.bond_normal`` gets each
    held node's outward surface normal (zero off the surface), so a push into the surface is not read as a pull.
    """
    particles = _particles(entity, spec.name)
    radius = contact_radius(entity)
    reach = float(spec.reach) if spec.reach is not None else SOFT_REACH

    def make(model: Any, state: Any) -> list[Pin]:
        pose = state.body_q.numpy().astype(np.float64)[body]
        rot = quat_to_mat(pose[3:7])
        chosen = _patch_indices(spec, len(particles)) if spec.nodes is not None else None
        if spec.mated is not None:
            built = model.particle_q.numpy().astype(np.float64)[particles]
            # the centroid of its nodes, each once (a closed rod's seam particle is its node 0 drawn again)
            centre = np.unique(np.round(built[chosen] if chosen is not None else built, 9), axis=0).mean(axis=0)
            mated = np.asarray(spec.mated, dtype=np.float64)
            # the soft part's pose in the body's frame: mated is b in a's frame
            soft_in_body = mated if side == "b" else relative_pose(mated, None)
            local = soft_in_body[:3] + (built - centre) @ quat_to_mat(soft_in_body[3:7]).T
        else:
            q = state.particle_q.numpy().astype(np.float64)[particles]
            local = (q - pose[:3]) @ rot
        nearest, normal, distance = nearest_on_body(model, body, local)
        near = distance <= reach + radius
        held = chosen if chosen is not None else np.flatnonzero(near)
        # a closed rod's seam particle is its node 0 drawn again: hold that node once
        built_all = model.particle_q.numpy().astype(np.float64)[particles]
        _, first = np.unique(np.round(built_all[held], 9), axis=0, return_index=True)
        held = held[np.sort(first)]
        if not len(held):
            where = "at its mated pose" if spec.mated is not None else "where it rests"
            raise ValueError(
                f"{spec.type} {spec.name!r}: no node of the soft part lies within {reach} m of the rigid part's "
                f"surface {where} (nearest {float(distance.min()):.4f} m); lay it on the part, give mated, or "
                "name the held nodes (nodes=...)"
            )
        anchors = local[held].copy()
        on_surface = near[held]
        if spec.mated is not None:
            # Moved there rigidly, nodes may land inside the body (a gasket smaller than the boss it is stretched
            # over): each goes a contact radius off the surface, and every held node within reach of one takes
            # its nearest such node's push, so the patch moves out whole. Pushed alone, the inner layer of a
            # pad was squashed into the next and its spring pulled the patch off its body (26 N on a 1 N snap).
            push = np.maximum(radius - distance[held], 0.0)[:, None] * normal[held]
            pushed = np.flatnonzero(push.any(axis=1))
            if len(pushed):
                from scipy.spatial import cKDTree

                gap, k = cKDTree(anchors[pushed]).query(anchors)
                follows = gap <= reach + radius
                anchors[follows] += push[pushed[k[follows]]]
            # the surface's normal where each held node is held: at a corner, from the corner out to it, not a
            # side face's (an O-ring's squeeze on an octagonal spigot leaked 2 N of "pull" through side normals)
            _, normal_at, distance_at = nearest_on_body(model, body, anchors)
            m.bond_normal = np.where((distance_at <= reach + radius)[:, None], normal_at, 0.0)
        else:
            m.bond_normal = np.where(on_surface[:, None], normal[held], 0.0)
        # The patch's stiffness is the join's, spread over its nodes: given (hold), else so that it gives
        # SOFT_TRAVEL before it pops. At 2000 N/m a node, a 16-node O-ring stretched over a spigot was 32 kN/m
        # stiff, and its 0.1 mm of settling read past its 2 N break force.
        if spec.hold is not None:
            total = float(spec.hold)
        elif spec.break_force is not None:
            total = float(spec.break_force) / SOFT_TRAVEL
        else:
            total = SOFT_HOLD * len(held)
        m.patch_hold = total
        return [
            Pin(
                entity=entity.name,
                nodes=particles[held],
                body=int(body),
                local=anchors,
                stiffness=total / len(held),
                feedback=True,
                each=False,
                cap=None if spec.break_force is None else float(spec.break_force),
            )
        ]

    return make


def _rides(entities: Sequence[Any], spec: Any, a: int) -> np.ndarray | None:
    """A screw part cut loose from a link, on that link: its pose in the host's frame as the asset drew it (the
    entity places it there, :meth:`EntityArticulated._place_on_hosts`); ``None`` for any other screw."""
    name = str(spec.b).partition("/")[0]
    entity = next((e for e in entities if getattr(e, "name", None) == name), None)
    for part in getattr(entity, "_loose", None) or ():
        if part.get("host") == int(a) and part.get("screw") == str(spec.b).partition("/")[2]:
            return np.asarray(part["rel"], dtype=np.float64)
    return None


def _filter_screw_host(builder: newton.ModelBuilder, entities: Sequence[Any], spec: Any, a: int, b: int) -> None:
    """No contacts between a screw and its host (2026-11-06): seated or threaded, the screw's shank lies inside the
    host's bore, and a host collider without a bore (a box shell, a convex hull) would push it out, so it could
    never seat. A static host is the world (-1): its own entity's shapes are filtered, not the whole world's."""
    shape_body = np.asarray(builder.shape_body)
    mine = np.flatnonzero(shape_body == b)
    if a >= 0:
        theirs = np.flatnonzero(shape_body == a)
    else:
        owner = _entity(entities, str(spec.a).partition("/")[0], spec.name)
        theirs = np.asarray(owner.range.shape_indices, dtype=np.int64).reshape(-1)
    for x in mine:
        for y in theirs:
            builder.add_shape_collision_filter_pair(int(x), int(y))


def _add_screw(builder: newton.ModelBuilder, spec: Any, a: int, b: int, rel: np.ndarray, add_row) -> Mechanism:
    """A screw's three rows (seated, threaded x2) and its thread-friction dofs."""
    if _is_static(builder, b):
        raise ValueError(
            f"screw {spec.name!r}: the screw {spec.b!r} is static; it must be a free part (the hole may be static)"
        )
    r_rel = quat_to_mat(rel[3:7])
    axis = np.asarray(spec.axis if spec.axis is not None else r_rel @ np.array([0.0, 0.0, 1.0]), dtype=np.float64)
    axis = axis / np.linalg.norm(axis)
    seat = rel.copy()
    seat[:3] = rel[:3] - float(spec.travel) * axis
    axis_b = r_rel.T @ axis
    anchor_len = max(float(spec.thread_len), 0.02)
    initial = spec.initial_state
    seated = add_row(spec, a, b, seat, enabled=initial == "seated", label="/seated", stiff=True)
    threaded = tuple(
        add_row(
            spec,
            a,
            b,
            np.concatenate([seat[:3] + (float(spec.travel) + k * anchor_len) * axis, seat[3:7]]),
            enabled=initial == "threaded",
            anchor=k * anchor_len * axis_b,
            torquescale=0.0,
            label=f"/threaded_{k}",
            stiff=True,
        )
        for k in (0, 1)
    )
    dofs, weights = _rotation_dofs(builder, b, axis_b)
    mu = float(spec.thread_friction or 0.0) if initial == "threaded" else 0.0
    for dof, w in zip(dofs, weights, strict=True):
        builder.joint_friction[dof] = mu * w
    return Mechanism(
        spec=spec,
        body_a=int(a),
        body_b=int(b),
        row=seated,
        rel_pose=seat,
        rows={"seated": (seated,), "threaded": threaded, "loose": ()},
        axis=axis,
        axis_b=axis_b,
        anchor_len=anchor_len,
        friction_dofs=dofs,
        friction_weights=weights,
    )


def _rotation_dofs(
    builder: newton.ModelBuilder, body: int, axis_b: np.ndarray
) -> tuple[tuple[int, ...], tuple[float, ...]]:
    """The rotational dofs of ``body``'s free joint, and how the thread friction splits over them.

    MuJoCo's free joint turns about the body's own axes, one ``frictionloss``
    each: a screw whose axis is one of them takes all of it there; otherwise
    each takes ``1 / sum |axis_i|``, so a turn about the axis meets the whole
    friction. A screw that is not a free body (a link) gets none.
    """
    free = int(newton.JointType.FREE)
    joint = next(
        (
            j
            for j, (c, t) in enumerate(zip(builder.joint_child, builder.joint_type, strict=True))
            if int(c) == body and int(t) == free
        ),
        None,
    )
    if joint is None:
        return (), ()
    start = int(builder.joint_qd_start[joint]) + 3
    u = np.abs(np.asarray(axis_b, dtype=np.float64))
    k = int(np.argmax(u))
    if u[k] > 0.999:
        weights = tuple(1.0 if i == k else 0.0 for i in range(3))
    else:
        weights = tuple(float(1.0 / u.sum()) for _ in range(3))
    return tuple(range(start, start + 3)), weights
