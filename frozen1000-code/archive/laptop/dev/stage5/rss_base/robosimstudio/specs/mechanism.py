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
seated depth it seats.

Stage 4 adds two that hold a deformable:

* :func:`seal` -- a bag's mouth closed by a zip-lock, an adhesive pouch flap or
  a mailer's seal: ``closed`` / ``open``. The two lips' mouth rows are held
  together at ``points`` places across the mouth, each a snap of its own: pulled
  apart past ``break_force`` it peels open, pressed back within ``pos_tol`` it
  closes. The seal is ``closed`` while every point is.
* :func:`stick` -- a label, sticker or piece of tape stuck on a body: every
  node of the sheet near any collider of the body (box, mesh, convex, capsule,
  ...) is held to the nearest point of its surface, and peels off when pulled
  past ``break_force``: ``stuck`` while any bond holds, ``peeled`` once none does.

Usage::

    scene.add(rss.box(name="case", half=(0.05, 0.04, 0.03), at=(0, 0, 0.03)))
    scene.add(rss.box(name="lid", half=(0.05, 0.04, 0.004), at=(0, 0, 0.064), mass=0.03))
    scene.add(rss.snap("lid_snap", "lid", "case", break_force=2.0))
    # a bolt standing in its hole, head up (its +z is the axis, pointing out)
    scene.add(rss.screw("bolt_m6", "bolt", "block", pitch=0.001, thread_len=0.012, crack_torque=0.05))
    # a zip-lock bag shut at its mouth (its bag on SuperDex), and a label on a phone case (physics=rss.SEAL_500HZ)
    scene.add(rss.seal("zip", "bag", points=3, break_force=1.5))
    scene.add(rss.stick("label_glue", "label", "case", break_force=0.05))
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

__all__ = ["MECHANISM_SCHEMA", "MECHANISM_STATES", "MechanismSpec", "join", "screw", "seal", "snap", "stick"]

MECHANISM_SCHEMA = "rss-mechanism/1"
"""The descriptor's schema tag."""

MECHANISM_STATES: dict[str, tuple[str, ...]] = {
    "join": ("joined", "broken"),
    "snap": ("snapped", "separate"),
    "screw": ("seated", "threaded", "loose"),
    "seal": ("closed", "open"),
    "stick": ("stuck", "peeled"),
}
"""Type -> its states, ``(joined state, ..., free state)``: the weld is enabled in the first and every
row is off in the last. A screw's middle state, ``threaded``, holds it on its helix. A seal is ``closed``
while every one of its points is welded; a stick ``stuck`` while any of its bonds holds."""

SEAL_FIELDS = ("points", "inset", "hold")
"""The fields only a seal takes."""

STICK_FIELDS = ("reach", "hold")
"""The fields only a stick takes (``hold`` is a seal's too)."""


@dataclass(frozen=True, kw_only=True)
class MechanismSpec:
    """A join between two parts of a scene, and its states.

    Attributes:
        name: The mechanism's name; also its name in the scene, so it cannot
            share one with a part.
        type: ``"join"``, ``"snap"``, ``"screw"``, ``"seal"`` or ``"stick"``.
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
        points: A seal: at how many places side by side across the mouth it
            holds, each closing and peeling on its own.
        inset: A seal: how many rows of nodes in from the mouth row it holds.
        hold: A seal or a stick: the stiffness [N/m] holding each node to its
            partner across the mouth, or to its body.
        reach: A stick: how far [m] off the body's surface a node may lie and
            still be stuck to it.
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
    points: int | None = None
    inset: int | None = None
    hold: float | None = None
    reach: float | None = None
    mated: tuple[float, ...] | None = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("a mechanism needs a name")
        if self.type not in MECHANISM_STATES:
            raise ValueError(
                f"mechanism {self.name!r}: type must be one of {sorted(MECHANISM_STATES)}, not {self.type!r}"
            )
        if self.type == "seal":
            if not self.a or self.b:
                raise ValueError(f"seal {self.name!r}: name the bag it closes (a={self.a!r}) and nothing else")
        elif not self.a or not self.b:
            raise ValueError(f"mechanism {self.name!r}: name both parts (a={self.a!r}, b={self.b!r})")
        if self.a == self.b:
            raise ValueError(f"mechanism {self.name!r}: joins {self.a!r} to itself; name two different parts")
        if self.mated is not None:
            if self.type not in ("join", "snap") or len(self.mated) != 7:
                raise ValueError(f"mechanism {self.name!r}: mated is (x, y, z, qx, qy, qz, qw), for a join or snap")
            object.__setattr__(self, "mated", tuple(float(v) for v in self.mated))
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
            "hold",
            "reach",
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
        own = {"seal": SEAL_FIELDS, "stick": STICK_FIELDS}.get(self.type, ())
        stray = [f for f in (*SEAL_FIELDS, *STICK_FIELDS) if f not in own and getattr(self, f) is not None]
        if stray:
            raise ValueError(f"mechanism {self.name!r}: a {self.type} takes no {stray}")
        if self.type == "seal":
            self._check_seal()
        if self.type in ("seal", "stick") and self.break_torque is not None:
            raise ValueError(f"{self.type} {self.name!r}: it lets go on break_force only, not break_torque")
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

    def _check_seal(self) -> None:
        name = self.name
        if self.points is None or int(self.points) != self.points or int(self.points) < 1:
            raise ValueError(f"seal {name!r}: points must be a whole number >= 1, not {self.points!r}")
        if self.inset is None or int(self.inset) != self.inset or int(self.inset) < 0:
            raise ValueError(f"seal {name!r}: inset must be a whole number >= 0, not {self.inset!r}")
        for field_name in ("pos_tol", "rot_tol", "hold"):
            if getattr(self, field_name) is None:
                raise ValueError(f"seal {name!r} needs {field_name}")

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
    def is_seal(self) -> bool:
        return self.type == "seal"

    @property
    def is_stick(self) -> bool:
        return self.type == "stick"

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
        if self.is_seal or self.is_stick:
            return self._held_descriptor(bodies, joints, params, extra_params)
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

    def _held_descriptor(self, bodies, joints, params, extra_params) -> dict[str, Any]:
        """A seal's or a stick's descriptor.

        A seal: ``bodies`` its first point's two strips (bottom, top) -- an exporter's: in RoboSimStudio a seal
        has no bodies --, ``closed`` every point's joint, ``break.force`` what one point peels at,
        ``triggers.close`` the re-close of one point (a snap's); ``params.points`` (from the exporter) each
        point's strips, joint and mated pose. A stick:
        ``bodies`` the sheet and the body, no joints (its bonds are attachments, in ``params``), ``break.force``
        what one bond lets go at.
        """
        free = self.free_state
        triggers: dict[str, Any] = {}
        if self.is_seal:
            params.update(points_count=int(self.points), hold_n_per_m=float(self.hold))
            triggers["close"] = {
                "from_state": free,
                "to_state": self.joined_state,
                "pos_tol_m": float(self.pos_tol),
                "rot_tol_rad": float(self.rot_tol),
                "release_pos_tol_m": float(self.release_tol),
            }
            default_bodies = [f"{self.a}:{self.name}/bottom_0", f"{self.a}:{self.name}/top_0"]
        else:
            params.update(hold_n_per_m=float(self.hold or 0.0), reach_m=float(self.reach or 0.0))
            default_bodies = [self.a, self.b]
        return {
            "schema": MECHANISM_SCHEMA,
            "name": self.name,
            "type": self.type,
            "bodies": list(bodies) if bodies is not None else default_bodies,
            "initial_state": self.initial_state,
            "states": {state: {"joints": list(joints.get(state, []))} for state in self.states},
            "break": {"force": _f(self.break_force), "torque": None, "from_state": self.joined_state, "to_state": free},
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
    mated: tuple[float, ...] | None = None,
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
        mated: Where ``b`` sits on ``a`` when joined: ``(x, y, z, qx, qy, qz, qw)``,
            ``b``'s pose in ``a``'s body frame. ``None`` (the default) is their
            relative pose as built.
    """
    return MechanismSpec(
        name=name,
        type="join",
        a=a,
        b=b,
        initial_state=state,
        break_force=break_force,
        break_torque=break_torque,
        mated=mated,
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
    mated: tuple[float, ...] | None = None,
) -> MechanismSpec:
    """A snap-fit: ``b`` held on ``a`` where it stands as built, pulled off past ``break_force``, re-formed when pushed back.

    Args:
        name: The snap's name in the scene.
        a: A part: an entity's name, or ``"entity/body"``.
        b: The other part.
        break_force: The pull [N] that pops it, required: a snap that cannot
            come apart is a :func:`join`. ``None`` says so explicitly.
        break_torque: The twist [N m] that pops it, or ``None``.
        state: ``"snapped"`` (the default) or ``"separate"``. A separate snap
            built with its parts apart needs ``mated``, or it re-forms where they
            stand.
        pos_tol: How close [m] to the mated pose re-forms it.
        rot_tol: How close [rad] in rotation re-forms it.
        release_pos_tol: How far [m] apart the parts must come after a break
            before it can re-form; ``None`` is twice ``pos_tol``.
        mated: Where ``b`` sits on ``a`` when snapped: ``(x, y, z, qx, qy, qz, qw)``,
            ``b``'s pose in ``a``'s body frame. ``None`` (the default) is their
            relative pose as built.
    """
    return MechanismSpec(
        mated=mated,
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


def seal(
    name: str,
    bag: str,
    *,
    break_force: float | None = 1.5,
    state: str = "closed",
    points: int = 3,
    pos_tol: float = 0.003,
    rot_tol: float = 0.35,
    release_pos_tol: float | None = None,
    inset: int = 0,
    hold: float = 500.0,
) -> MechanismSpec:
    """A bag's mouth closed by a seal: a zip-lock pressed shut, a pouch's adhesive flap, a mailer's strip.

    The two lips' nodes along the mouth (the ``inset``-th row in from the mouth and the one inside it) are
    held in pairs, each top node at its offset from the bottom one under it as built, in the host engine's
    own solve (``SuperdexBridge.tie``): the closed mouth moves and turns with the bag, and a pull on one
    lip reaches the other. The pairs are grouped into ``points`` places side by side across the mouth,
    each a snap of its own:

    * pulled apart harder than ``break_force`` (its pairs' pull summed) it lets go, so a pull on one end
      peels the mouth open point by point;
    * pressed back within ``pos_tol`` of closed, once it has first come ``release_pos_tol`` apart, it
      closes again, drawing the lips in from where they were pressed over 0.2 s.

    The seal is ``closed`` while every point is, else ``open``. A hand opens it by the lips (the bag's
    turned-up lip, a pinch on the fabric) and closes it by pressing them together. Needs the bag on
    SuperDex (``rss.BAG_60HZ``, ``rss.SEAL_500HZ``). An Isaac export holds it the PhysX way instead: thin
    rigid strips attached to the lips, a breakable fixed joint per point (``rss-mechanism/1`` ``seal``).

    Args:
        name: The seal's name in the scene.
        bag: The bag (``rss.bag``) it closes.
        break_force: The pull [N] one point peels open at; ``None`` never peels (only
            :meth:`~robosimstudio.core.mechanisms.Mechanisms.set_state` opens it).
        state: ``"closed"`` (the default) or ``"open"``. Built open, closed is still the as-built mouth:
            pressed together as they were built, the lips close.
        points: At how many places across the mouth it holds, each closing and peeling on its own.
        pos_tol: How close [m] to closed a point's pairs must be pressed (the largest pair's) for it to close.
        rot_tol: How close [rad] in rotation the strips of an export's point must come to close (PhysX's
            strips; RoboSimStudio holds node pairs, which have no rotation of their own).
        release_pos_tol: How far [m] apart a point must first come before it can close again; ``None``
            is twice ``pos_tol``.
        inset: How many rows of nodes in from the mouth row it holds (a zip-lock's track is a little inside
            the mouth).
        hold: Each node's stiffness [N/m] toward its partner.
    """
    return MechanismSpec(
        name=name,
        type="seal",
        a=bag,
        b="",
        initial_state=state,
        break_force=break_force,
        pos_tol=pos_tol,
        rot_tol=rot_tol,
        release_pos_tol=release_pos_tol,
        points=int(points),
        inset=int(inset),
        hold=hold,
    )


def stick(
    name: str,
    sheet: str,
    on: str,
    *,
    break_force: float | None = None,
    reach: float = 0.004,
    hold: float = 2000.0,
    state: str = "stuck",
) -> MechanismSpec:
    """A label, sticker or piece of tape stuck on a body, whatever its colliders are.

    When the scene is ready, every node of ``sheet`` within ``reach`` of the surface of any collider of
    ``on`` (box, sphere, capsule, cylinder, cone, mesh or convex hull) is bonded to the nearest point of
    that surface, a contact radius off it, in the body's frame: it moves with the body, and the body
    feels the sheet's pull. A bond pulled harder than ``break_force`` lets go for good, so a pull at one
    edge peels the sheet off bond by bond. ``stuck`` while any bond holds, ``peeled`` once none does.

    The sheet is a SuperDex sheet (``rss.sheet`` under ``physics=rss.SEAL_500HZ``). It is laid where it
    lies after its settle: lay it on (or a contact radius over) the surface, and give one on a side or
    under face ``settle_frames=0``, or it slides off before it is stuck.

    Args:
        name: The stick's name in the scene.
        sheet: The sheet (``rss.sheet``) that sticks.
        on: The body it sticks to: an entity's name, or ``"entity/body"``; a static one sticks it to the world.
        break_force: The pull [N] one bond lets go at; ``None`` never. A peel front loads the bonds along
            it at once, so a label pulled off across its width peels at about this times the bonds across.
        reach: How far [m] off the surface a node may lie and still be stuck.
        hold: Each bond's stiffness [N/m].
        state: ``"stuck"`` (the default) or ``"peeled"``: built peeled, nothing is stuck.
    """
    return MechanismSpec(
        name=name,
        type="stick",
        a=sheet,
        b=on,
        initial_state=state,
        break_force=break_force,
        reach=reach,
        hold=hold,
    )
