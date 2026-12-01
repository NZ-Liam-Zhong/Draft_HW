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

Stage 3 adds :func:`screw` -- a screw, bolt or cap in a threaded hole:
``seated`` (welded; cracked loose by a torque about its axis), ``threaded`` (on
a helix: turning it moves it along the axis by ``pitch`` a turn), ``loose`` (a
free body), and back: turned out past ``thread_len`` it comes free, brought
back onto the hole's axis at the thread entry it engages, and turned in to the
seated depth it seats. Seals come later on the same descriptor (``type`` and
``params``).

Usage::

    scene.add(rss.box(name="case", half=(0.05, 0.04, 0.03), at=(0, 0, 0.03)))
    scene.add(rss.box(name="lid", half=(0.05, 0.04, 0.004), at=(0, 0, 0.064), mass=0.03))
    scene.add(rss.snap("lid_snap", "lid", "case", break_force=2.0))
    # a bolt standing in its hole, head up (its +z is the axis, pointing out)
    scene.add(rss.screw("bolt_m6", "bolt", "block", pitch=0.001, thread_len=0.012, crack_torque=0.05))
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

__all__ = ["MECHANISM_SCHEMA", "MECHANISM_STATES", "MechanismSpec", "join", "screw", "snap"]

MECHANISM_SCHEMA = "rss-mechanism/1"
"""The descriptor's schema tag."""

MECHANISM_STATES: dict[str, tuple[str, ...]] = {
    "join": ("joined", "broken"),
    "snap": ("snapped", "separate"),
    "screw": ("seated", "threaded", "loose"),
}
"""Type -> its states, ``(joined state, ..., free state)``: the weld is enabled in the first and every
row is off in the last. A screw's middle state, ``threaded``, holds it on its helix."""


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
            A screw: how far off the thread entry (or the axis) a screw that
            came free must first get before it can engage again.
        axis: A screw: its axis in ``a``'s (the hole's) frame, pointing out of
            the hole -- the way it travels when it is unscrewed. ``None`` is the
            screw's own +z as built. The axis passes through the screw's
            origin in its seated pose.
        pitch: A screw: how far [m] it travels per turn (right-handed: turning
            it anticlockwise seen from the head unscrews it).
        thread_len: A screw: how far [m] it travels from seated until it comes free.
        crack_torque: A screw: the loosening torque [N m] about its axis that
            breaks it loose from seated; ``None`` never cracks.
        seat_pos_tol: A screw: how close [m] to the seated depth a threaded
            screw turned in must come to seat.
        thread_friction: A screw: the friction torque [N m] the thread opposes
            turning with while threaded (Coulomb, about the axis).
        travel: A screw: how far [m] out of its seat it stands as built
            (non-zero only for one built ``threaded``): the seated pose is the
            as-built pose moved ``travel`` back in along the axis.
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
    axis: tuple[float, float, float] | None = None
    pitch: float | None = None
    thread_len: float | None = None
    crack_torque: float | None = None
    seat_pos_tol: float | None = None
    thread_friction: float | None = None
    travel: float = 0.0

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
        for field_name in (
            "break_force",
            "break_torque",
            "pos_tol",
            "rot_tol",
            "release_pos_tol",
            "pitch",
            "thread_len",
            "crack_torque",
            "seat_pos_tol",
        ):
            value = getattr(self, field_name)
            if value is not None and not (math.isfinite(float(value)) and float(value) > 0.0):
                raise ValueError(
                    f"mechanism {self.name!r}: {field_name} must be a positive number or None, not {value!r}"
                )
        if self.type == "snap" and (self.pos_tol is None or self.rot_tol is None):
            raise ValueError(f"snap {self.name!r} needs pos_tol and rot_tol: how close re-forms it")
        if self.type == "screw":
            if self.break_torque is not None:
                raise ValueError(
                    f"screw {self.name!r}: a screw cracks on crack_torque about its axis, not break_torque"
                )
            self._check_screw()
        elif any(getattr(self, f) is not None for f in _SCREW_FIELDS) or self.travel:
            raise ValueError(f"mechanism {self.name!r}: a {self.type} takes no screw parameters ({_SCREW_FIELDS})")
        if self.release_pos_tol is not None and self.pos_tol is not None and self.release_pos_tol <= self.pos_tol:
            raise ValueError(
                f"snap {self.name!r}: release_pos_tol ({self.release_pos_tol}) must be wider than pos_tol "
                f"({self.pos_tol}), or a snap that just broke re-forms on the spot"
            )

    def _check_screw(self) -> None:
        name = self.name
        for field_name in ("pitch", "thread_len", "pos_tol", "rot_tol", "seat_pos_tol"):
            if getattr(self, field_name) is None:
                raise ValueError(f"screw {name!r} needs {field_name}")
        for field_name in ("thread_friction",):
            value = getattr(self, field_name)
            if value is not None and not (math.isfinite(float(value)) and float(value) >= 0.0):
                raise ValueError(f"screw {name!r}: {field_name} must be >= 0, not {value!r}")
        if self.axis is not None:
            axis = tuple(float(v) for v in self.axis)
            if len(axis) != 3 or not all(math.isfinite(v) for v in axis) or math.hypot(*axis) < 1e-9:
                raise ValueError(f"screw {name!r}: axis must be a non-zero 3-vector, not {self.axis!r}")
        if self.seat_pos_tol >= 0.5 * self.thread_len:
            raise ValueError(
                f"screw {name!r}: seat_pos_tol ({self.seat_pos_tol}) must be well under thread_len ({self.thread_len})"
            )
        if not (math.isfinite(float(self.travel)) and 0.0 <= float(self.travel) <= float(self.thread_len)):
            raise ValueError(f"screw {name!r}: travel must be in [0, thread_len], not {self.travel!r}")
        if self.travel and self.initial_state != "threaded":
            raise ValueError(f"screw {name!r}: only a screw built threaded stands out of its seat (travel)")

    # ------------------------------------------------------------------ states
    @property
    def states(self) -> tuple[str, ...]:
        """Its states, ``(joined state, ..., free state)``: the weld is on in the first, every row off in the last."""
        return MECHANISM_STATES[self.type]

    @property
    def joined_state(self) -> str:
        return self.states[0]

    @property
    def free_state(self) -> str:
        return self.states[-1]

    @property
    def is_screw(self) -> bool:
        return self.type == "screw"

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
        axis: Any = None,
        extra_params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """The ``rss-mechanism/1`` descriptor as a JSON-ready dict.

        Args:
            bodies: The two bodies as the reader names them (USD prim paths in
                an export); the part names when not given.
            joints: State -> the joints enabled in it (an export's
                ``FixedJoint`` prims); none when not given.
            rel_pose: The mated pose, ``b`` in ``a``'s frame,
                ``(x, y, z, qx, qy, qz, qw)``, written as ``params.rel_pose``.
                A screw's is its seated pose.
            axis: A screw: its resolved axis in ``a``'s frame (the build's,
                when :attr:`axis` is ``None``); :attr:`axis` when not given.
            extra_params: Merged into ``params`` (an exporter's own keys).
        """
        joined, free = self.joined_state, self.free_state
        joints = joints or {}
        params: dict[str, Any] = {}
        if rel_pose is not None:
            pose = [float(v) for v in rel_pose]
            params["rel_pose"] = {"p": pose[:3], "q": pose[3:7]}
        if self.is_screw:
            return self._screw_descriptor(bodies, joints, params, axis, extra_params)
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
            "params": {**params, **(extra_params or {})},
        }

    def _screw_descriptor(self, bodies, joints, params, axis, extra_params) -> dict[str, Any]:
        """A screw's descriptor: three states, the crack as its break, the helix and its triggers in ``params``."""
        axis = self.axis if axis is None else axis
        if axis is not None:
            a = [float(v) for v in axis]
            n = math.sqrt(sum(v * v for v in a))
            params["axis"] = [v / n for v in a]
        params.update(
            pitch_m=float(self.pitch),
            thread_len_m=float(self.thread_len),
            seated_depth_m=float(self.thread_len),
            thread_friction_nm=float(self.thread_friction or 0.0),
        )
        triggers: dict[str, Any] = {
            "crack": {"from_state": "seated", "to_state": "threaded", "torque_nm": _f(self.crack_torque)},
            "unthread": {"from_state": "threaded", "to_state": "loose", "travel_m": float(self.thread_len)},
            "seat": {"from_state": "threaded", "to_state": "seated", "travel_m": float(self.seat_pos_tol)},
            "thread": {
                "from_state": "loose",
                "to_state": "threaded",
                "pos_tol_m": float(self.pos_tol),
                "rot_tol_rad": float(self.rot_tol),
                "entry_tol_m": float(self.pos_tol),
                "release_pos_tol_m": float(self.release_tol),
            },
        }
        if self.break_force is not None:
            triggers["strip"] = {"from_state": "threaded", "to_state": "loose", "force_n": float(self.break_force)}
        return {
            "schema": MECHANISM_SCHEMA,
            "name": self.name,
            "type": self.type,
            "bodies": list(bodies) if bodies is not None else [self.a, self.b],
            "initial_state": self.initial_state,
            "states": {state: {"joints": list(joints.get(state, []))} for state in self.states},
            "break": {
                "force": _f(self.break_force),
                "torque": _f(self.crack_torque),
                "from_state": "seated",
                "to_state": "threaded",
            },
            "triggers": triggers,
            "params": {**params, **(extra_params or {})},
        }


_SCREW_FIELDS = ("axis", "pitch", "thread_len", "crack_torque", "seat_pos_tol", "thread_friction")


def _f(value: float | None) -> float | None:
    return None if value is None else float(value)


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


def screw(
    name: str,
    part: str,
    into: str,
    *,
    pitch: float,
    thread_len: float,
    crack_torque: float | None,
    axis: tuple[float, float, float] | None = None,
    state: str = "seated",
    break_force: float | None = None,
    seat_pos_tol: float | None = None,
    pos_tol: float = 0.002,
    rot_tol: float = 0.08,
    release_pos_tol: float | None = None,
    thread_friction: float | None = None,
    travel: float = 0.0,
) -> MechanismSpec:
    """A screw, bolt or screw cap ``part`` in a threaded hole of ``into``: seated, threaded or loose.

    Build it where it stands seated (or, ``state="threaded"``, ``travel``
    out of its seat): that pose is the seated one.

    * ``seated``: welded to ``into``. A loosening torque about the axis past
      ``crack_torque`` cracks it: ``threaded`` at the seated depth. A pull past
      ``break_force`` (if given) does too.
    * ``threaded``: held on its helix -- turning it about the axis moves it
      along it by ``pitch`` a turn, every other motion locked, the thread
      opposing turning with ``thread_friction``. Turned out past
      ``thread_len`` it comes free (``loose``); turned back in to within
      ``seat_pos_tol`` of the seated depth it seats. A pull past ``break_force``
      strips it (``loose``).
    * ``loose``: a free body. Brought back onto the axis (within ``pos_tol``
      and ``rot_tol``) at the thread entry (no further out than ``pos_tol``
      past ``thread_len``) it engages (``threaded``) -- once it has first got
      ``release_pos_tol`` away from there since it came free.

    Args:
        name: The screw's name in the scene.
        part: The screw: an entity's name, or ``"entity/body"``.
        into: The part with the threaded hole (may be static: a slab, the world).
        pitch: Travel [m] per turn, > 0; right-handed.
        thread_len: Travel [m] from seated to free.
        crack_torque: The loosening torque [N m] that cracks it; ``None``
            never cracks (only :meth:`~robosimstudio.core.mechanisms.Mechanisms.set_state` frees it).
        axis: The axis in ``into``'s frame, pointing out of the hole; ``None``
            is the screw's own +z as built (a cylinder's axis). It passes
            through the screw's origin.
        state: ``"seated"`` (the default), ``"threaded"`` or ``"loose"``.
        break_force: The pull [N] that rips it out of its seat or strips its
            thread; ``None`` never.
        seat_pos_tol: How close [m] to the seated depth turning it in seats
            it; ``None`` is a quarter turn's travel, at most 0.5 mm.
        pos_tol: How close [m] to the axis a loose screw must come to engage.
        rot_tol: How close [rad] to aligned.
        release_pos_tol: How far [m] a screw that came free must first get
            from the thread entry or the axis before it can engage again;
            ``None`` is twice ``pos_tol``.
        thread_friction: The thread's friction torque [N m]; ``None`` is a
            tenth of ``crack_torque`` (0 when that is ``None``).
        travel: How far [m] out of its seat it is built (``state="threaded"`` only).
    """
    if seat_pos_tol is None and pitch is not None:
        seat_pos_tol = min(0.25 * float(pitch), 5e-4)
    if thread_friction is None:
        thread_friction = 0.1 * float(crack_torque) if crack_torque is not None else 0.0
    return MechanismSpec(
        name=name,
        type="screw",
        a=into,
        b=part,
        initial_state=state,
        break_force=break_force,
        pos_tol=pos_tol,
        rot_tol=rot_tol,
        release_pos_tol=release_pos_tol,
        axis=None if axis is None else tuple(float(v) for v in axis),
        pitch=pitch,
        thread_len=thread_len,
        crack_torque=crack_torque,
        seat_pos_tol=seat_pos_tol,
        thread_friction=thread_friction,
        travel=float(travel),
    )
