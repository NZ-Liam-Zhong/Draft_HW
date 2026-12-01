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
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import newton
import numpy as np

from robosimstudio.core.mechanisms import Mechanism, relative_pose

__all__ = ["add_mechanism_rows", "resolve_part"]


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
    if "mujoco:equality_constraint_type" not in builder.custom_attributes:
        raise ValueError(
            f"mechanisms {names} need MuJoCo weld rows, and this arrangement registers no MuJoCo backend; "
            "build the scene with physics=rss.MUJOCO_500HZ"
        )
    from newton.solvers import SolverMuJoCo

    defaults = {
        key: attr.default
        for key, attr in builder.custom_attributes.items()
        if getattr(attr, "frequency", None) == "mujoco:equality_constraint"
    }
    built: list[Mechanism] = []
    for spec in specs:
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
        values = {
            **defaults,
            "mujoco:equality_constraint_type": int(SolverMuJoCo.EqType.WELD),
            "mujoco:equality_constraint_objtype": 1,  # mjOBJ_BODY
            "mujoco:equality_constraint_body1": int(a),
            "mujoco:equality_constraint_body2": int(b),
            "mujoco:equality_constraint_anchor": (0.0, 0.0, 0.0),
            "mujoco:equality_constraint_relpose": tuple(float(v) for v in rel),
            "mujoco:equality_constraint_torquescale": 1.0,
            "mujoco:equality_constraint_label": f"rss:mechanism/{spec.name}",
            "mujoco:equality_constraint_enabled": spec.initial_state == spec.joined_state,
            "mujoco:equality_constraint_world": builder.current_world,
        }
        values = {k: v for k, v in values.items() if k in builder.custom_attributes}
        indices = builder.add_custom_values(**values)
        row = int(indices["mujoco:equality_constraint_type"])
        built.append(Mechanism(spec=spec, body_a=int(a), body_b=int(b), row=row, rel_pose=rel))
    return built
