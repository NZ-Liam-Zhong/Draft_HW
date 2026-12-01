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

from .descriptor import MechanismDescriptor, ScrewParams, SnapTrigger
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

    @property
    def reanchor(self) -> bool:
        return bool(self.frames)

    @property
    def empty(self) -> bool:
        return not (self.disable or self.enable or self.frames or self.transition)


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


class SealMechanism(Mechanism):
    """closed / open (not yet). Planned fit: like a snap with a pressure/force break and a pose trigger."""

    type_name = "seal"

    def __init__(self, desc: MechanismDescriptor):
        raise NotImplementedError("rss-mechanism/1 type 'seal' is not implemented yet")


MACHINES: Dict[str, Type[Mechanism]] = {
    "join": JoinMechanism,
    "snap": SnapMechanism,
    "screw": ScrewMechanism,
    "seal": SealMechanism,
}


def make(desc: MechanismDescriptor) -> Mechanism:
    return MACHINES[desc.type](desc)


__all__: List[str] = [
    "Observation", "Transition", "Decision", "Mechanism", "JoinMechanism", "SnapMechanism",
    "ScrewMechanism", "SealMechanism", "MACHINES", "make", "screw_coordinates",
]
