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

A screw gets three rows: the seated weld (at its seated pose: the as-built pose,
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
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import newton
import numpy as np

from robosimstudio.core.math import quat_to_mat
from robosimstudio.core.mechanisms import Mechanism, Pin, SealPoint, relative_pose

__all__ = ["SCREW_ROW", "add_mechanism_rows", "nearest_on_body", "resolve_part", "seal_ties", "stick_pins"]

SCREW_ROW = {"mujoco:eq_solref": (0.004, 1.0), "mujoco:eq_solimp": (0.9999, 0.9999, 0.001, 0.5, 2.0)}
"""A screw's rows: as stiff as MuJoCo goes, and a linear spring. A weld's stiffness is an acceleration, so
what it holds scales with the body's inertia, and a screw is light: on a 20 g bolt (2.5e-7 kg m^2 about its
axis) the default row (0.02 s, impedance 0.9 -> 0.95 over 1 mm) gives way 3 rad under 0.01 N m. At two
steps' time constant (MuJoCo's floor at 500 Hz) and a flat impedance of 0.9999 (MuJoCo's ceiling) it holds
0.025 N m within 0.4 mrad and a 1 N side push within 1 um, and the load reads straight off the stretch (a
steep impedance curve makes that inversion ill-conditioned). What it holds per radian of twist is about
``1.6e8 * I_axis`` N m, so a crack torque far above that (N m on a gram-scale screw) shows as a visible twist
before it cracks."""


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
    radius = float(getattr(getattr(getattr(entity, "spec", None), "material", None), "particle_radius", 0.0) or 0.0)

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


def add_mechanism_rows(builder: newton.ModelBuilder, entities: Sequence[Any], specs: Sequence[Any]) -> list[Mechanism]:
    """Add one weld row per mechanism and return what was built.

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
    welds = [s.name for s in specs if getattr(s, "type", "") not in ("seal", "stick")]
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
        if getattr(spec, "type", "") == "seal":
            built.append(_add_seal(builder, entities, spec, add_row))
            continue
        if getattr(spec, "type", "") == "stick":
            built.append(_add_stick(builder, entities, spec))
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
        rel = relative_pose(_body_pose(builder, a), _body_pose(builder, b))
        if getattr(spec, "mated", None) is not None:  # parts built apart: the pose they join at, b in a's frame
            rel = np.asarray(spec.mated, dtype=np.float64)
        if getattr(spec, "type", "") == "screw":
            built.append(_add_screw(builder, spec, a, b, rel, add_row))
            continue
        row = add_row(spec, a, b, rel, enabled=spec.initial_state == spec.joined_state)
        built.append(Mechanism(spec=spec, body_a=int(a), body_b=int(b), row=row, rel_pose=rel))
    return built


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
    return m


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
