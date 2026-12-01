# SPDX-License-Identifier: Apache-2.0
"""Mechanisms: two separate parts joined, and the states the join can be in.

A twin's parts are separate bodies, and some of them are held together in the
real thing: a lid snapped onto a case, two blocks glued, a part screwed down.
Without a way to say so a twin fakes it -- the lid welded to the world, or left
loose -- and neither is what a robot meets. A :class:`MechanismSpec` names the
two parts and the states the join can be in; the compiler builds one MuJoCo
weld equality row between their bodies (the mated pose is their relative pose
as built), enables it in the joined states, and
:class:`~robosimstudio.core.mechanisms.Mechanisms` switches it while the scene
steps: a join or snap that is pulled harder than it holds breaks, and a snap
pushed back into place re-forms.

Stage 1 of the ``rss-mechanism/1`` descriptor, which RoboSimStudio, the Isaac
exporter and the runtime controller share (:meth:`MechanismSpec.descriptor`):

* :func:`join` -- glue or a weld. ``joined`` -> ``broken`` when the pull passes
  ``break_force`` or the twist ``break_torque``; never re-forms.
* :func:`snap` -- a snap-fit. ``snapped`` -> ``separate`` past ``break_force``,
  and ``separate`` -> ``snapped`` again when the parts are brought back within
  ``pos_tol`` and ``rot_tol`` of the mated pose (after having first come apart
  by ``release_pos_tol``, so a snap that just broke does not re-form on the
  spot).

Screws and seals come later on the same descriptor (``type`` and ``params``).

Usage::

    scene.add(rss.box(name="case", half=(0.05, 0.04, 0.03), at=(0, 0, 0.03)))
    scene.add(rss.box(name="lid", half=(0.05, 0.04, 0.004), at=(0, 0, 0.064), mass=0.03))
    scene.add(rss.snap("lid_snap", "lid", "case", break_force=2.0))
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

__all__ = ["MECHANISM_SCHEMA", "MECHANISM_STATES", "MechanismSpec", "join", "snap"]

MECHANISM_SCHEMA = "rss-mechanism/1"
"""The descriptor's schema tag."""

MECHANISM_STATES: dict[str, tuple[str, str]] = {
    "join": ("joined", "broken"),
    "snap": ("snapped", "separate"),
}
"""Type -> ``(joined state, free state)``. The weld is enabled in the first and off in the second."""


@dataclass(frozen=True, kw_only=True)
class MechanismSpec:
    """A join between two parts of a scene, and its states.

    Attributes:
        name: The mechanism's name; also its name in the scene, so it cannot
            share one with a part.
        type: ``"join"`` or ``"snap"``.
        a: The first part: an entity's name, or ``"entity/body"`` for one body
            of a multi-body entity (an articulated thing's link). Body ``a`` of
            the descriptor: the mated pose is ``b`` in ``a``'s frame.
        b: The second part, the same way.
        initial_state: The state at build and after a reset.
        break_force: The pull [N] the join lets go at, or ``None`` for one that
            does not break on force.
        break_torque: The twist [N m] it lets go at, or ``None``.
        pos_tol: A snap: how close [m] to the mated pose the parts must come
            back for it to re-form.
        rot_tol: A snap: how close [rad] in rotation.
        release_pos_tol: A snap: how far [m] the parts must first come apart
            after a break before it can re-form. ``None`` is twice ``pos_tol``.
    """

    name: str
    type: str
    a: str
    b: str
    initial_state: str
    break_force: float | None = None
    break_torque: float | None = None
    pos_tol: float | None = None
    rot_tol: float | None = None
    release_pos_tol: float | None = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("a mechanism needs a name")
        if self.type not in MECHANISM_STATES:
            raise ValueError(
                f"mechanism {self.name!r}: type must be one of {sorted(MECHANISM_STATES)}, not {self.type!r}"
            )
        if not self.a or not self.b:
            raise ValueError(f"mechanism {self.name!r}: name both parts (a={self.a!r}, b={self.b!r})")
        if self.a == self.b:
            raise ValueError(f"mechanism {self.name!r}: joins {self.a!r} to itself; name two different parts")
        if self.initial_state not in self.states:
            raise ValueError(
                f"mechanism {self.name!r}: a {self.type} is {' or '.join(self.states)}, not {self.initial_state!r}"
            )
        for field_name in ("break_force", "break_torque", "pos_tol", "rot_tol", "release_pos_tol"):
            value = getattr(self, field_name)
            if value is not None and not (math.isfinite(float(value)) and float(value) > 0.0):
                raise ValueError(
                    f"mechanism {self.name!r}: {field_name} must be a positive number or None, not {value!r}"
                )
        if self.type == "snap" and (self.pos_tol is None or self.rot_tol is None):
            raise ValueError(f"snap {self.name!r} needs pos_tol and rot_tol: how close re-forms it")
        if self.release_pos_tol is not None and self.pos_tol is not None and self.release_pos_tol <= self.pos_tol:
            raise ValueError(
                f"snap {self.name!r}: release_pos_tol ({self.release_pos_tol}) must be wider than pos_tol "
                f"({self.pos_tol}), or a snap that just broke re-forms on the spot"
            )

    # ------------------------------------------------------------------ states
    @property
    def states(self) -> tuple[str, str]:
        """``(joined state, free state)``: the weld is on in the first, off in the second."""
        return MECHANISM_STATES[self.type]

    @property
    def joined_state(self) -> str:
        return self.states[0]

    @property
    def free_state(self) -> str:
        return self.states[1]

    @property
    def release_tol(self) -> float | None:
        """How far apart [m] a broken snap must come before it can re-form: :attr:`release_pos_tol`, else 2x ``pos_tol``."""
        if self.pos_tol is None:
            return None
        return float(self.release_pos_tol) if self.release_pos_tol is not None else 2.0 * float(self.pos_tol)

    @property
    def parts(self) -> tuple[tuple[str, str], tuple[str, str]]:
        """``((entity, body), (entity, body))``; ``body`` is ``""`` where the part names a whole entity."""
        return _split(self.a), _split(self.b)

    def descriptor(
        self,
        *,
        bodies: tuple[str, str] | None = None,
        joints: dict[str, list[str]] | None = None,
        rel_pose: Any = None,
    ) -> dict[str, Any]:
        """The ``rss-mechanism/1`` descriptor as a JSON-ready dict.

        Args:
            bodies: The two bodies as the reader names them (USD prim paths in
                an export); the part names when not given.
            joints: State -> the joints enabled in it (an export's
                ``FixedJoint`` prims); none when not given.
            rel_pose: The mated pose, ``b`` in ``a``'s frame,
                ``(x, y, z, qx, qy, qz, qw)``, written as ``params.rel_pose``.
        """
        joined, free = self.states
        joints = joints or {}
        params: dict[str, Any] = {}
        if rel_pose is not None:
            pose = [float(v) for v in rel_pose]
            params["rel_pose"] = {"p": pose[:3], "q": pose[3:7]}
        triggers: dict[str, Any] = {}
        if self.type == "snap":
            triggers["snap"] = {
                "from_state": free,
                "to_state": joined,
                "pos_tol_m": float(self.pos_tol),
                "rot_tol_rad": float(self.rot_tol),
                "release_pos_tol_m": float(self.release_tol),
            }
        return {
            "schema": MECHANISM_SCHEMA,
            "name": self.name,
            "type": self.type,
            "bodies": list(bodies) if bodies is not None else [self.a, self.b],
            "initial_state": self.initial_state,
            "states": {state: {"joints": list(joints.get(state, []))} for state in self.states},
            "break": {
                "force": None if self.break_force is None else float(self.break_force),
                "torque": None if self.break_torque is None else float(self.break_torque),
                "from_state": joined,
                "to_state": free,
            },
            "triggers": triggers,
            "params": params,
        }


def _split(part: str) -> tuple[str, str]:
    entity, _, body = str(part).partition("/")
    return entity, body


def join(
    name: str,
    a: str,
    b: str,
    *,
    break_force: float | None = None,
    break_torque: float | None = None,
    state: str = "joined",
) -> MechanismSpec:
    """Glue or weld part ``b`` to part ``a`` where they stand as built.

    Args:
        name: The join's name in the scene.
        a: A part: an entity's name, or ``"entity/body"`` for one body of a
            multi-body entity.
        b: The other part.
        break_force: The pull [N] it lets go at; ``None`` never breaks on force.
            Give it a margin over what rests on it: the lighter side's weight
            alone loads it at rest.
        break_torque: The twist [N m] it lets go at; ``None`` never breaks on torque.
        state: ``"joined"`` (the default) or ``"broken"``.
    """
    return MechanismSpec(
        name=name, type="join", a=a, b=b, initial_state=state, break_force=break_force, break_torque=break_torque
    )


def snap(
    name: str,
    a: str,
    b: str,
    *,
    break_force: float | None,
    break_torque: float | None = None,
    state: str = "snapped",
    pos_tol: float = 0.002,
    rot_tol: float = 0.05,
    release_pos_tol: float | None = None,
) -> MechanismSpec:
    """A snap-fit: ``b`` held on ``a`` where it stands as built, pulled off past ``break_force``, re-formed when pushed back.

    Args:
        name: The snap's name in the scene.
        a: A part: an entity's name, or ``"entity/body"``.
        b: The other part.
        break_force: The pull [N] that pops it, required: a snap that cannot
            come apart is a :func:`join`. ``None`` says so explicitly.
        break_torque: The twist [N m] that pops it, or ``None``.
        state: ``"snapped"`` (the default) or ``"separate"``. Either way the
            mated pose is the two parts' relative pose as built, so build a
            separate snap with the parts mated and move one away, or accept
            that it re-forms where they stand.
        pos_tol: How close [m] to the mated pose re-forms it.
        rot_tol: How close [rad] in rotation re-forms it.
        release_pos_tol: How far [m] apart the parts must come after a break
            before it can re-form; ``None`` is twice ``pos_tol``.
    """
    return MechanismSpec(
        name=name,
        type="snap",
        a=a,
        b=b,
        initial_state=state,
        break_force=break_force,
        break_torque=break_torque,
        pos_tol=pos_tol,
        rot_tol=rot_tol,
        release_pos_tol=release_pos_tol,
    )
