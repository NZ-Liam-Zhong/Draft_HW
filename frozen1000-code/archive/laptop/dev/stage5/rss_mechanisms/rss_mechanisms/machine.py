"""Mechanism state machines: pure logic, no simulator imports.

One :class:`Mechanism` per descriptor. Each control tick the controller hands it an :class:`Observation`
(relative pose of the two bodies, per-joint broken flags) and gets back a :class:`Decision`: which joints to
disable, which to enable, and the frames (relative pose, body b in body a) to anchor the enabled joints at.

Invariants kept here (and tested):
- the joints that are enabled are always a subset of the current state's joints, so at most one state's joints
  are enabled; when both bodies are present they are exactly the current state's joints;
- a joint is never enabled while either body is missing (its joints are disabled until both are back).

Adding a type: subclass :class:`Mechanism`, override :meth:`Mechanism.check_triggers` (pose-driven transitions)
and, if needed, :meth:`Mechanism.anchor_for` (where joints are anchored when a state is entered) and
:meth:`Mechanism.check_break`. Register it in :data:`MACHINES`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, List, Optional, Tuple, Type

import math

from .descriptor import DeviceParams, MechanismDescriptor, ScrewParams, SealParams, SnapTrigger
from .poses import Pose, pose_error, q_conj, q_mul, q_normalize, q_rotate


@dataclass(frozen=True)
class Observation:
    """What the controller measured this tick for one mechanism.

    ``rel_pose`` is body b in body a's frame, or None when a body is missing (absent from the stage / not
    simulated). ``broken`` maps joint path -> True when the simulator broke that joint (only the currently
    enabled joints are asked; others may be absent).
    """

    rel_pose: Optional[Pose]
    broken: Dict[str, bool] = field(default_factory=dict)
    time: float = 0.0
    pairs: Dict[int, Optional[Pose]] = field(default_factory=dict)
    """A machine with more body pairs than its descriptor's two (a seal's points): pair k's relative pose
    (its second body in its first's frame), or None when a body of it is missing. Filled for the pairs
    :meth:`Mechanism.pairs` names."""

    @property
    def bodies_present(self) -> bool:
        return self.rel_pose is not None


@dataclass(frozen=True)
class Transition:
    from_state: str
    to_state: str
    why: str


@dataclass(frozen=True)
class Decision:
    """What the adapter must do this tick. Apply in order: ``disable``, then ``frames``, then ``enable``."""

    disable: Tuple[str, ...] = ()
    enable: Tuple[str, ...] = ()
    frames: Dict[str, Pose] = field(default_factory=dict)  # joint -> rel pose (b in a) to anchor at; re-anchor
    transition: Optional[Transition] = None
    note: str = ""  # e.g. why joints were held back
    frame_bodies: Dict[str, Tuple[str, str]] = field(default_factory=dict)
    """Joint -> the two bodies its ``frames`` pose relates, where not the descriptor's two (a seal's points)."""
    targets: Dict[str, float] = field(default_factory=dict)
    """Joint -> its drive's new target position (SI: m, rad), applied after ``enable`` (a switch flipping)."""

    @property
    def reanchor(self) -> bool:
        return bool(self.frames)

    @property
    def empty(self) -> bool:
        return not (self.disable or self.enable or self.frames or self.transition or self.targets)


class Mechanism:
    """Base machine: a state, the joints that are enabled, and the break transition."""

    type_name = ""

    def __init__(self, desc: MechanismDescriptor):
        self.desc = desc
        self.state = desc.initial_state
        self.enabled: FrozenSet[str] = frozenset()  # what this machine believes is enabled in the simulator
        self.started = False
        # The initial state's joints keep their authored frames (exported from the start poses) until the
        # first transition; every later enable is re-anchored.
        self._use_authored_frames = True

    # --- hooks for subclasses -------------------------------------------------------------------------------
    def pairs(self) -> Tuple[Tuple[str, str], ...]:
        """Body pairs besides the descriptor's two whose relative pose the controller observes (``obs.pairs``)."""
        return ()

    def check_break(self, obs: Observation) -> Optional[Transition]:
        """Break: any enabled joint of ``break.from_state`` that the simulator reports broken."""
        b = self.desc.break_
        if b is None or self.state != b.from_state:
            return None
        broken = sorted(j for j in self.enabled if obs.broken.get(j))
        if broken:
            return Transition(self.state, b.to_state, f"joint broke: {', '.join(broken)}")
        return None

    def check_triggers(self, obs: Observation) -> Optional[Transition]:
        """Pose-driven transitions (snap, screw progress, ...). Called only when both bodies are present."""
        return None

    def anchor_for(self, state: str, obs: Observation) -> Optional[Pose]:
        """Relative pose (b in a) at which ``state``'s joints are anchored when enabled. Default: where the
        bodies are now (nothing jumps)."""
        return obs.rel_pose

    def observe(self, obs: Observation) -> None:
        """Per-tick bookkeeping (e.g. hysteresis), called before the transition checks."""

    # --- the step -------------------------------------------------------------------------------------------
    def step(self, obs: Observation) -> Decision:
        state_joints = frozenset(self.desc.joints(self.state))
        if not self.started:
            # First tick: everything outside the initial state off. The initial state's joints stay at their
            # authored frames (exported from the start poses) -- no re-anchor.
            self.started = True
            others = tuple(sorted(set(self.desc.joints()) - state_joints))
            if obs.bodies_present:
                self.enabled = state_joints
                return Decision(disable=others, enable=tuple(sorted(state_joints)))
            self.enabled = frozenset()
            return Decision(disable=tuple(sorted(set(self.desc.joints()))),
                            note="a body is missing: joints held disabled")

        if not obs.bodies_present:
            if self.enabled:
                off = tuple(sorted(self.enabled))
                self.enabled = frozenset()
                return Decision(disable=off, note="a body is missing: joints disabled")
            return Decision()

        self.observe(obs)
        tr = self.check_break(obs) or self.check_triggers(obs)
        if tr is not None:
            return self._enter(tr, obs)

        if self.enabled != state_joints:  # bodies came back: restore this state's joints
            return self._enable_state(obs, note="bodies present again: joints restored")
        return Decision()

    def _enter(self, tr: Transition, obs: Observation) -> Decision:
        off = tuple(sorted(self.enabled))
        self.state = tr.to_state
        self.enabled = frozenset()
        self._use_authored_frames = False
        d = self._enable_state(obs)
        return Decision(disable=off, enable=d.enable, frames=d.frames, transition=tr, note=d.note)

    def _enable_state(self, obs: Observation, note: str = "") -> Decision:
        joints = tuple(sorted(self.desc.joints(self.state)))
        if not joints:
            return Decision(note=note)
        anchor = None if self._use_authored_frames else self.anchor_for(self.state, obs)
        frames = {j: anchor for j in joints} if anchor is not None else {}
        self.enabled = frozenset(joints)
        return Decision(enable=joints, frames=frames, note=note)


class JoinMechanism(Mechanism):
    """Glue/weld: ``break.from_state`` -> ``break.to_state`` on break, never re-joins."""

    type_name = "join"


class SnapMechanism(Mechanism):
    """A weld that breaks like a join and re-forms at the mated pose.

    separate -> snapped when the relative pose is within ``pos_tol_m`` / ``rot_tol_rad`` of ``params.rel_pose``,
    but only once armed: after a break (and at start) the parts must first get farther than
    ``release_pos_tol_m`` from the mated pose, so a joint that just broke does not snap straight back.
    On snapping, the joints are anchored at the mated pose (the parts pull into place), not where they are.
    """

    type_name = "snap"

    def __init__(self, desc: MechanismDescriptor):
        super().__init__(desc)
        self.trigger: SnapTrigger = desc.triggers["snap"]
        self.armed = False
        self.last_error: Optional[Tuple[float, float]] = None

    def observe(self, obs: Observation) -> None:
        assert obs.rel_pose is not None and self.desc.rel_pose is not None
        self.last_error = pose_error(obs.rel_pose, self.desc.rel_pose)
        if self.state == self.trigger.from_state and self.last_error[0] > self.trigger.release_pos_tol_m:
            self.armed = True

    def check_triggers(self, obs: Observation) -> Optional[Transition]:
        t = self.trigger
        if self.state != t.from_state or not self.armed or self.last_error is None:
            return None
        dp, dr = self.last_error
        if dp <= t.pos_tol_m and dr <= t.rot_tol_rad:
            return Transition(self.state, t.to_state,
                              f"within tolerance of mated pose (dp={dp:.4g} m, dr={dr:.4g} rad)")
        return None

    def _enter(self, tr: Transition, obs: Observation) -> Decision:
        self.armed = False  # leaving or entering: must clear release_pos_tol before the next snap
        return super()._enter(tr, obs)

    def anchor_for(self, state: str, obs: Observation) -> Optional[Pose]:
        if state == self.trigger.to_state:
            return self.desc.rel_pose
        return obs.rel_pose


class PlugMechanism(SnapMechanism):
    """A connector in its port (``type: plug``): a snap, ``plugged`` / ``unplugged``, its trigger ``triggers.plug``.

    With ``params.insert_axis`` (in a's frame, the way the plug comes out) it re-seats only lined up on it: within
    ``pos_tol_m`` of the axis sideways, ``rot_tol_rad`` of aligned, and at most ``pos_tol_m`` short of home along
    it (pushed in further is home). Without, exactly a snap.
    """

    type_name = "plug"

    def __init__(self, desc: MechanismDescriptor):
        Mechanism.__init__(self, desc)
        self.trigger = desc.triggers["plug"]
        self.armed = False
        self.last_error = None
        axis = desc.params.get("insert_axis")
        if axis is not None:
            n = math.sqrt(sum(float(v) * float(v) for v in axis))
            axis = tuple(float(v) / n for v in axis)
        self.axis = axis

    def check_triggers(self, obs: Observation) -> Optional[Transition]:
        if self.axis is None:
            return super().check_triggers(obs)
        t = self.trigger
        if self.state != t.from_state or not self.armed or self.last_error is None or obs.rel_pose is None:
            return None
        assert self.desc.rel_pose is not None
        d = [obs.rel_pose[0][i] - self.desc.rel_pose[0][i] for i in range(3)]
        out = sum(d[i] * self.axis[i] for i in range(3))
        side = math.sqrt(sum((d[i] - out * self.axis[i]) ** 2 for i in range(3)))
        dr = self.last_error[1]
        if side <= t.pos_tol_m and out <= t.pos_tol_m and dr <= t.rot_tol_rad:
            return Transition(self.state, t.to_state,
                              f"pushed home on its axis (off it {side:.4g} m, short {max(out, 0.0):.4g} m, dr={dr:.4g} rad)")
        return None


def twist_angle(q, q_ref, axis) -> float:
    """The turn [rad] about ``axis`` taking ``q_ref`` to ``q`` (both in one frame, ``axis`` in it), in (-pi, pi]."""
    dq = q_mul(q, q_conj(q_ref))
    return _wrap(2.0 * math.atan2(sum(dq[i] * axis[i] for i in range(3)), dq[3]))


class DeviceMechanism(Mechanism):
    """A button or a switch: a part on a joint (always on, ``params.joint``) whose state is read off where it is.

    No joints switch. A button: its depth along ``axis`` from rest -- momentary, ``pressed`` past
    ``trigger_m`` and back to ``released`` above ``release_m``; latching, toggled each time it goes past
    ``trigger_m`` (having come back above ``release_m`` since the last). A switch: its turn about ``axis`` --
    ``on`` once it is ``hysteresis_rad`` past the centre of its stops, ``off`` once that far back. A switch whose
    simulator has no over-centre spring (PhysX) is given one by its drive: the controller sets the joint's drive
    target to ``targets[on]`` as it flips on (and ``targets[off]`` off), so it snaps through to that stop.
    """

    type_name = "device"

    def __init__(self, desc: MechanismDescriptor):
        super().__init__(desc)
        if desc.device is None or desc.rel_pose is None:
            raise ValueError(f"mechanism {desc.name!r}: a {desc.type} descriptor without its params")
        self.p: DeviceParams = desc.device
        self.rest: Pose = desc.rel_pose
        self.q = 0.0
        self.down = False
        self.presses = self.flips = 0

    def target(self, state: str) -> Optional[float]:
        """A switch's drive target in ``state``, if its simulator needs one set."""
        if self.desc.type != "switch":
            return None
        return self.p.targets[1] if state == "on" else self.p.targets[0]

    def coordinate(self, rel: Pose) -> float:
        a = self.p.axis
        if self.desc.type == "button":
            return sum((rel[0][i] - self.rest[0][i]) * a[i] for i in range(3))
        return twist_angle(rel[1], self.rest[1], a)

    def step(self, obs: Observation) -> Decision:
        first = not self.started
        self.started = True
        targets: Dict[str, float] = {}
        if first:
            want = self.target(self.state)
            if want is not None:
                targets = {j: want for j in self.p.joint}
        if obs.rel_pose is None:
            return Decision(targets=targets)
        self.q = self.coordinate(obs.rel_pose)
        tr = self.check_triggers(obs)
        if tr is not None:
            self.state = tr.to_state
            want = self.target(self.state)
            if want is not None:
                targets = {j: want for j in self.p.joint}
        return Decision(transition=tr, targets=targets)

    def check_triggers(self, obs: Observation) -> Optional[Transition]:
        p, q = self.p, self.q
        if self.desc.type == "switch":
            centre = 0.5 * (p.off_rad + p.on_rad)
            if self.state == "off" and q > centre + p.hysteresis_rad:
                self.flips += 1
                return Transition("off", "on", f"flipped past centre ({q:.4g} rad)")
            if self.state == "on" and q < centre - p.hysteresis_rad:
                self.flips += 1
                return Transition("on", "off", f"flipped back past centre ({q:.4g} rad)")
            return None
        if p.latch:
            if not self.down and q >= p.trigger_m:
                self.down = True
                self.presses += 1
                to = p.pushed if self.state == p.rest else p.rest
                return Transition(self.state, to, f"pressed ({q * 1e3:.3g} mm in)")
            if self.down and q <= p.release_m:
                self.down = False
            return None
        if self.state == p.rest and q >= p.trigger_m:
            self.presses += 1
            return Transition(p.rest, p.pushed, f"pressed ({q * 1e3:.3g} mm in)")
        if self.state == p.pushed and q <= p.release_m:
            return Transition(p.pushed, p.rest, f"let go ({q * 1e3:.3g} mm in)")
        return None

    def _enter(self, tr: Transition, obs: Observation) -> Decision:
        """``set_state``: the state now, and a switch's drive target with it."""
        self.state = tr.to_state
        want = self.target(self.state)
        return Decision(transition=tr, targets={j: want for j in self.p.joint} if want is not None else {})

    def report(self) -> Dict[str, float]:
        if self.desc.type == "button":
            return {"depth_m": self.q, "presses": float(self.presses)}
        return {"angle_rad": self.q, "flips": float(self.flips)}


def _wrap(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _axis_angle(axis, angle: float):
    h = 0.5 * angle
    s = math.sin(h)
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(h))


def screw_coordinates(rel: Pose, seat: Pose, axis, axis_b) -> Tuple[float, float, float, float]:
    """``(travel m, lateral m, tilt rad, twist rad)`` of a screw at ``rel`` (b in a) against its ``seat`` pose.

    Travel is how far out of the seat along ``axis`` (a's frame), lateral how far off the axis, tilt the angle
    between the screw's own axis (``axis_b``, b's frame) and the hole's, twist its turn about the axis from the
    seated orientation, in (-pi, pi]. The same as RoboSimStudio's ``robosimstudio.core.mechanisms.screw_coordinates``.
    """
    (p, q), (ps, qs) = rel, seat
    d = (p[0] - ps[0], p[1] - ps[1], p[2] - ps[2])
    travel = sum(d[i] * axis[i] for i in range(3))
    lat = [d[i] - travel * axis[i] for i in range(3)]
    lateral = math.sqrt(sum(v * v for v in lat))
    now = q_rotate(q, axis_b)
    tilt = math.acos(max(-1.0, min(1.0, sum(now[i] * axis[i] for i in range(3)))))
    dq = q_mul(q, q_conj(qs))
    twist = _wrap(2.0 * math.atan2(sum(dq[i] * axis[i] for i in range(3)), dq[3]))
    return travel, lateral, tilt, twist


class ScrewMechanism(Mechanism):
    """A screw (bolt, cap) in a threaded hole: ``seated`` / ``threaded`` / ``loose``, along ``params.axis``.

    * seated -> threaded: the seated joint breaks (the crack: ``break``, its ``torque`` the crack torque; in
      PhysX the FixedJoint's ``breakTorque``).
    * threaded -> loose: turned out past ``thread_len_m`` (``triggers.unthread``), or a threaded joint broke
      (stripped, ``triggers.strip``).
    * threaded -> seated: turned back in to within ``triggers.seat.travel_m`` of the seat, once it has been
      out twice that since it engaged.
    * loose -> threaded: within ``pos_tol_m`` of the axis and ``rot_tol_rad`` of aligned, no further out than
      ``entry_tol_m`` past the thread entry -- once it has first got ``release_pos_tol_m`` away from there
      (``triggers.thread``) since it came free.

    The simulator holds the helix (in Isaac: a revolute + prismatic + rack-and-pinion on a carrier body); this
    machine reads where the screw is along it. Anchors: entering ``seated``, the seated joint at the seat with
    the screw's turn (nothing spins back); entering ``threaded``, the threaded joints at the screw's pose put on
    the axis at its travel (at most one seat tolerance inside the entry), and ``params.carrier.joints`` (the
    always-on slide) where the carrier is -- so the gear, re-created on enabling, starts from zero.

    The turn is unwrapped from tick to tick, so it needs under half a turn a tick.
    """

    type_name = "screw"

    def __init__(self, desc: MechanismDescriptor):
        super().__init__(desc)
        if desc.screw is None or desc.rel_pose is None:
            raise ValueError(f"mechanism {desc.name!r}: a screw descriptor without its params")
        self.p: ScrewParams = desc.screw
        self.seat: Pose = desc.rel_pose
        self.axis = self.p.axis
        self.axis_b = q_rotate(q_conj(self.seat[1]), self.axis)  # the axis in the screw's frame
        self.travel = self.lateral = self.tilt = self.twist = 0.0
        self.turn = 0.0
        self._prev: Optional[float] = None
        self.armed = False  # threaded: may seat; loose: may engage
        self._first = True

    def step(self, obs: Observation) -> Decision:
        if not self.started and obs.bodies_present:
            self.observe(obs)  # the first tick only switches joints; read where the screw starts all the same
        return super().step(obs)

    # --- reading the screw ------------------------------------------------------------------------------------
    def observe(self, obs: Observation) -> None:
        assert obs.rel_pose is not None
        self.travel, self.lateral, self.tilt, self.twist = screw_coordinates(obs.rel_pose, self.seat, self.axis,
                                                                             self.axis_b)
        if self._prev is None:
            self.turn = self.twist
        else:
            self.turn += _wrap(self.twist - self._prev)
        self._prev = self.twist
        if self._first:
            self._first = False
            self.armed = self.state == "threaded" and self.travel > 2.0 * self.p.seat_travel_m

    def check_break(self, obs: Observation) -> Optional[Transition]:
        tr = super().check_break(obs)
        if tr is not None:
            return tr
        if self.state == "threaded":
            broken = sorted(j for j in self.enabled if obs.broken.get(j))
            if broken:
                return Transition("threaded", "loose", f"stripped: {', '.join(broken)} broke")
        return None

    def check_triggers(self, obs: Observation) -> Optional[Transition]:
        p = self.p
        if self.state == "threaded":
            if self.travel > p.thread_len_m:
                return Transition("threaded", "loose", f"turned out past the thread ({self.travel:.4g} m)")
            if not self.armed and self.travel > 2.0 * p.seat_travel_m:
                self.armed = True
            if self.armed and self.travel <= p.seat_travel_m:
                return Transition("threaded", "seated", f"turned in to the seat ({self.travel:.4g} m)")
        elif self.state == "loose":
            if not self.armed:
                if (self.lateral > p.release_pos_tol_m or self.travel > p.thread_len_m + p.release_pos_tol_m
                        or self.tilt > 2.0 * p.rot_tol_rad):
                    self.armed = True
                return None
            if (self.lateral <= p.pos_tol_m and self.tilt <= p.rot_tol_rad
                    and -p.pos_tol_m <= self.travel <= p.thread_len_m + p.entry_tol_m):
                return Transition("loose", "threaded",
                                  f"on the axis at the entry (travel {self.travel:.4g} m, off {self.lateral:.3g} m, "
                                  f"tilt {self.tilt:.3g} rad)")
        return None

    def _enter(self, tr: Transition, obs: Observation) -> Decision:
        d = super()._enter(tr, obs)
        if tr.to_state == "threaded":
            depth = self._engage_travel()
            self.armed = depth > 2.0 * self.p.seat_travel_m
            anchor = self.anchor_for("threaded", obs)
            if anchor is not None and self.p.carrier_joints:
                frames = dict(d.frames)
                for j in self.p.carrier_joints:
                    frames[j] = anchor
                d = Decision(disable=d.disable, enable=d.enable, frames=frames, transition=d.transition, note=d.note)
        else:
            self.armed = False
        return d

    def _engage_travel(self) -> float:
        p = self.p
        return max(0.0, min(self.travel, p.thread_len_m - p.seat_travel_m))

    def anchor_for(self, state: str, obs: Observation) -> Optional[Pose]:
        """Seated: the seat, turned as the screw is. Threaded: the screw put on the axis at its travel."""
        turned = q_normalize(q_mul(_axis_angle(self.axis, self.twist), self.seat[1]))
        ps = self.seat[0]
        if state == "seated":
            return (ps, turned)
        if state == "threaded":
            s = self._engage_travel()
            return ((ps[0] + s * self.axis[0], ps[1] + s * self.axis[1], ps[2] + s * self.axis[2]), turned)
        return obs.rel_pose

    def report(self) -> Dict[str, float]:
        return {"travel_m": self.travel, "lateral_m": self.lateral, "tilt_rad": self.tilt,
                "turns": self.turn / (2.0 * math.pi), "armed": float(self.armed)}


class _Point:
    __slots__ = ("joined", "armed", "closing", "zip", "zip_t0", "breaks", "closes", "error")

    def __init__(self, joined: bool):
        self.joined, self.armed = joined, False
        self.closing: Optional[Pose] = None
        self.zip, self.zip_t0 = 1.0, 0.0
        self.breaks = self.closes = 0
        self.error: Optional[Tuple[float, float]] = None


def _blend(a: Pose, b: Pose, t: float) -> Pose:
    """``a`` -> ``b`` by ``t`` in [0, 1]: positions linearly, rotations along the shorter arc (normalised lerp)."""
    qa, qb = a[1], b[1]
    if sum(x * y for x, y in zip(qa, qb)) < 0.0:
        qb = tuple(-v for v in qb)  # type: ignore[assignment]
    p = tuple(a[0][i] + t * (b[0][i] - a[0][i]) for i in range(3))
    q = q_normalize([qa[i] + t * (qb[i] - qa[i]) for i in range(4)])
    return (p, q)  # type: ignore[return-value]


class SealMechanism(Mechanism):
    """A bag's seal: ``closed`` / ``open``, held at ``params.points`` places across the mouth, each a snap.

    Each point is a pair of strips (bottom, top) and one joint between them, on while that point is closed:

    * closed -> open (that point): the simulator broke its joint (PhysX ``breakForce`` = the seal's break force
      per point) -- a pull on one end peels the mouth open point by point;
    * open -> closed (that point): its strips come back within ``triggers.close.pos_tol_m`` / ``rot_tol_rad``
      of the closed pose (``points[k].rel_pose``), once they have first got ``release_pos_tol_m`` apart since
      it opened. The joint is anchored where the strips are as it closes (nothing jumps: a joint anchored at
      the closed pose 3 mm away would yank them in and break again), then re-anchored a little nearer the
      closed pose every tick over ``params.zip_in_s``. A joint the simulator breaks within that window (a jolt as
      the hand lets go: PhysX breaks on the instantaneous joint force, and the strips weigh grams) is made again
      where the strips are, and the window starts over; past it a break opens the point.

    The seal is ``closed`` while every point is, else ``open``; a transition is reported when that changes
    (each point's opening and closing is in :meth:`report` and the transition's ``why``). Unlike the other
    machines, while ``open`` some points' joints may be on: those of the points still closed.
    """

    type_name = "seal"

    def __init__(self, desc: MechanismDescriptor):
        super().__init__(desc)
        if desc.seal is None:
            raise ValueError(f"mechanism {desc.name!r}: a seal descriptor without its params")
        self.p: SealParams = desc.seal
        closed = desc.initial_state == "closed"
        self.points = [_Point(closed) for _ in self.p.points]
        self.log: List[Tuple[float, int, str]] = []  # (time, point, "opened" | "closed")
        self.remade = 0  # joints PhysX broke while their point was zipping in, made again

    def pairs(self) -> Tuple[Tuple[str, str], ...]:
        return tuple(pt.bodies for pt in self.p.points)

    def step(self, obs: Observation) -> Decision:
        p = self.p
        if not self.started:
            self.started = True
            on = tuple(sorted(pt.joint for pt, s in zip(p.points, self.points)
                              if s.joined and obs.pairs.get(p.points.index(pt)) is not None))
            off = tuple(sorted(set(self.desc.joints()) - set(on)))
            self.enabled = frozenset(on)
            return Decision(disable=off, enable=on)
        disable: List[str] = []
        enable: List[str] = []
        frames: Dict[str, Pose] = {}
        frame_bodies: Dict[str, Tuple[str, str]] = {}
        changes: List[str] = []
        for k, (pt, s) in enumerate(zip(p.points, self.points)):
            rel = obs.pairs.get(k)
            if rel is None:
                if pt.joint in self.enabled:  # a strip is missing: its joint off until it is back
                    disable.append(pt.joint)
                continue
            s.error = pose_error(rel, pt.rel_pose)
            if s.joined:
                if obs.broken.get(pt.joint) and s.zip < 1.0:
                    # broken while zipping in: the strips' jolt as the hand lets go, not a pull; made again
                    disable.append(pt.joint)
                    enable.append(pt.joint)
                    frames[pt.joint], frame_bodies[pt.joint] = rel, pt.bodies
                    s.closing, s.zip_t0 = rel, obs.time
                    self.remade += 1
                    continue
                if obs.broken.get(pt.joint):
                    s.joined, s.armed = False, False
                    s.breaks += 1
                    disable.append(pt.joint)
                    self.log.append((obs.time, k, "opened"))
                    changes.append(f"point {k} peeled open (its joint broke)")
                    continue
                if pt.joint not in self.enabled:  # bodies came back
                    frames[pt.joint], frame_bodies[pt.joint] = rel, pt.bodies
                    enable.append(pt.joint)
                    continue
                if s.zip < 1.0 and s.closing is not None:
                    span = p.zip_in_s
                    s.zip = 1.0 if span <= 0.0 else min(1.0, (obs.time - s.zip_t0) / span)
                    frames[pt.joint], frame_bodies[pt.joint] = _blend(s.closing, pt.rel_pose, s.zip), pt.bodies
            else:
                dp, dr = s.error
                if not s.armed and dp > p.release_pos_tol_m:
                    s.armed = True
                elif s.armed and dp <= p.pos_tol_m and dr <= p.rot_tol_rad:
                    s.joined = True
                    s.closes += 1
                    s.closing, s.zip, s.zip_t0 = rel, (1.0 if p.zip_in_s <= 0.0 else 0.0), obs.time
                    frames[pt.joint], frame_bodies[pt.joint] = rel, pt.bodies
                    enable.append(pt.joint)
                    self.log.append((obs.time, k, "closed"))
                    changes.append(f"point {k} pressed closed (dp={dp:.4g} m, dr={dr:.4g} rad)")
        self.enabled = frozenset((set(self.enabled) - set(disable)) | set(enable))
        want = "closed" if all(s.joined for s in self.points) else "open"
        tr = None
        if want != self.state:
            tr = Transition(self.state, want, "; ".join(changes) or "points changed")
            self.state = want
        return Decision(disable=tuple(sorted(set(disable))), enable=tuple(sorted(set(enable))), frames=frames,
                        frame_bodies=frame_bodies, transition=tr, note="; ".join(changes))

    def report(self) -> Dict[str, float]:
        return {"points_closed": float(sum(s.joined for s in self.points)), "points": float(len(self.points))}


class StickMechanism(Mechanism):
    """A label or tape stuck on a body (``type: stick``): ``stuck`` / ``peeled``. Its bonds are attachments
    (``params.attachments``), which have no strength in PhysX; nothing breaks them, so the machine stays where
    it is put: :meth:`Controller.set_state` peels it (disables the attachments) or sticks it again."""

    type_name = "stick"

    def step(self, obs: Observation) -> Decision:
        self.started = True
        return Decision()


MACHINES: Dict[str, Type[Mechanism]] = {
    "join": JoinMechanism,
    "snap": SnapMechanism,
    "screw": ScrewMechanism,
    "seal": SealMechanism,
    "stick": StickMechanism,
    "plug": PlugMechanism,
    "button": DeviceMechanism,
    "switch": DeviceMechanism,
}


def make(desc: MechanismDescriptor) -> Mechanism:
    return MACHINES[desc.type](desc)


__all__: List[str] = [
    "Observation", "Transition", "Decision", "Mechanism", "JoinMechanism", "SnapMechanism",
    "ScrewMechanism", "SealMechanism", "StickMechanism", "PlugMechanism", "DeviceMechanism", "MACHINES", "make",
    "screw_coordinates", "twist_angle",
]
