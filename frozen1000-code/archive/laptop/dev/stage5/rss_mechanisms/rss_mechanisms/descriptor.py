"""Parse and validate rss-mechanism/1 descriptors (see MECHANISM_SCHEMA.md).

``parse(obj)`` takes the JSON (a dict or a JSON string) and returns a :class:`MechanismDescriptor` or raises
:class:`DescriptorError` naming the mechanism and the offending field. Unknown keys are tolerated (forward
compatible); unknown ``schema`` versions and types are not.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

from .poses import Pose, q_normalize

SCHEMA = "rss-mechanism/1"
TYPES = ("join", "snap", "screw", "seal", "stick", "plug", "button", "switch")
USD_CUSTOM_DATA_KEY = "rss:mechanism"
USD_MECHANISMS_ROOT = "/root/Mechanisms"


class DescriptorError(ValueError):
    """A descriptor that does not follow rss-mechanism/1."""


@dataclass(frozen=True)
class StateSpec:
    name: str
    joints: Tuple[str, ...] = ()


@dataclass(frozen=True)
class BreakSpec:
    from_state: str
    to_state: str
    force: Optional[float] = None  # N; None = unbreakable in force
    torque: Optional[float] = None  # N*m; None = unbreakable in torque


@dataclass(frozen=True)
class SnapTrigger:
    from_state: str
    to_state: str
    pos_tol_m: float
    rot_tol_rad: float
    release_pos_tol_m: float


@dataclass(frozen=True)
class ScrewParams:
    """A screw's helix and triggers (``type: screw``). Travel is measured from the seat, out along ``axis``."""

    axis: Tuple[float, float, float]  # unit, in body a's (the hole's) frame, pointing out of the hole
    pitch_m: float
    thread_len_m: float
    seat_travel_m: float  # triggers.seat.travel_m: turned in to within this of the seat, it seats
    pos_tol_m: float  # triggers.thread: how close to the axis a loose screw engages
    rot_tol_rad: float
    entry_tol_m: float  # how far past the thread entry it may still engage
    release_pos_tol_m: float  # how far it must first get from the entry/axis after coming free
    carrier_joints: Tuple[str, ...] = ()  # params.carrier.joints: re-anchored where they are on engaging


@dataclass(frozen=True)
class SealPoint:
    """One place a seal holds across the mouth: a bottom and a top strip, the joint between them, closed pose."""

    bodies: Tuple[str, str]  # (bottom strip, top strip)
    joint: str
    rel_pose: Pose  # the top strip in the bottom one's frame, closed


@dataclass(frozen=True)
class SealParams:
    """A seal's points and its re-close trigger (``type: seal``)."""

    points: Tuple[SealPoint, ...]
    pos_tol_m: float
    rot_tol_rad: float
    release_pos_tol_m: float
    zip_in_s: float = 0.2  # a point just closed is drawn from where it was pressed to closed over this long


@dataclass(frozen=True)
class DeviceParams:
    """A button's or a switch's joint and how its state is read off it (``type: button | switch``).

    The coordinate is read off the two bodies' poses: a button's depth is how far body b has moved along
    ``axis`` (the push, in a's frame) from ``rel_pose`` (at rest); a switch's angle its turn about ``axis``
    (right-handed off -> on, in a's frame) from ``rel_pose`` (as built, at its initial state's stop).
    """

    axis: Tuple[float, float, float]
    joint: Tuple[str, ...]  # params.joint: its prismatic / revolute joint (on in every state)
    rest: str  # a button's first state (released / off), a switch's "off"
    pushed: str  # a button's second state (pressed / on), a switch's "on"
    latch: bool = False  # a button: toggles on each press
    trigger_m: float = 0.0  # a button: the depth that registers a press
    release_m: float = 0.0  # a button: the depth above which a press lets go
    off_rad: float = 0.0  # a switch: the angle of its off stop (0 = as built)
    on_rad: float = 0.0
    hysteresis_rad: float = 0.0
    targets: Tuple[Optional[float], Optional[float]] = (None, None)
    """A switch in a simulator with no over-centre spring (PhysX): its joint's drive target [rad] while off and
    while on (``params.isaac.target_off_rad`` / ``target_on_rad``), set by the controller as it flips."""


@dataclass(frozen=True)
class MechanismDescriptor:
    name: str
    type: str
    bodies: Tuple[str, str]
    initial_state: str
    states: Dict[str, StateSpec]
    break_: Optional[BreakSpec] = None
    triggers: Dict[str, Any] = field(default_factory=dict)  # parsed trigger objects, e.g. {"snap": SnapTrigger}
    params: Dict[str, Any] = field(default_factory=dict)  # raw params as in the JSON
    rel_pose: Optional[Pose] = None  # params.rel_pose parsed: body b in body a's frame (the mated pose)
    raw: Dict[str, Any] = field(default_factory=dict, compare=False, repr=False)
    screw: Optional[ScrewParams] = None  # type screw: the helix and its triggers
    seal: Optional[SealParams] = None  # type seal: its points and the re-close trigger
    device: Optional[DeviceParams] = None  # type button / switch: its joint and how it is read

    def joints(self, state: Optional[str] = None) -> Tuple[str, ...]:
        """Joints of one state, or of every state."""
        if state is not None:
            return self.states[state].joints
        return tuple(j for s in self.states.values() for j in s.joints)

    def to_json(self) -> Dict[str, Any]:
        return dict(self.raw)


def _err(name: str, msg: str) -> DescriptorError:
    return DescriptorError(f"mechanism {name!r}: {msg}")


def _num(name: str, where: str, v: Any, *, allow_none: bool = False, positive: bool = True) -> Optional[float]:
    if v is None:
        if allow_none:
            return None
        raise _err(name, f"{where} is required")
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise _err(name, f"{where} must be a number, got {v!r}")
    f = float(v)
    if not math.isfinite(f) or (positive and f <= 0.0):
        raise _err(name, f"{where} must be a finite{' positive' if positive else ''} number, got {v!r}")
    return f


def _parse_pose(name: str, where: str, v: Any) -> Pose:
    if not isinstance(v, Mapping) or "p" not in v or "q" not in v:
        raise _err(name, f"{where} must be {{\"p\": [x,y,z], \"q\": [x,y,z,w]}}, got {v!r}")
    p, q = v["p"], v["q"]
    if not (isinstance(p, (list, tuple)) and len(p) == 3 and isinstance(q, (list, tuple)) and len(q) == 4):
        raise _err(name, f"{where}: p needs 3 numbers and q 4 (x,y,z,w), got p={p!r} q={q!r}")
    try:
        pv = tuple(float(_num(name, f"{where}.p", x, positive=False)) for x in p)  # type: ignore[arg-type]
        qv = q_normalize([float(_num(name, f"{where}.q", x, positive=False)) for x in q])  # type: ignore[arg-type]
    except ValueError as exc:
        raise _err(name, f"{where}: {exc}") from None
    return (pv, qv)  # type: ignore[return-value]


def parse(obj: Any) -> MechanismDescriptor:
    """Parse one descriptor (dict or JSON string)."""
    if isinstance(obj, (str, bytes)):
        try:
            obj = json.loads(obj)
        except json.JSONDecodeError as exc:
            raise DescriptorError(f"descriptor is not valid JSON: {exc}") from None
    if not isinstance(obj, Mapping):
        raise DescriptorError(f"descriptor must be a JSON object, got {type(obj).__name__}")
    name = obj.get("name")
    if not isinstance(name, str) or not name:
        raise DescriptorError(f"descriptor needs a non-empty string 'name', got {name!r}")
    if obj.get("schema") != SCHEMA:
        raise _err(name, f"schema must be {SCHEMA!r}, got {obj.get('schema')!r}")
    mtype = obj.get("type")
    if mtype not in TYPES:
        raise _err(name, f"type must be one of {TYPES}, got {mtype!r}")

    bodies = obj.get("bodies")
    if (not isinstance(bodies, (list, tuple)) or len(bodies) != 2
            or not all(isinstance(b, str) and b for b in bodies)):
        raise _err(name, f"bodies must be two non-empty prim paths, got {bodies!r}")
    if bodies[0] == bodies[1]:
        raise _err(name, f"bodies must differ, both are {bodies[0]!r}")

    raw_states = obj.get("states")
    if not isinstance(raw_states, Mapping) or not raw_states:
        raise _err(name, "states must be a non-empty object {state: {\"joints\": [...]}}")
    states: Dict[str, StateSpec] = {}
    owner: Dict[str, str] = {}
    for sname, sval in raw_states.items():
        if not isinstance(sname, str) or not sname:
            raise _err(name, f"state names must be non-empty strings, got {sname!r}")
        if not isinstance(sval, Mapping):
            raise _err(name, f"states.{sname} must be an object with 'joints', got {sval!r}")
        joints = sval.get("joints", [])
        if not isinstance(joints, (list, tuple)) or not all(isinstance(j, str) and j for j in joints):
            raise _err(name, f"states.{sname}.joints must be a list of joint prim paths, got {joints!r}")
        for j in joints:
            if j in owner:
                raise _err(name, f"joint {j!r} is listed in states {owner[j]!r} and {sname!r}; a joint belongs to one state")
            owner[j] = sname
        states[sname] = StateSpec(sname, tuple(joints))

    initial = obj.get("initial_state")
    if initial not in states:
        raise _err(name, f"initial_state {initial!r} is not one of the states {sorted(states)}")

    def _state_ref(where: str, v: Any) -> str:
        if v not in states:
            raise _err(name, f"{where} {v!r} is not one of the states {sorted(states)}")
        return v

    brk = None
    raw_break = obj.get("break")
    if raw_break is not None:
        if not isinstance(raw_break, Mapping):
            raise _err(name, f"break must be an object or null, got {raw_break!r}")
        brk = BreakSpec(
            from_state=_state_ref("break.from_state", raw_break.get("from_state")),
            to_state=_state_ref("break.to_state", raw_break.get("to_state")),
            force=_num(name, "break.force", raw_break.get("force"), allow_none=True),
            torque=_num(name, "break.torque", raw_break.get("torque"), allow_none=True),
        )
        if brk.from_state == brk.to_state:
            raise _err(name, "break.from_state and break.to_state must differ")
        if not states[brk.from_state].joints and mtype != "stick":  # a stick's bonds are attachments, not joints
            raise _err(name, f"break.from_state {brk.from_state!r} has no joints, nothing can break")

    params = obj.get("params", {})
    if params is None:
        params = {}
    if not isinstance(params, Mapping):
        raise _err(name, f"params must be an object, got {params!r}")
    rel_pose = _parse_pose(name, "params.rel_pose", params["rel_pose"]) if "rel_pose" in params else None

    raw_triggers = obj.get("triggers") or {}
    if not isinstance(raw_triggers, Mapping):
        raise _err(name, f"triggers must be an object, got {raw_triggers!r}")
    triggers: Dict[str, Any] = {}
    for tname, tval in raw_triggers.items():
        if not isinstance(tval, Mapping):
            raise _err(name, f"triggers.{tname} must be an object, got {tval!r}")
        if tname in ("snap", "plug"):
            pos_tol = _num(name, f"triggers.{tname}.pos_tol_m", tval.get("pos_tol_m"))
            rot_tol = _num(name, f"triggers.{tname}.rot_tol_rad", tval.get("rot_tol_rad"))
            release = _num(name, f"triggers.{tname}.release_pos_tol_m", tval.get("release_pos_tol_m"), allow_none=True)
            release = 2.0 * pos_tol if release is None else release  # type: ignore[operator]
            if release < pos_tol:  # type: ignore[operator]
                raise _err(name, f"triggers.{tname}.release_pos_tol_m ({release}) must be >= pos_tol_m ({pos_tol})")
            triggers[tname] = SnapTrigger(
                from_state=_state_ref(f"triggers.{tname}.from_state", tval.get("from_state")),
                to_state=_state_ref(f"triggers.{tname}.to_state", tval.get("to_state")),
                pos_tol_m=pos_tol, rot_tol_rad=rot_tol, release_pos_tol_m=release,  # type: ignore[arg-type]
            )
        else:
            triggers[tname] = dict(tval)  # kept raw for later types (screw/seal)

    # Type-specific rules.
    if mtype == "join":
        if "snap" in triggers:
            raise _err(name, "a join cannot re-form: it must not have a 'snap' trigger (use type 'snap')")
    elif mtype in ("snap", "plug"):
        if mtype not in triggers:
            raise _err(name, f"a {mtype} needs triggers.{mtype} {{from_state, to_state, pos_tol_m, rot_tol_rad, "
                             "release_pos_tol_m}")
        if rel_pose is None:
            raise _err(name, f"a {mtype} needs params.rel_pose (the mated pose, body b in body a's frame)")
        t = triggers[mtype]
        if t.from_state == t.to_state:
            raise _err(name, f"triggers.{mtype}.from_state and to_state must differ")
        if not states[t.to_state].joints:
            raise _err(name, f"triggers.{mtype}.to_state {t.to_state!r} has no joints to enable")
        if mtype == "plug" and params.get("insert_axis") is not None:
            _axis(name, "params.insert_axis", params.get("insert_axis"))

    screw = None
    if mtype == "screw":
        screw = _parse_screw(name, states, brk, triggers, params, rel_pose)
    seal = None
    if mtype == "seal":
        seal = _parse_seal(name, states, brk, triggers, params)
    device = None
    if mtype in ("button", "switch"):
        device = _parse_device(name, mtype, states, brk, triggers, params, rel_pose)
    if mtype == "stick":
        if set(states) != set(STICK_STATES):
            raise _err(name, f"a stick's states are {STICK_STATES}, got {sorted(states)}")
        atts = params.get("attachments", [])
        if not isinstance(atts, (list, tuple)) or not all(isinstance(x, str) and x for x in atts):
            raise _err(name, f"params.attachments must be a list of attachment prim paths, got {atts!r}")

    return MechanismDescriptor(
        name=name, type=mtype, bodies=(bodies[0], bodies[1]), initial_state=initial, states=states,
        break_=brk, triggers=triggers, params=dict(params), rel_pose=rel_pose, raw=dict(obj), screw=screw,
        seal=seal, device=device,
    )


def _axis(name: str, where: str, v: Any) -> Tuple[float, float, float]:
    if not (isinstance(v, (list, tuple)) and len(v) == 3):
        raise _err(name, f"{where} must be 3 numbers, got {v!r}")
    av = [float(_num(name, where, x, positive=False)) for x in v]  # type: ignore[arg-type]
    n = math.sqrt(sum(x * x for x in av))
    if n < 1e-9:
        raise _err(name, f"{where} must not be zero")
    return (av[0] / n, av[1] / n, av[2] / n)


def _parse_device(name: str, mtype: str, states: Dict[str, StateSpec], brk: Optional[BreakSpec],
                  triggers: Dict[str, Any], params: Mapping[str, Any], rel_pose: Optional[Pose]) -> DeviceParams:
    """A button's or a switch's: two states with no joints of their own, no break, the joint in params.joint."""
    if len(states) != 2:
        raise _err(name, f"a {mtype} has two states, got {sorted(states)}")
    if any(s.joints for s in states.values()):
        raise _err(name, f"a {mtype}'s states list no joints (its joint is on in both: params.joint)")
    if brk is not None:
        raise _err(name, f"a {mtype} does not break")
    if rel_pose is None:
        raise _err(name, f"a {mtype} needs params.rel_pose (body b at rest in body a's frame)")
    joint = params.get("joint", [])
    if not isinstance(joint, (list, tuple)) or not all(isinstance(j, str) and j for j in joint):
        raise _err(name, f"params.joint must be a list of joint paths, got {joint!r}")
    axis = _axis(name, "params.axis", params.get("axis"))
    if mtype == "switch":
        if set(states) != {"off", "on"}:
            raise _err(name, f"a switch's states are off and on, got {sorted(states)}")
        t = triggers.get("flip")
        if not isinstance(t, Mapping):
            raise _err(name, "a switch needs triggers.flip {from_state, to_state, centre_rad, hysteresis_rad}")
        off = float(_num(name, "params.off_rad", params.get("off_rad"), positive=False))  # type: ignore[arg-type]
        on = float(_num(name, "params.on_rad", params.get("on_rad"), positive=False))  # type: ignore[arg-type]
        if not on > off:
            raise _err(name, f"params.on_rad ({on}) must be past params.off_rad ({off}) about the axis")
        isaac = params.get("isaac") or {}
        targets = (isaac.get("target_off_rad"), isaac.get("target_on_rad")) if isinstance(isaac, Mapping) else (None, None)
        return DeviceParams(
            axis=axis, joint=tuple(joint), rest="off", pushed="on", off_rad=off, on_rad=on,
            hysteresis_rad=float(_num(name, "triggers.flip.hysteresis_rad", t.get("hysteresis_rad", 0.0), positive=False)),  # type: ignore[arg-type]
            targets=tuple(None if v is None else float(v) for v in targets),  # type: ignore[arg-type]
        )
    latch = bool(params.get("latch", False))
    keys = ("toggle",) if latch else ("press", "release")
    for key in keys:
        if not isinstance(triggers.get(key), Mapping):
            raise _err(name, f"a {'latching' if latch else 'momentary'} button needs triggers.{key}")
    if latch:
        t = triggers["toggle"]
        rest, pushed = t.get("from_state"), t.get("to_state")
        trigger, release = t.get("depth_m"), t.get("rearm_depth_m")
    else:
        rest, pushed = triggers["press"].get("from_state"), triggers["press"].get("to_state")
        if (triggers["release"].get("from_state"), triggers["release"].get("to_state")) != (pushed, rest):
            raise _err(name, "triggers.release goes the other way from triggers.press")
        trigger, release = triggers["press"].get("depth_m"), triggers["release"].get("depth_m")
    if {rest, pushed} != set(states) or rest == pushed:
        raise _err(name, f"a button's triggers go between its two states {sorted(states)}, got {rest!r} -> {pushed!r}")
    trigger_m = float(_num(name, "the trigger depth_m", trigger))  # type: ignore[arg-type]
    release_m = float(_num(name, "the release depth_m", release, positive=False))  # type: ignore[arg-type]
    if not release_m < trigger_m:
        raise _err(name, f"the release depth ({release_m}) must be under the trigger depth ({trigger_m})")
    return DeviceParams(axis=axis, joint=tuple(joint), rest=rest, pushed=pushed, latch=latch, trigger_m=trigger_m,
                        release_m=release_m)


SEAL_STATES = ("closed", "open")
STICK_STATES = ("stuck", "peeled")


def _parse_seal(name: str, states: Dict[str, StateSpec], brk: Optional[BreakSpec], triggers: Dict[str, Any],
                params: Mapping[str, Any]) -> SealParams:
    if set(states) != set(SEAL_STATES):
        raise _err(name, f"a seal's states are {SEAL_STATES}, got {sorted(states)}")
    if states["open"].joints:
        raise _err(name, "a seal's open state has no joints (a point's joint is on while that point is closed)")
    if brk is not None and (brk.from_state, brk.to_state) != ("closed", "open"):
        raise _err(name, "a seal's break goes closed -> open")
    raw_points = params.get("points")
    if not isinstance(raw_points, (list, tuple)) or not raw_points:
        raise _err(name, "a seal needs params.points: [{bodies, joint, rel_pose}, ...]")
    points = []
    closed = set(states["closed"].joints)
    for k, rp in enumerate(raw_points):
        if not isinstance(rp, Mapping):
            raise _err(name, f"params.points[{k}] must be an object, got {rp!r}")
        b = rp.get("bodies")
        if not (isinstance(b, (list, tuple)) and len(b) == 2 and all(isinstance(x, str) and x for x in b)) or b[0] == b[1]:
            raise _err(name, f"params.points[{k}].bodies must be two different prim paths, got {b!r}")
        j = rp.get("joint")
        if j not in closed:
            raise _err(name, f"params.points[{k}].joint {j!r} is not one of the closed state's joints")
        points.append(SealPoint(bodies=(b[0], b[1]), joint=j,
                                rel_pose=_parse_pose(name, f"params.points[{k}].rel_pose", rp.get("rel_pose"))))
    if {p.joint for p in points} != closed:
        raise _err(name, "every closed-state joint must be one point's joint, and every point's joint closed's")
    t = triggers.get("close")
    if not isinstance(t, Mapping):
        raise _err(name, "a seal needs triggers.close {from_state, to_state, pos_tol_m, rot_tol_rad, release_pos_tol_m}")
    if (t.get("from_state"), t.get("to_state")) != ("open", "closed"):
        raise _err(name, "triggers.close goes open -> closed")
    pos_tol = float(_num(name, "triggers.close.pos_tol_m", t.get("pos_tol_m")))  # type: ignore[arg-type]
    release = _num(name, "triggers.close.release_pos_tol_m", t.get("release_pos_tol_m"), allow_none=True)
    release = 2.0 * pos_tol if release is None else float(release)
    if release < pos_tol:
        raise _err(name, f"triggers.close.release_pos_tol_m ({release}) must be >= pos_tol_m ({pos_tol})")
    zip_in = params.get("zip_in_s", 0.2)
    zip_in = 0.0 if zip_in is None else float(_num(name, "params.zip_in_s", zip_in, positive=False))  # type: ignore[arg-type]
    return SealParams(
        points=tuple(points),
        pos_tol_m=pos_tol,
        rot_tol_rad=float(_num(name, "triggers.close.rot_tol_rad", t.get("rot_tol_rad"))),  # type: ignore[arg-type]
        release_pos_tol_m=release,
        zip_in_s=max(0.0, zip_in),
    )


SCREW_STATES = ("seated", "threaded", "loose")


def _parse_screw(name: str, states: Dict[str, StateSpec], brk: Optional[BreakSpec], triggers: Dict[str, Any],
                 params: Mapping[str, Any], rel_pose: Optional[Pose]) -> ScrewParams:
    if set(states) != set(SCREW_STATES):
        raise _err(name, f"a screw's states are {SCREW_STATES}, got {sorted(states)}")
    if rel_pose is None:
        raise _err(name, "a screw needs params.rel_pose (its seated pose, body b in body a's frame)")
    if not states["seated"].joints or not states["threaded"].joints:
        raise _err(name, "a screw needs joints in its seated and threaded states")
    if brk is not None and (brk.from_state, brk.to_state) != ("seated", "threaded"):
        raise _err(name, "a screw's break goes seated -> threaded (the crack)")
    axis = params.get("axis")
    if not (isinstance(axis, (list, tuple)) and len(axis) == 3):
        raise _err(name, f"params.axis must be 3 numbers, got {axis!r}")
    av = [float(_num(name, "params.axis", x, positive=False)) for x in axis]  # type: ignore[arg-type]
    n = math.sqrt(sum(v * v for v in av))
    if n < 1e-9:
        raise _err(name, "params.axis must not be zero")
    for key in ("thread", "seat", "unthread"):
        if not isinstance(triggers.get(key), Mapping):
            raise _err(name, f"a screw needs triggers.{key}")
    t, seat = triggers["thread"], triggers["seat"]
    for key, want in (("thread", ("loose", "threaded")), ("seat", ("threaded", "seated")), ("unthread", ("threaded", "loose"))):
        got = (triggers[key].get("from_state"), triggers[key].get("to_state"))
        if got != want:
            raise _err(name, f"triggers.{key} goes {want[0]} -> {want[1]}, got {got}")
    pos_tol = float(_num(name, "triggers.thread.pos_tol_m", t.get("pos_tol_m")))  # type: ignore[arg-type]
    release = _num(name, "triggers.thread.release_pos_tol_m", t.get("release_pos_tol_m"), allow_none=True)
    carrier = params.get("carrier") or {}
    joints = carrier.get("joints", []) if isinstance(carrier, Mapping) else []
    if not isinstance(joints, (list, tuple)) or not all(isinstance(j, str) and j for j in joints):
        raise _err(name, f"params.carrier.joints must be a list of joint paths, got {joints!r}")
    return ScrewParams(
        axis=(av[0] / n, av[1] / n, av[2] / n),
        pitch_m=float(_num(name, "params.pitch_m", params.get("pitch_m"))),  # type: ignore[arg-type]
        thread_len_m=float(_num(name, "params.thread_len_m", params.get("thread_len_m"))),  # type: ignore[arg-type]
        seat_travel_m=float(_num(name, "triggers.seat.travel_m", seat.get("travel_m"))),  # type: ignore[arg-type]
        pos_tol_m=pos_tol,
        rot_tol_rad=float(_num(name, "triggers.thread.rot_tol_rad", t.get("rot_tol_rad"))),  # type: ignore[arg-type]
        entry_tol_m=float(_num(name, "triggers.thread.entry_tol_m", t.get("entry_tol_m", pos_tol))),  # type: ignore[arg-type]
        release_pos_tol_m=2.0 * pos_tol if release is None else float(release),
        carrier_joints=tuple(joints),
    )


def parse_all(objs: List[Any]) -> List[MechanismDescriptor]:
    out = [parse(o) for o in objs]
    seen: Dict[str, int] = {}
    for d in out:
        if d.name in seen:
            raise DescriptorError(f"two mechanisms are named {d.name!r}")
        seen[d.name] = 1
    joints: Dict[str, str] = {}
    for d in out:
        for j in d.joints():
            if j in joints:
                raise DescriptorError(f"joint {j!r} is used by mechanisms {joints[j]!r} and {d.name!r}")
            joints[j] = d.name
    return out


def load_from_manifest(path: Any) -> List[MechanismDescriptor]:
    """Descriptors from an export's ``manifest.json`` (the file or its directory). No ``mechanisms`` key = []."""
    p = Path(path)
    if p.is_dir():
        p = p / "manifest.json"
    manifest = json.loads(p.read_text())
    mechs = manifest.get("mechanisms") or []
    if not isinstance(mechs, list):
        raise DescriptorError(f"{p}: 'mechanisms' must be a list")
    return parse_all(mechs)


def load_from_stage(stage: Any) -> List[MechanismDescriptor]:
    """Descriptors from a USD stage: every prim with customData ``rss:mechanism`` (normally the Scopes under
    ``/root/Mechanisms``). Needs ``pxr`` only through the stage object passed in."""
    found = []
    root = stage.GetPrimAtPath(USD_MECHANISMS_ROOT)
    prims = list(root.GetChildren()) if root and root.IsValid() else []
    if not prims:  # not at the conventional place: search the whole stage
        prims = [p for p in stage.Traverse() if p.GetCustomDataByKey(USD_CUSTOM_DATA_KEY) is not None]
    for prim in prims:
        data = prim.GetCustomDataByKey(USD_CUSTOM_DATA_KEY)
        if data is None:
            continue
        try:
            found.append(parse(data if isinstance(data, (str, bytes)) else dict(data)))
        except DescriptorError as exc:
            raise DescriptorError(f"{prim.GetPath()}: {exc}") from None
    return parse_all([d.raw for d in found])
