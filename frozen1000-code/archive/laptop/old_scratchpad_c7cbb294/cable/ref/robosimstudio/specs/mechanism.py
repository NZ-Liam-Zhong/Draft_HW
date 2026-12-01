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
  With ``restick=True`` the adhesive stays live: a node pressed within
  ``pos_tol`` of the body's surface bonds where it touches -- a label carried
  over from its backing strip and pressed on, a peeled sticker pressed back, a
  carton pressed onto an adhesive dot -- once it has first been
  ``release_pos_tol`` off it.

Stage 5 adds a connector and two device controls:

* :func:`plug` -- a USB or charger plug, a ribbon (flex) cable's connector or a
  battery connector seated in its port: ``plugged`` / ``unplugged``. A snap
  (one weld, pulled out past ``break_force``, re-seated within ``pos_tol``)
  that, given an ``insert_axis``, re-seats only lined up on that axis.
* :func:`button` -- a push button on a device (a printer's power key, a
  machine's start or clamp button): a real prismatic joint with a spring,
  ``released`` / ``pressed`` while held past its trigger depth, or -- a
  latching (push-on push-off) one -- ``off`` / ``on``, toggled on every press.
* :func:`switch` -- a two-position toggle (a drill press's on/off lever): a real
  revolute joint between two stops with an over-centre spring, ``off`` /
  ``on`` by which side of centre the lever is.

Stage 6 adds an electronic state on top of a control:

* :func:`latch` -- a device's electronic state (a printer's or copier's
  ``asleep`` / ``awake``, a machine's ``standby`` / ``ready``) that a press of
  a key toggles: the key is an asset's own joint (a ``sleep_button`` link of an
  articulated printer, pressed past ``press``) or an :func:`button`. Nothing
  moves: it reads the key, keeps the state (each press, after the key has come
  back past ``release``, steps to the next state), and swaps the look of the
  device's ``screen`` (its shapes' colour; a dark screen while asleep).

A join, snap or plug may name a **soft part** on one side (a SuperDex sponge or
soft body, sheet, cloth or rod): a rubber gasket on a cap, an O-ring on a
connector, a cord's end in its port, a ribbon cable in its connector, a
membrane seated in a frame. A patch of its nodes -- the ones on the rigid
part's surface where the two are joined, or ``nodes`` -- is held at its place
in the rigid part's frame, lets go when the patch is pulled off harder than
``break_force`` in total, and (a snap, a plug) is drawn home again when the
patch is brought back within ``pos_tol`` and ``rot_tol``. Soft-to-soft is not
modelled.

Usage::

    scene.add(rss.box(name="case", half=(0.05, 0.04, 0.03), at=(0, 0, 0.03)))
    scene.add(rss.box(name="lid", half=(0.05, 0.04, 0.004), at=(0, 0, 0.064), mass=0.03))
    scene.add(rss.snap("lid_snap", "lid", "case", break_force=2.0))
    # a bolt standing in its hole, head up (its +z is the axis, pointing out)
    scene.add(rss.screw("bolt_m6", "bolt", "block", pitch=0.001, thread_len=0.012, crack_torque=0.05))
    # a zip-lock bag shut at its mouth (its bag on SuperDex), and a label on a phone case (physics=rss.SEAL_500HZ)
    scene.add(rss.seal("zip", "bag", points=3, break_force=1.5))
    scene.add(rss.stick("label_glue", "label", "case", break_force=0.05))
    # a USB plug in its port, pulled out along the port's +x; a power key and an on/off lever on a static printer
    scene.add(rss.plug("usb", "usb_plug", "laptop", break_force=6.0, insert_axis=(1, 0, 0)))
    scene.add(rss.button("power", "power_key", on="printer", travel=0.003, press_force=4.0, latch=True))
    scene.add(rss.switch("mains", "mains_lever", on="printer", throw=0.5, flip_torque=0.03))
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

__all__ = [
    "MECHANISM_SCHEMA",
    "MECHANISM_STATES",
    "MechanismSpec",
    "button",
    "join",
    "latch",
    "plug",
    "screw",
    "seal",
    "snap",
    "stick",
    "switch",
]

MECHANISM_SCHEMA = "rss-mechanism/1"
"""The descriptor's schema tag."""

MECHANISM_STATES: dict[str, tuple[str, ...]] = {
    "join": ("joined", "broken"),
    "snap": ("snapped", "separate"),
    "screw": ("seated", "threaded", "loose"),
    "seal": ("closed", "open"),
    "stick": ("stuck", "peeled"),
    "plug": ("plugged", "unplugged"),
    "button": ("released", "pressed"),
    "switch": ("off", "on"),
    "latch": ("asleep", "awake"),
}
"""Type -> its states, ``(joined state, ..., free state)``: the weld is enabled in the first and every
row is off in the last. A screw's middle state, ``threaded``, holds it on its helix. A seal is ``closed``
while every one of its points is welded; a stick ``stuck`` while any of its bonds holds."""

SEAL_FIELDS = ("points", "inset", "hold")
"""The fields only a seal takes."""

STICK_FIELDS = ("reach", "hold")
"""The fields only a stick takes (``hold`` is a seal's too)."""

SOFT_FIELDS = ("reach", "hold")
"""A join's, snap's or plug's fields for a soft part on one side (with ``nodes``): how far off the rigid part's
surface a held node may lie, and the held patch's stiffness."""

SOFT_REACH = 0.003
"""A soft join's default ``reach`` [m]: its patch is the soft part's nodes this close (past a contact radius) to
the rigid part's surface, where the two are joined."""

SOFT_TRAVEL = 0.001
"""A soft join's default give [m]: with no ``hold``, its patch's stiffness is ``break_force`` over this, so it is
pulled about this far off its place before it lets go."""

SOFT_HOLD = 2000.0
"""A soft join with no ``hold`` and no ``break_force``: its patch's stiffness [N/m] per held node."""

RESTICK_PRESS = 0.001
"""A re-sticking stick's default ``pos_tol`` [m]: how far past a contact radius off the surface a node may be and bond."""

LATCH_STATES = ("off", "on")
"""A latching (push-on push-off) button's states: a press toggles them."""

DEVICE_FIELDS = {
    "button": ("throw", "trigger", "release", "actuation", "labels"),
    "switch": ("throw", "actuation", "pivot"),
    "latch": ("release", "labels"),
}
"""The fields only a button or a switch takes."""

DEVICES = ("button", "switch")
"""The types that are a real joint between a part and its device (the device may be the world), not a weld."""

LATCH_FIELDS = ("source", "source_kind", "press", "screen", "looks", "sets")
"""The fields only a latch takes."""

LATCH_SOURCES = ("joint", "button")
"""What a latch reads its presses off: an asset's (or any built) joint, or an :func:`button`."""

SCREEN_OFF = (0.035, 0.038, 0.042)
"""A latch's default look for its first (rest) state when it names a ``screen`` and no ``looks``: a dark,
unlit display. Its other states show the screen as built (``None``)."""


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
            still be stuck to it (as laid at build, or by ``set_state``).
        restick: A stick: its bonds form again where the sheet is pressed onto
            the body (within ``pos_tol``, once a node has been ``release_pos_tol``
            off the surface), rather than only where it was laid at build.
        nodes: A join, snap or plug with a soft part on one side: which of its
            nodes are held (its own indices from 0; negative counts from its
            last), or ``None`` for every node within ``reach`` of the rigid
            part's surface. ``reach`` is then how far off the surface a held
            node may lie, and ``hold`` the patch's stiffness [N/m] in all.
        mated: A join, snap or plug: ``b``'s pose in ``a``'s frame when joined,
            ``(x, y, z, qx, qy, qz, qw)``; ``None`` is the as-built pose.
        throw: A button: its stroke [m] from rest to bottomed out. A switch:
            the angle [rad] between its two positions.
        trigger: A button: how far in [m] it registers a press.
        release: A button: how far back out [m] (its depth below this) a
            press lets go -- the hysteresis that keeps it from chattering.
        actuation: A button: the push [N] it takes to press it to ``trigger``.
            A switch: the torque [N m] about its axis that flips it.
        latch: A button: ``True`` toggles ``off`` / ``on`` on every press (a
            push-on push-off key); ``False`` is ``pressed`` only while held.
        pivot: A switch: the point its axis passes through, in the lever's frame.
        labels: A button: its two states' names, ``(rest, pushed)``. A latch: its states, in the order a press
            steps through them (two or more).
        source: A latch: what it reads -- ``"entity/joint"`` (an asset's joint, by its name) or a button's name.
        source_kind: A latch: ``"joint"`` or ``"button"``.
        press: A latch on a joint: the joint coordinate [m, or rad for a hinge] past which a press registers,
            signed: ``q >= press`` for a positive one, ``q <= press`` for a negative one. :attr:`release` (same
            sign, nearer 0) is where the key must come back to before the next press counts.
        screen: A latch: the parts whose look it swaps -- ``"entity"``, ``"entity/body"`` or
            ``"entity/body/shape"`` (a shape by the last segment of its label).
        looks: A latch: ``((state, colour or None), ...)`` for every state, in :attr:`states` order; ``None``
            shows the screen as built. A colour is linear RGB in [0, 1]; on a textured screen it tints the texture.
        sets: A latch: ``((button, state), ...)`` -- buttons that put it in one state when pressed (a separate wake
            key and sleep key), besides (or instead of) its toggling key.

    A plug, a button and a switch read :attr:`axis` too: a plug's in ``a``'s
    (the socket's) frame, pointing the way the plug comes out; a button's
    (the way it is pushed in) and a switch's (its hinge, right-handed from
    ``off`` to ``on``) in ``b``'s own frame as built.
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
    throw: float | None = None
    trigger: float | None = None
    release: float | None = None
    actuation: float | None = None
    latch: bool = False
    pivot: tuple[float, float, float] | None = None
    labels: tuple[str, str] | None = None
    restick: bool = False
    nodes: tuple[int, ...] | None = None
    source: str = ""
    source_kind: str = ""
    press: float | None = None
    screen: tuple[str, ...] = ()
    looks: tuple[tuple[str, tuple[float, float, float] | None], ...] | None = None
    sets: tuple[tuple[str, str], ...] = ()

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
        elif self.type in DEVICES:
            if not self.b:
                raise ValueError(f"{self.type} {self.name!r}: name the part that moves")
        elif self.type == "latch":
            if not self.source and not self.sets:
                raise ValueError(f"latch {self.name!r}: name the key it reads (joint='entity/joint' or button=...)")
        elif not self.a or not self.b:
            raise ValueError(f"mechanism {self.name!r}: name both parts (a={self.a!r}, b={self.b!r})")
        if self.labels is not None:
            labels = tuple(str(v) for v in self.labels)
            if self.type == "latch":
                if len(labels) < 2 or not all(labels) or len(set(labels)) != len(labels):
                    raise ValueError(f"latch {self.name!r}: states are two or more different names, not {labels!r}")
            elif self.type != "button" or len(labels) != 2 or not all(labels) or labels[0] == labels[1]:
                raise ValueError(f"mechanism {self.name!r}: labels are a button's two different state names")
            object.__setattr__(self, "labels", labels)
        if self.a == self.b:
            raise ValueError(f"mechanism {self.name!r}: joins {self.a!r} to itself; name two different parts")
        if self.mated is not None:
            if self.type not in ("join", "snap", "plug", "screw") or len(self.mated) != 7:
                raise ValueError(
                    f"mechanism {self.name!r}: mated is (x, y, z, qx, qy, qz, qw), for a join, snap, plug or screw"
                )
            if self.type == "screw" and self.initial_state != "loose":
                raise ValueError(
                    f"screw {self.name!r}: mated is the seat of a screw built apart from its hole, so state='loose'; "
                    "a screw built seated or threaded is built at its seat and takes no mated"
                )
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
            "throw",
            "trigger",
            "actuation",
        ):
            value = getattr(self, field_name)
            if value is not None and not (math.isfinite(float(value)) and float(value) > 0.0):
                raise ValueError(
                    f"mechanism {self.name!r}: {field_name} must be a positive number or None, not {value!r}"
                )
        if self.type in ("snap", "plug") and (self.pos_tol is None or self.rot_tol is None):
            raise ValueError(f"{self.type} {self.name!r} needs pos_tol and rot_tol: how close re-forms it")
        if self.type == "screw":
            if self.break_torque is not None:
                raise ValueError(
                    f"screw {self.name!r}: a screw cracks on crack_torque about its axis, not break_torque"
                )
            self._check_screw()
        else:
            # a plug, a button and a switch take an axis too (theirs, not a screw's)
            screw_only = _SCREW_FIELDS[1:] if self.type in ("plug", *DEVICES) else _SCREW_FIELDS
            if any(getattr(self, f) is not None for f in screw_only) or self.travel:
                raise ValueError(f"mechanism {self.name!r}: a {self.type} takes no screw parameters ({screw_only})")
        if self.axis is not None and not self.is_screw:
            object.__setattr__(self, "axis", _unit(self.axis, f"{self.type} {self.name!r}"))
        device = DEVICE_FIELDS.get(self.type, ())
        stray_device = [
            f for f in DEVICE_FIELDS["button"] + ("pivot",) if f not in device and getattr(self, f) is not None
        ]
        if stray_device or (self.latch and self.type != "button"):
            raise ValueError(f"mechanism {self.name!r}: a {self.type} takes no {stray_device or ['latch']}")
        if self.type in DEVICES:
            self._check_device()
        if self.type == "latch":
            self._check_latch()
        elif any(getattr(self, f) not in (None, "", ()) for f in LATCH_FIELDS):
            raise ValueError(f"mechanism {self.name!r}: a {self.type} takes no {list(LATCH_FIELDS)} (a latch's)")
        own = {"seal": SEAL_FIELDS, "stick": STICK_FIELDS, **dict.fromkeys(("join", "snap", "plug"), SOFT_FIELDS)}
        own = own.get(self.type, ())
        stray = [f for f in (*SEAL_FIELDS, *STICK_FIELDS) if f not in own and getattr(self, f) is not None]
        if stray:
            raise ValueError(f"mechanism {self.name!r}: a {self.type} takes no {stray}")
        if self.type == "seal":
            self._check_seal()
        if self.nodes is not None:
            self._check_nodes()
        if self.restick and self.type != "stick":
            raise ValueError(f"mechanism {self.name!r}: restick is a stick's (an adhesive that sticks again)")
        if self.type == "stick" and not self.restick and (self.pos_tol is not None or self.release_pos_tol is not None):
            raise ValueError(f"stick {self.name!r}: pos_tol and release_pos_tol are a re-sticking stick's (restick=True)")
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

    def _check_device(self) -> None:
        """A button's stroke, trigger and release; a switch's throw and pivot. Neither breaks."""
        name, kind = self.name, self.type
        if self.break_force is not None or self.break_torque is not None:
            raise ValueError(f"{kind} {name!r}: it does not break; give no break_force or break_torque")
        for field_name in ("pos_tol", "rot_tol", "release_pos_tol", "mated"):
            if getattr(self, field_name) is not None:
                raise ValueError(f"{kind} {name!r}: takes no {field_name} (it is a joint, not a weld)")
        if self.throw is None or self.actuation is None or self.axis is None:
            raise ValueError(f"{kind} {name!r} needs throw, actuation and axis")
        if kind == "switch":
            if not float(self.throw) < math.pi:
                raise ValueError(f"switch {name!r}: throw must be under pi rad, not {self.throw!r}")
            pivot = tuple(float(v) for v in (self.pivot if self.pivot is not None else (0.0, 0.0, 0.0)))
            if len(pivot) != 3 or not all(math.isfinite(v) for v in pivot):
                raise ValueError(f"switch {name!r}: pivot must be a 3-vector, not {self.pivot!r}")
            object.__setattr__(self, "pivot", pivot)
            return
        if self.trigger is None or not float(self.trigger) <= float(self.throw):
            raise ValueError(f"button {name!r}: trigger ({self.trigger!r}) must be in (0, travel ({self.throw}))")
        if self.release is None or not (0.0 <= float(self.release) < float(self.trigger)):
            raise ValueError(f"button {name!r}: release ({self.release!r}) must be in [0, trigger ({self.trigger}))")
        if not self.latch and self.initial_state != self.states[0]:
            raise ValueError(
                f"button {name!r}: a momentary button is built {self.states[0]!r} (it springs back); "
                "a latching one (latch=True) may be built on"
            )

    def _check_latch(self) -> None:
        """A latch's key (a joint pressed past ``press``, or a button), its states and its screen's looks."""
        name = self.name
        for field_name in ("break_force", "break_torque", "pos_tol", "rot_tol", "release_pos_tol", "mated", "axis"):
            if getattr(self, field_name) is not None:
                raise ValueError(f"latch {name!r}: takes no {field_name} (it reads a key; it holds nothing)")
        sets = tuple((str(b), str(s)) for b, s in (self.sets.items() if isinstance(self.sets, dict) else self.sets or ()))
        for button, to in sets:
            if not button or to not in self.states:
                raise ValueError(f"latch {name!r}: sets maps a button's name to one of its states {self.states}, "
                                 f"not {button!r}: {to!r}")
        if len({b for b, _ in sets}) != len(sets) or (self.source_kind == "button" and self.source in dict(sets)):
            raise ValueError(f"latch {name!r}: a key is named twice (in sets, or as its toggling key too)")
        object.__setattr__(self, "sets", sets)
        if not self.source and sets:
            if self.source_kind or self.press is not None or self.release is not None:
                raise ValueError(f"latch {name!r}: no toggling key, so no source_kind, press or release")
        elif self.source_kind not in LATCH_SOURCES:
            raise ValueError(f"latch {name!r}: source_kind is one of {LATCH_SOURCES}, not {self.source_kind!r}")
        if self.source_kind == "joint":
            entity, _, joint = str(self.source).partition("/")
            if not entity or not joint:
                raise ValueError(f"latch {name!r}: joint is 'entity/joint' (e.g. 'printer/sleep_button'), not "
                                 f"{self.source!r}")
            press = None if self.press is None else float(self.press)
            if press is None or not math.isfinite(press) or press == 0.0:
                raise ValueError(f"latch {name!r}: press is the joint coordinate a press passes (signed, non-zero; "
                                 f"m for a slide, rad for a hinge), not {self.press!r}")
            release = 0.5 * press if self.release is None else float(self.release)
            if not math.isfinite(release) or release * press < 0.0 or abs(release) >= abs(press):
                raise ValueError(f"latch {name!r}: release ({release!r}) must be between 0 and press ({press}), "
                                 "on the same side")
            object.__setattr__(self, "press", press)
            object.__setattr__(self, "release", release)
        elif self.source and (self.press is not None or self.release is not None):
            raise ValueError(f"latch {name!r}: a latch on a button counts the button's presses; give no press/release "
                             "(set the button's trigger and release instead)")
        screen = (self.screen,) if isinstance(self.screen, str) else tuple(self.screen or ())
        if not all(isinstance(s, str) and s and not s.startswith("/") for s in screen):
            raise ValueError(f"latch {name!r}: screen is part names ('entity', 'entity/body', 'entity/body/shape')")
        object.__setattr__(self, "screen", screen)
        states = self.states
        given = self.looks
        if given is None:
            looks = {s: (SCREEN_OFF if (screen and i == 0) else None) for i, s in enumerate(states)}
        else:
            if not screen:
                raise ValueError(f"latch {name!r}: looks are its screen's; name the screen")
            items = given.items() if isinstance(given, dict) else given
            looks = dict.fromkeys(states)
            for state, colour in items:
                if state not in states:
                    raise ValueError(f"latch {name!r}: looks names {state!r}, which is not one of its states {states}")
                if colour is not None:
                    colour = tuple(float(v) for v in colour)
                    if len(colour) != 3 or not all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in colour):
                        raise ValueError(f"latch {name!r}: a look is an RGB colour in [0, 1] or None, not {colour!r}")
                looks[state] = colour
        object.__setattr__(self, "looks", tuple((s, looks[s]) for s in states))

    @property
    def look(self) -> dict[str, tuple[float, float, float] | None]:
        """A latch: state -> its screen's colour (``None``: as built)."""
        return dict(self.looks or ())

    def next_state(self, state: str) -> str:
        """A latch: the state a press steps ``state`` to (its states in a cycle)."""
        states = self.states
        return states[(states.index(state) + 1) % len(states)]

    @property
    def is_latch(self) -> bool:
        return self.type == "latch"

    def _check_nodes(self) -> None:
        """A soft part's held nodes: whole numbers, none twice, for a join, snap or plug."""
        nodes = self.nodes
        if isinstance(nodes, (int, str)) or not hasattr(nodes, "__iter__"):
            raise ValueError(f"mechanism {self.name!r}: nodes must be a sequence of node indices, not {nodes!r}")
        nodes = tuple(nodes)
        whole = all(not isinstance(n, bool) and hasattr(n, "__index__") for n in nodes)
        if self.type not in ("join", "snap", "plug") or not nodes or not whole:
            raise ValueError(
                f"mechanism {self.name!r}: nodes are a soft part's held nodes (whole numbers), for a join, snap or plug"
            )
        if len({int(n) for n in nodes}) != len(nodes):
            raise ValueError(f"mechanism {self.name!r}: nodes names a node twice")
        object.__setattr__(self, "nodes", tuple(int(n) for n in nodes))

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
        """Its states, ``(joined state, ..., free state)``: the weld is on in the first, every row off in the last.

        A button's are ``(rest, pushed)``: ``released`` / ``pressed``, a latching one's ``off`` / ``on``, or its
        :attr:`labels`. A switch's are ``off`` / ``on``.
        """
        if self.labels is not None:
            return self.labels
        if self.type == "button" and self.latch:
            return LATCH_STATES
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
    def is_device(self) -> bool:
        """A button or a switch: a real joint between a part and its device, and a state read off it."""
        return self.type in DEVICES

    @property
    def is_plug(self) -> bool:
        return self.type == "plug"

    @property
    def soft_fields(self) -> bool:
        """A join, snap or plug that states a soft part's patch (``nodes``, ``reach`` or ``hold``)."""
        return self.type in ("join", "snap", "plug") and (
            self.nodes is not None or self.reach is not None or self.hold is not None
        )

    @property
    def release_tol(self) -> float | None:
        """How far apart [m] a broken snap must come before it can re-form: :attr:`release_pos_tol`, else 2x ``pos_tol``.

        A re-sticking stick's: how far off the surface [m] a node must first get before it can bond again,
        :attr:`release_pos_tol`, else 2x ``reach``."""
        if self.type == "stick":
            if not self.restick:
                return None
            return float(self.release_pos_tol) if self.release_pos_tol is not None else 2.0 * float(self.reach or 0.0)
        if self.pos_tol is None:
            return None
        return float(self.release_pos_tol) if self.release_pos_tol is not None else 2.0 * float(self.pos_tol)

    @property
    def ends(self) -> tuple[float, float]:
        """A switch: the joint angle [rad] of ``off`` and of ``on``, 0 being as built (where its initial state is)."""
        throw = float(self.throw)
        return (0.0, throw) if self.initial_state == "off" else (-throw, 0.0)

    @property
    def hysteresis(self) -> float:
        """A switch: how far [rad] past centre the lever must go for its state to flip."""
        return SWITCH_HYSTERESIS * float(self.throw)

    @property
    def spring(self) -> tuple[float, float]:
        """``(stiffness, rest)`` of the spring on its joint: ``-stiffness * (q - rest)`` is its force (torque).

        A button's pushes it out: rest ``-trigger``, stiffness ``actuation / (2 trigger)``, so it holds itself
        out against its stop with half its press force and takes ``actuation`` at the trigger depth. A switch's
        is an over-centre spring -- a negative stiffness about the centre of its throw -- that pushes the lever
        away from centre with ``flip_torque`` at either stop, and through to the far stop once it is past.
        """
        if self.type == "button":
            trigger = float(self.trigger)
            return float(self.actuation) / (2.0 * trigger), -trigger
        off, on = self.ends
        return -float(self.actuation) / (0.5 * float(self.throw)), 0.5 * (off + on)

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
        if self.is_device:
            return self._device_descriptor(bodies, joints, params, rel_pose, extra_params)
        if self.is_latch:
            return self._latch_descriptor(bodies, joints, params, extra_params)
        triggers: dict[str, Any] = {}
        if self.is_plug and self.axis is not None:
            params["insert_axis"] = [float(v) for v in self.axis]
        if self.type in ("snap", "plug"):
            triggers[self.type] = {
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

    def _device_descriptor(self, bodies, joints, params, rel_pose, extra_params) -> dict[str, Any]:
        """A button's or a switch's descriptor: no state's joints, no break; its joint in ``params.joint``.

        Its joint (``joints["joint"]``, an exporter's prismatic or revolute joint) is on in every state, so no
        state lists it. ``params.rel_pose`` is the part at rest (a button out, a switch at its initial stop) in
        ``a``'s frame; ``params.axis`` (and a switch's ``pivot``) are in ``a``'s frame too, from that pose.
        """
        ra = _quat_matrix(params["rel_pose"]["q"]) if "rel_pose" in params else None
        p0 = params["rel_pose"]["p"] if "rel_pose" in params else [0.0, 0.0, 0.0]

        def in_a(v, point=False):
            v = [float(x) for x in v]
            if ra is None:
                return v
            out = [sum(ra[i][k] * v[k] for k in range(3)) for i in range(3)]
            return [out[i] + float(p0[i]) for i in range(3)] if point else out

        stiffness, rest = self.spring
        a_state, b_state = self.states
        params.update(axis=in_a(self.axis), throw=float(self.throw), joint=list(joints.get("joint", [])))
        triggers: dict[str, Any] = {}
        if self.type == "button":
            params.update(
                travel_m=float(self.throw),
                trigger_m=float(self.trigger),
                release_m=float(self.release),
                press_force_n=float(self.actuation),
                latch=bool(self.latch),
                spring={"stiffness_n_per_m": stiffness, "rest_m": rest},
            )
            if self.latch:
                triggers["toggle"] = {
                    "from_state": a_state,
                    "to_state": b_state,
                    "depth_m": float(self.trigger),
                    "rearm_depth_m": float(self.release),
                }
            else:
                triggers["press"] = {"from_state": a_state, "to_state": b_state, "depth_m": float(self.trigger)}
                triggers["release"] = {"from_state": b_state, "to_state": a_state, "depth_m": float(self.release)}
        else:
            off, on = self.ends
            params.update(
                pivot=in_a(self.pivot, point=True),
                throw_rad=float(self.throw),
                off_rad=off,
                on_rad=on,
                flip_torque_nm=float(self.actuation),
                spring={"stiffness_nm_per_rad": stiffness, "rest_rad": rest},
            )
            triggers["flip"] = {
                "from_state": "off",
                "to_state": "on",
                "centre_rad": 0.5 * (off + on),
                "hysteresis_rad": self.hysteresis,
            }
        return {
            "schema": MECHANISM_SCHEMA,
            "name": self.name,
            "type": self.type,
            "bodies": list(bodies) if bodies is not None else [self.a or "", self.b],
            "initial_state": self.initial_state,
            "states": {state: {"joints": []} for state in self.states},
            "break": None,
            "triggers": triggers,
            "params": {**params, **(extra_params or {})},
        }

    def _latch_descriptor(self, bodies, joints, params, extra_params) -> dict[str, Any]:
        """A latch's descriptor: no joints of its own, no break; what it reads and what it shows in ``params``.

        ``params.source`` is its key: ``{"kind": "joint", "joint": <the joint, as the reader names it>, "press_q",
        "release_q"}`` (RoboSimStudio's units: m, or rad for a hinge) or ``{"kind": "button", "button": <name>}``
        (each ``press`` of that button's descriptor counts). ``triggers.toggle`` is the rule: every press steps
        the state to the next in ``cycle``. ``params.looks`` is state -> the screen's colour (``None``: as built);
        an exporter adds where the screen and each look are (``extra_params``). A task reads the state, the
        presses and the ``events`` (``(time, from, to)``) since a reset: ``params.check`` says how a
        ``mechanism_state`` check with ``sequence`` / ``min_presses`` reads them.
        """
        states = list(self.states)
        source: dict[str, Any] | None = {"kind": self.source_kind}
        if not self.source:
            source = None
        elif self.source_kind == "joint":
            source.update(
                name=self.source,
                joint=(joints.get("source") or [self.source])[0],
                press_q=float(self.press),
                release_q=float(self.release),
                pressed_when="q >= press_q" if float(self.press) > 0 else "q <= press_q",
            )
        else:
            source.update(button=self.source)
        params.update(
            source=source,
            sets=[{"button": b, "to_state": s} for b, s in self.sets],
            screen=list(self.screen),
            looks={s: (None if c is None else [float(v) for v in c]) for s, c in (self.looks or ())},
            check={
                "measure": "mechanism_state",
                "value": "the state now",
                "sequence": "args.sequence: these states entered in this order since the reset, else 'pending'",
                "min_presses": "args.min_presses: at least this many presses since the reset, else 'pending'",
            },
        )
        triggers: dict[str, Any] = {} if source is None else {
            "toggle": {
                "from_state": states[0],
                "to_state": states[1],
                "cycle": states,
                "per": "press",
                "source": self.source_kind,
                **(
                    {"press_q": float(self.press), "release_q": float(self.release)}
                    if self.source_kind == "joint"
                    else {"button": self.source}
                ),
            }
        }
        for b, s in self.sets:
            triggers[f"set:{b}"] = {"from_state": "*", "to_state": s, "per": "press", "source": "button", "button": b}
        return {
            "schema": MECHANISM_SCHEMA,
            "name": self.name,
            "type": self.type,
            "bodies": list(bodies) if bodies is not None else [self.a or "", self.b],
            "initial_state": self.initial_state,
            "states": {state: {"joints": []} for state in states},
            "break": None,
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
            params.update(hold_n_per_m=float(self.hold or 0.0), reach_m=float(self.reach or 0.0), restick=bool(self.restick))
            if self.restick:
                # a node of the sheet that is pressed within pos_tol of the body's surface (past a contact radius),
                # having been release_pos_tol off it since it last let go, bonds there
                triggers["stick"] = {
                    "from_state": free,
                    "to_state": self.joined_state,
                    "per": "node",
                    "pos_tol_m": float(self.pos_tol),
                    "release_pos_tol_m": float(self.release_tol),
                }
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


SWITCH_HYSTERESIS = 0.1
"""A switch flips this fraction of its throw past centre, so a lever held at centre does not chatter."""


def _f(value: float | None) -> float | None:
    return None if value is None else float(value)


def _unit(v: Any, what: str) -> tuple[float, float, float]:
    axis = tuple(float(x) for x in v)
    n = math.sqrt(sum(x * x for x in axis)) if len(axis) == 3 and all(math.isfinite(x) for x in axis) else 0.0
    if n < 1e-9:
        raise ValueError(f"{what}: axis must be a non-zero 3-vector, not {v!r}")
    return tuple(x / n for x in axis)


def _quat_matrix(q: Any) -> list[list[float]]:
    x, y, z, w = (float(v) for v in q)
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]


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
    nodes: tuple[int, ...] | None = None,
    reach: float | None = None,
    hold: float | None = None,
) -> MechanismSpec:
    """Glue or weld part ``b`` to part ``a`` where they stand as built.

    One of them may be a soft part (a SuperDex sponge, soft body, sheet, cloth or rod): it is held as
    :func:`snap` says, and a soft join never re-forms.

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
        nodes: A soft part's held nodes (:func:`snap`); ``None`` is its nodes on the rigid part.
        reach: A soft part: how far [m] off the rigid part's surface a held node may lie; ``None`` is 3 mm.
        hold: A soft part: the held patch's stiffness [N/m], spread over its nodes; ``None`` is ``break_force``
            over 1 mm (it gives about 1 mm before it pops).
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
        nodes=nodes,
        reach=reach,
        hold=hold,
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
    nodes: tuple[int, ...] | None = None,
    reach: float | None = None,
    hold: float | None = None,
) -> MechanismSpec:
    """A snap-fit: ``b`` held on ``a`` where it stands as built, pulled off past ``break_force``, re-formed when pushed back.

    **A soft part.** One of ``a`` and ``b`` may be a deformable with no rigid body -- a SuperDex sponge or soft
    body (a rubber gasket, a foam liner, a silicone membrane), a sheet or cloth (a ribbon cable, a badge
    strap), a rod or band (a cord, an O-ring) -- and the other a rigid body (static is fine; a slab is not a
    body). A patch of the soft part's nodes is then held in the rigid part's frame by SuperDex node pins
    riding the body (the body feels them): its nodes within ``reach`` of the body's surface where the two are
    joined, or the ``nodes`` named (a cord's plug end: ``nodes=(-3, -2, -1)``). Joined as built (no
    ``mated``), each held node is held where it rests after the settle, so nothing moves. ``break_force`` is
    the patch's total pull off the body (its nodes' pulls summed; a push into the surface does not count),
    ``break_torque`` its twist. Brought back with the patch's centre within ``pos_tol`` of its place and its
    best-fit turn within ``rot_tol`` (once it has first come ``release_pos_tol`` away), it snaps again, drawn
    home over 0.2 s. For ``mated``, a soft part's pose is the centroid of its held nodes as built (of all its
    nodes when ``nodes`` is not given), with the world's axes: a gasket built on the table with ``mated`` on
    a cap's base is held there by its nodes that then lie on the base (any inside it put on its surface).
    Needs the soft part on SuperDex (``rss.SEAL_500HZ``, ``rss.BAG_60HZ``, or its kind routed there).
    Soft-to-soft is not modelled.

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
        nodes: A soft part's held nodes (its own indices; negative from its last); ``None`` is every node
            within ``reach`` of the rigid part's surface.
        reach: A soft part: how far [m] off the rigid part's surface a held node may lie; ``None`` is 3 mm.
        hold: A soft part: the held patch's stiffness [N/m], spread over its nodes; ``None`` is ``break_force``
            over 1 mm (it gives about 1 mm before it pops).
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
        nodes=nodes,
        reach=reach,
        hold=hold,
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
    mated: tuple[float, ...] | None = None,
) -> MechanismSpec:
    """A screw, bolt or screw cap ``part`` in a threaded hole of ``into``: seated, threaded or loose.

    Build it where it stands seated (or, ``state="threaded"``, ``travel``
    out of its seat): that pose is the seated one. A screw built apart from its hole (on the table, in a tray)
    is ``state="loose"`` with ``mated`` = its seated pose in ``into``'s frame ``(x, y, z, qx, qy, qz, qw)``;
    it engages when brought onto the hole's axis at the thread entry and turned in.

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
        mated=None if mated is None else tuple(float(v) for v in mated),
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
    restick: bool = False,
    pos_tol: float | None = None,
    release_pos_tol: float | None = None,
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

    ``restick=True`` keeps the adhesive live, per node: a node pressed within ``pos_tol`` of the body's
    surface (past a contact radius) bonds where it touches, as long as it has been ``release_pos_tol`` off
    the surface since it last let go (or since the scene was built). That is a label that starts on its
    backing strip or in a roll, apart from what it goes on (``state="peeled"``), carried over and pressed
    on; a sticker peeled and pressed back; a carton pressed onto an adhesive dot and lifted with it. The
    state reads the same: ``stuck`` while any bond holds. Only a sheet's (or a SuperDex soft body's)
    nodes on a rigid body: sheet-to-sheet adhesion is not modelled.

    Args:
        name: The stick's name in the scene.
        sheet: The sheet (``rss.sheet``) that sticks.
        on: The body it sticks to: an entity's name, or ``"entity/body"``; a static one sticks it to the world.
        break_force: The pull [N] one bond lets go at; ``None`` never. A peel front loads the bonds along
            it at once, so a label pulled off across its width peels at about this times the bonds across.
        reach: How far [m] off the surface a node may lie and still be stuck.
        hold: Each bond's stiffness [N/m].
        state: ``"stuck"`` (the default) or ``"peeled"``: built peeled, nothing is stuck (until pressed on,
            with ``restick``).
        restick: Bonds form again wherever the sheet is pressed onto the body.
        pos_tol: With ``restick``: how close [m] past a contact radius a node must be pressed to bond;
            ``None`` is 1 mm.
        release_pos_tol: With ``restick``: how far [m] off the surface a node must first get before it can
            bond again; ``None`` is twice ``reach``.
    """
    if restick and pos_tol is None:
        pos_tol = RESTICK_PRESS
    return MechanismSpec(
        name=name,
        type="stick",
        a=sheet,
        b=on,
        initial_state=state,
        break_force=break_force,
        reach=reach,
        hold=hold,
        restick=bool(restick),
        pos_tol=pos_tol,
        release_pos_tol=release_pos_tol,
    )


def plug(
    name: str,
    plug: str,
    socket: str,
    *,
    break_force: float | None,
    mated: tuple[float, ...] | None = None,
    state: str = "plugged",
    pos_tol: float = 0.002,
    rot_tol: float = 0.05,
    insert_axis: tuple[float, float, float] | None = None,
    release_pos_tol: float | None = None,
    break_torque: float | None = None,
    nodes: tuple[int, ...] | None = None,
    reach: float | None = None,
    hold: float | None = None,
) -> MechanismSpec:
    """A connector seated in its port: a USB or charger plug, a ribbon (flex) cable's connector, a battery's.

    The plug may be a soft part with no rigid connector of its own: a cord or cable (``rss.rod``) whose end
    is in the port, a ribbon cable (a cloth sheet) whose end is in its connector. Its end is held as
    :func:`snap` holds a soft part: name the end's nodes (``nodes=(-3, -2, -1)``, a rod's last three) or let
    the nodes within ``reach`` of the socket's surface be it. ``insert_axis`` is in the socket's frame, and the
    socket must be the rigid part.

    A snap (:func:`snap`) between ``socket`` and ``plug`` named for what it is: ``plugged`` holds the plug where
    it stands as built (or at ``mated``) with one weld, pulled out harder than ``break_force`` it is
    ``unplugged``, and pushed back home it is ``plugged`` again.

    * Without ``insert_axis`` it re-seats as a snap does: within ``pos_tol`` and ``rot_tol`` of seated, once it
      has first come ``release_pos_tol`` out.
    * With ``insert_axis`` -- the direction the plug comes out, in the socket's frame -- it re-seats only lined
      up on that axis: within ``pos_tol`` of it sideways, ``rot_tol`` of aligned, and no more than ``pos_tol``
      short of home along it (pushed in further is home). The axis is in the descriptor, for a controller or a
      task that pulls along it.

    Args:
        name: The plug's name in the scene.
        plug: The plug (or cable end, or battery connector): an entity's name, or ``"entity/body"``.
        socket: What it plugs into (a phone, a laptop, a motherboard; may be static).
        break_force: The pull [N] that unplugs it, required (``None`` says it never comes out by force). A USB-C
            plug holds ~10-20 N, a micro-USB ~5-10 N, a flex cable's connector ~1-3 N, a battery's ~5-10 N.
        mated: Where the plug sits when plugged: ``(x, y, z, qx, qy, qz, qw)``, its pose in the socket's
            frame; ``None`` is the as-built pose. Needed when it is built ``unplugged`` and apart.
        state: ``"plugged"`` (the default) or ``"unplugged"``.
        pos_tol: How close [m] it must be pushed back for it to seat.
        rot_tol: How close [rad] in rotation.
        insert_axis: The direction [socket frame] the plug comes out of the port, or ``None``.
        release_pos_tol: How far [m] out it must first come after unplugging before it can seat again;
            ``None`` is twice ``pos_tol``.
        break_torque: The twist [N m] that unplugs it, or ``None``.
        nodes: A soft plug's held nodes (its own indices; negative from its last); ``None`` is every node within
            ``reach`` of the socket's surface.
        reach: A soft plug: how far [m] off the socket's surface a held node may lie; ``None`` is 3 mm.
        hold: A soft plug: the held patch's stiffness [N/m], spread over its nodes; ``None`` is ``break_force``
            over 1 mm.
    """
    return MechanismSpec(
        name=name,
        type="plug",
        a=socket,
        b=plug,
        initial_state=state,
        break_force=break_force,
        break_torque=break_torque,
        pos_tol=pos_tol,
        rot_tol=rot_tol,
        release_pos_tol=release_pos_tol,
        mated=mated,
        axis=None if insert_axis is None else tuple(float(v) for v in insert_axis),
        nodes=nodes,
        reach=reach,
        hold=hold,
    )


def button(
    name: str,
    body: str,
    *,
    travel: float,
    press_force: float,
    on: str | None = None,
    latch: bool = False,
    axis: tuple[float, float, float] = (0.0, 0.0, -1.0),
    trigger: float | None = None,
    release: float | None = None,
    states: tuple[str, str] | None = None,
    state: str | None = None,
) -> MechanismSpec:
    """A push button: ``body`` on a real prismatic joint in its device ``on``, a spring holding it out.

    Build the button's cap (an ``rss.box`` or ``rss.cylinder``, a free part of a few grams) where it stands
    at rest, out. The build puts it on a slide along ``axis`` (the way it is pushed in, in the cap's own frame)
    from its rest pose to ``travel`` in, with a spring that holds it out against its stop with half
    ``press_force`` and takes ``press_force`` at the ``trigger`` depth; its contacts with the device are off
    (it travels into the housing). Its state is read off the joint:

    * momentary (``latch=False``): ``released`` -> ``pressed`` once pushed ``trigger`` in, back to
      ``released`` once it is let out above ``release``;
    * latching (``latch=True``, push-on push-off): every press (in past ``trigger``, after having come back
      above ``release``) toggles ``off`` <-> ``on``; the cap still springs back.

    A task reads ``sim.mechanisms[name].state``. The device may be static (a machine, a wall panel), the world
    (``on=None``), or a part that moves: a free body (a hand-held drill, a phone turned over, a speaker held up)
    or a link of an articulated asset (``"printer/panel"``, a hinged cabinet door). On a moving device the
    button's slide hangs off the device's body and travels with it; the cap is built right after its device
    (nothing may be declared to build between them). Needs ``physics=rss.MUJOCO_500HZ``, the device on MuJoCo too.

    Args:
        name: The button's name in the scene.
        body: The button's cap: an entity's name (a free body).
        travel: Its stroke [m], rest to bottomed out (a keyboard key ~4 mm, a tactile switch ~0.3-1 mm, a machine's
            mushroom button ~4-6 mm).
        press_force: The push [N] it takes to press it to ``trigger`` (a tactile switch ~1.5-3 N, a printer key
            ~3-5 N, an industrial push button ~5-15 N).
        on: The device it is in (static or moving: an entity's name, or ``"entity/body"`` for a link), or
            ``None`` for the world.
        latch: Push-on push-off (``off`` / ``on``) rather than momentary (``released`` / ``pressed``).
        axis: The direction it is pushed in, in the cap's own frame as built; ``(0, 0, -1)`` presses down.
        trigger: How far in [m] it registers a press; ``None`` is 60 % of ``travel``.
        release: Above which depth [m] a press lets go; ``None`` is half of ``trigger``.
        states: Its two states' names ``(rest, pushed)``, e.g. ``("idle", "clamping")``; ``None`` is the
            default pair.
        state: Its initial state; ``None`` is the first. Only a latching button may start in its second.
    """
    trigger = 0.6 * float(travel) if trigger is None else float(trigger)
    release = 0.5 * trigger if release is None else float(release)
    names = tuple(states) if states is not None else (LATCH_STATES if latch else MECHANISM_STATES["button"])
    return MechanismSpec(
        name=name,
        type="button",
        a=on or "",
        b=body,
        initial_state=names[0] if state is None else state,
        axis=tuple(float(v) for v in axis),
        throw=float(travel),
        trigger=trigger,
        release=release,
        actuation=float(press_force),
        latch=bool(latch),
        labels=None if states is None else tuple(states),
    )


def switch(
    name: str,
    body: str,
    *,
    flip_torque: float,
    on: str | None = None,
    throw: float = 0.5,
    axis: tuple[float, float, float] = (0.0, 1.0, 0.0),
    pivot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    state: str = "off",
) -> MechanismSpec:
    """A two-position toggle switch or lever: ``body`` on a real revolute joint in its device, ``off`` / ``on``.

    Build the lever where it stands in its initial ``state`` (at that stop). The build hinges it about ``axis``
    (in the lever's own frame; a turn about it, right-handed, goes from ``off`` to ``on``) through ``pivot``
    (in the lever's frame: its root, not its middle), between two stops ``throw`` apart, with an over-centre
    spring: at either stop it holds against the stop with ``flip_torque``, pushed past centre it snaps through
    to the other stop. Its state is the side of centre it is on (flipping ``0.1 * throw`` past centre). Its
    contacts with the device are off.

    A task reads ``sim.mechanisms[name].state``. The device may be static, the world (``on=None``), or a part
    that moves (a free body -- a breaker flipped in the hand, a drill's direction slider -- or an articulated
    asset's link): then the hinge hangs off the device's body and travels with it. Needs
    ``physics=rss.MUJOCO_500HZ``.

    Args:
        name: The switch's name in the scene.
        body: The lever (or rocker): an entity's name (a free body).
        flip_torque: The torque [N m] about the axis that flips it (a panel toggle ~0.02-0.05 N m, a machine's
            lever switch ~0.1-0.5 N m).
        on: The device it is on (static or moving; ``"entity/body"`` for a link), or ``None`` for the world.
        throw: The angle [rad] between its two stops.
        axis: The hinge, in the lever's frame, pointing so that a right-handed turn about it goes off -> on.
        pivot: A point on the hinge, in the lever's frame.
        state: ``"off"`` (the default) or ``"on"``: where it stands as built.
    """
    return MechanismSpec(
        name=name,
        type="switch",
        a=on or "",
        b=body,
        initial_state=state,
        axis=tuple(float(v) for v in axis),
        throw=float(throw),
        actuation=float(flip_torque),
        pivot=tuple(float(v) for v in pivot),
    )


def latch(
    name: str,
    *,
    joint: str | None = None,
    button: str | None = None,
    press: float | None = None,
    release: float | None = None,
    states: tuple[str, ...] = ("asleep", "awake"),
    initial: str | None = None,
    state: str | None = None,
    screen: str | tuple[str, ...] = (),
    looks: dict[str, tuple[float, float, float] | None] | None = None,
    sets: dict[str, str] | None = None,
) -> MechanismSpec:
    """A device's electronic state toggled by a key: a printer's or copier's ``asleep`` / ``awake``.

    It reads a key that is already in the scene and moves nothing:

    * ``joint="printer/sleep_button"`` -- an articulated asset's own key joint (by its name in the asset), pressed
      when its coordinate passes ``press`` (signed, in the joint's units: m for a slide, rad for a hinge; give the
      sign the key moves when pushed in), let go once it is back past ``release`` (default half of ``press``);
    * ``button="printer_power"`` -- an :func:`button` (a cap on its spring slide): each of its presses counts.

    Every press (after the key has come back) steps the state to the next of ``states``, in a cycle: two states
    toggle. A printer with a separate wake key and sleep key: ``sets={"wake_key_button": "awake",
    "sleep_key_button": "asleep"}`` (buttons that put it in one state), with or without a toggling key. ``screen`` names the parts whose look follows the state (``"printer/panel/lcd"`` -- a shape by the last
    segment of its label -- or a whole body or entity); ``looks`` gives each state's colour (linear RGB 0-1;
    on a textured screen it tints the texture, so a dark colour blanks it), ``None`` meaning as built. With a
    screen and no ``looks``, the first state is a dark screen (:data:`SCREEN_OFF`) and the others as built.

    A task reads ``sim.mechanisms[name].state`` (``mechanism_state``); ``.presses`` and ``.events`` count since the
    last reset. A wake-and-sleep task ends in the state it started in, so check it with its history:
    ``{"measure": "mechanism_state", "args": {"a": name, "sequence": ["awake", "asleep"], "min_presses": 2},
    "op": "==", "value": "asleep", "holds_at_start": false}`` -- ``sim.mechanisms[name].reading(sequence=...,
    min_presses=...)`` answers it (``"pending"`` until the history is there).

    Args:
        name: The latch's name in the scene (the task checks it by this name).
        joint: The key's joint, ``"entity/joint"``. Give ``joint`` or ``button``.
        button: The key, an ``rss.button``'s name.
        press: A joint key: the coordinate a press passes (signed).
        release: A joint key: where it must come back to (same sign, nearer 0) before the next press counts.
        states: Its states, in the order a press steps through them; the first is the default initial one.
        initial: Its state at build and after a reset (``state`` is the same, for symmetry with the others).
        state: See ``initial``.
        screen: The part(s) whose colour shows the state.
        looks: State -> colour (or ``None``: as built).
        sets: Button name -> the state a press of it puts the latch in.
    """
    sets = tuple((sets or {}).items())
    if joint is not None and button is not None or (joint is None and button is None and not sets):
        raise ValueError(f"latch {name!r}: give the key it reads, joint='entity/joint' or button='<button name>'")
    if initial is not None and state is not None and initial != state:
        raise ValueError(f"latch {name!r}: initial={initial!r} and state={state!r} disagree")
    names = tuple(str(s) for s in states)
    start = initial if initial is not None else state
    kind = "joint" if joint is not None else ("button" if button is not None else "")
    source = str(joint if joint is not None else (button if button is not None else ""))
    if kind == "joint" and "/" not in source:
        raise ValueError(f"latch {name!r}: joint is 'entity/joint' (e.g. 'printer/sleep_button'), not {source!r}")
    return MechanismSpec(
        name=name,
        type="latch",
        a=source.partition("/")[0] if kind == "joint" else "",
        b=source or sets[0][0],
        initial_state=names[0] if start is None else str(start),
        labels=names,
        source=source,
        source_kind=kind,
        press=None if press is None else float(press),
        release=None if release is None else float(release),
        screen=(screen,) if isinstance(screen, str) else tuple(screen or ()),
        looks=looks,
        sets=sets,
    )
