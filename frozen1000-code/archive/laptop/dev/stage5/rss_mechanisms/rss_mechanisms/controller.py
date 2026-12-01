"""Runs every mechanism of a scene against one simulator adapter, once per control tick."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, Iterable, List, Optional

from . import descriptor as _desc
from .descriptor import MechanismDescriptor
from .machine import Decision, Mechanism, Observation, SealMechanism, StickMechanism, Transition, make
from .poses import is_finite, relative


@dataclass(frozen=True)
class Event:
    time: float
    mechanism: str
    from_state: str
    to_state: str
    why: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class Controller:
    """``ctl = Controller(descriptors, adapter)``; each control tick (after the physics step): ``ctl.step()``.

    ``on_event`` (optional) is called with each :class:`Event` as it happens.
    """

    def __init__(self, descriptors: Iterable[Any], adapter: Any,
                 on_event: Optional[Callable[[Event], None]] = None):
        descs = [d if isinstance(d, MechanismDescriptor) else _desc.parse(d) for d in descriptors]
        descs = _desc.parse_all([d.raw for d in descs]) if descs else []
        self.adapter = adapter
        self.machines: Dict[str, Mechanism] = {d.name: make(d) for d in descs}
        self.events: List[Event] = []
        self.on_event = on_event
        self.ticks = 0

    @classmethod
    def from_stage(cls, stage: Any, adapter: Any, **kw: Any) -> "Controller":
        return cls(_desc.load_from_stage(stage), adapter, **kw)

    @classmethod
    def from_manifest(cls, path: Any, adapter: Any, **kw: Any) -> "Controller":
        return cls(_desc.load_from_manifest(path), adapter, **kw)

    # --- queries ---------------------------------------------------------------------------------------------
    def state(self, name: str) -> str:
        return self.machines[name].state

    def states(self) -> Dict[str, str]:
        return {n: m.state for n, m in self.machines.items()}

    def enabled_joints(self, name: str) -> List[str]:
        return sorted(self.machines[name].enabled)

    def event_log(self) -> List[Dict[str, Any]]:
        return [e.to_dict() for e in self.events]

    # --- the tick --------------------------------------------------------------------------------------------
    def observe(self, m: Mechanism) -> Observation:
        a, b = m.desc.bodies
        pa, pb = self.adapter.body_pose(a), self.adapter.body_pose(b)
        rel = relative(pa, pb) if (pa is not None and pb is not None) else None
        if rel is not None and not is_finite(rel):
            rel = None  # a body that blew up counts as missing: never anchor a joint to NaNs
        broken = {j: bool(self.adapter.joint_broken(j)) for j in sorted(m.enabled)}
        pairs = {}
        for k, (pa_path, pb_path) in enumerate(m.pairs()):
            qa, qb = self.adapter.body_pose(pa_path), self.adapter.body_pose(pb_path)
            r = relative(qa, qb) if (qa is not None and qb is not None) else None
            pairs[k] = r if (r is not None and is_finite(r)) else None
        return Observation(rel_pose=rel, broken=broken, time=self.adapter.now(), pairs=pairs)

    def step(self) -> List[Event]:
        """One control tick for every mechanism. Returns the transitions that happened in this tick."""
        new: List[Event] = []
        begin = getattr(self.adapter, "begin_tick", None)
        if begin is not None:
            begin()
        for name, m in self.machines.items():
            obs = self.observe(m)
            d = m.step(obs)
            self.apply(m, d)
            if d.transition is not None:
                ev = Event(obs.time, name, d.transition.from_state, d.transition.to_state, d.transition.why)
                self.events.append(ev)
                new.append(ev)
                if self.on_event is not None:
                    self.on_event(ev)
        self.ticks += 1
        return new

    def set_state(self, name: str, state: str) -> Optional[Event]:
        """Put one mechanism in ``state`` now (an evaluation script's reset, or a scripted peel).

        A join, snap, plug or screw: that state's joints on (anchored where the bodies are), every other off. A
        seal: every point closed or every point open. A stick: its attachments on (``stuck``) or off (``peeled``),
        through the adapter's ``set_attachment_enabled``. A button: its state only (its cap springs back as it
        does); a switch: its state, and its drive's target that stop's (it swings there). Returns the event, or
        None when it already was.
        """
        m = self.machines[name]
        if state not in m.desc.states:
            raise ValueError(f"mechanism {name!r} is {' or '.join(m.desc.states)}, not {state!r}")
        if state == m.state:
            return None
        obs = self.observe(m)
        before = m.state
        if isinstance(m, SealMechanism):
            for k, s in enumerate(m.points):
                s.joined = state == "closed"
                s.armed = False
                s.closing, s.zip = None, 1.0
            on = [pt.joint for k, pt in enumerate(m.p.points) if state == "closed" and obs.pairs.get(k) is not None]
            d = Decision(disable=tuple(sorted(set(m.desc.joints()) - set(on))), enable=tuple(sorted(on)),
                         frames={pt.joint: obs.pairs[k] for k, pt in enumerate(m.p.points) if pt.joint in on},
                         frame_bodies={pt.joint: pt.bodies for pt in m.p.points})
            m.enabled = frozenset(on)
            m.state = state
        elif isinstance(m, StickMechanism):
            setter = getattr(self.adapter, "set_attachment_enabled", None)
            if setter is None:
                raise TypeError("this adapter cannot switch attachments (set_attachment_enabled)")
            for att in m.desc.params.get("attachments", []):
                setter(att, state == "stuck")
            d = Decision()
            m.state = state
        else:
            m.started = True
            d = m._enter(Transition(before, state, "set_state"), obs)
        self.apply(m, d)
        ev = Event(obs.time, name, before, state, "set_state")
        self.events.append(ev)
        if self.on_event is not None:
            self.on_event(ev)
        return ev

    def apply(self, m: Mechanism, d: Decision) -> None:
        ad = self.adapter
        for j in d.disable:
            ad.set_joint_enabled(j, False)
        for j, rel in d.frames.items():
            ad.set_joint_frames(j, rel, d.frame_bodies.get(j, m.desc.bodies))
        for j in d.enable:
            ad.set_joint_enabled(j, True)
        if d.targets:
            setter = getattr(ad, "set_drive_target", None)
            if setter is None:
                raise TypeError("this adapter cannot set a joint's drive target (set_drive_target)")
            for j, value in d.targets.items():
                setter(j, value)
