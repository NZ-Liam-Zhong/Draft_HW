"""Isaac Level 2 harness as graph-as-policy (KeplerC/graph-as-policy, pinned rev 09e45f8) tools.

Runs INSIDE a level2.py routine (routine_gap.py): every tool drives the floating grippers through the harness API
(g.move_to / open / close / press, world.* read-only queries), planner_lib.py (grasp sampling, pick-and-place) and
primitives.py (screws, snaps, hinges, slides, presses). Nothing here can set an object pose: objects move only by
gripper contact, and level2.py's guards (palm contact, finger force, closing speed) stay on.

The connector is the duck-typed object gap.execute wants: ``.tool_registry`` (a gap_core ToolRegistry). No
``get_observation`` (no 10 Hz poller: this graph reads privileged state on demand).

Failure model. A tool that fails raises ``OpFailure(label, detail)``; label is one of
    grasp      no collision-free / stroke-fitting grasp, or the jaws closed on nothing
    path       no collision-free path / target pose (incl. no target derivable from the check)
    primitive  a mechanism primitive did not engage (no_engage, stalled, needs_tool), bag routine failed to insert
    physics    the action ran but the world did not follow (slipped, attached by a joint, check not met)
    guard      a harness guard fired (palm contact, finger force, closing speed): TERMINAL, the run is invalid
    graph      the graph called a tool wrongly (unknown object/mechanism, bad argument)
Inside a subgraph the raise routes to its ``on_error`` exit (the retry edge). A guard violation is terminal
(``terminal = True``, see gap_core.errors.is_terminal): the run can no longer be valid, so no retry is attempted.
Every call is logged (node id, tool, args, ok, label, detail, sim time) in ``connector.nodes``.

Tools must run on the thread that steps PhysX. gap's executor runs a super-step with a single ready node inline on
the calling thread; graph_check.py refuses fan-out (two ready nodes at once), and the wrapper refuses a call from
any other thread.
"""
import functools
import inspect
import json
import math
import os
import sys
import threading

_GAP = os.environ.get("GAP_SRC", os.path.expanduser("~/rss/gap_src/graph-as-policy"))
for _p in (_GAP, _GAP + "/gap-core/src"):
    if _p not in sys.path:
        sys.path.append(_p)
from typing import Any, Optional, TypedDict

LABELS = ("grasp", "path", "primitive", "physics", "guard", "graph")


class OpFailure(RuntimeError):
    def __init__(self, label, detail):
        assert label in LABELS, label
        self.label, self.detail = label, str(detail)[:600]
        super().__init__(f"[{label}] {self.detail}")


class GuardViolation(OpFailure):
    terminal = True  # gap_core.errors.is_terminal: re-raised, not routed to on_error

    def __init__(self, detail):
        super().__init__("guard", detail)


# ----------------------------------------------------------------------------------------------- output types
class Pose(TypedDict):
    position: list
    quat: list


class Geometry(TypedDict):
    lo: list
    hi: list
    extent: list
    mass: float
    dynamic: bool
    position: list
    quat: list


class ObjectList(TypedDict):
    objects: list


class Mechanisms(TypedDict):
    mechanisms: dict


class MechState(TypedDict):
    name: str
    state: Optional[str]


class Checks(TypedDict):
    checks: list


class CheckValues(TypedDict):
    values: list
    passes: list
    any_pass: bool
    all_pass: bool


class Region(TypedDict):
    lo: list
    hi: list
    frame: str


class GripperState(TypedDict):
    position: list
    quat: list
    width: float
    holding: bool


class Grasp(TypedDict):
    position: list
    quat: list
    approach: list
    open_width: float
    width: float
    kind: str
    rank: int
    n_valid: int


class PickResult(TypedDict):
    held: bool
    width: float
    lift_dz: float


class PlaceResult(TypedDict):
    status: str
    goal: list
    xy_err: float
    detail: str


class PrimResult(TypedDict):
    status: str
    reason: str
    state: Optional[str]
    t: float


class Done(TypedDict):
    ok: bool


# ----------------------------------------------------------------------------------------------- planner statuses
MAX_GRIP_N = 20.0     # per-finger squeeze cap in level2gap grasps: drive cap 1.5x -> <= 30 N, half the 60 N guard
                      # (26d5 L2 went invalid at 60.2 N)
GENTLE_CLOSE = 0.06   # m/s per finger during level2gap picks (harness default 0.15): 6 of the first 36 fleet ops hit
                      # the closing-speed guard on small parts (b972 organizer); an actuator setting, not a guard

PLANNER_LABEL = {"no_grasp": "grasp", "need_two": "grasp", "no_path": "path", "error": "path", "slipped": "physics",
                 "attached": "physics", "mechanism_unsupported": "path"}
PRIM_LABEL = {"no_engage": "primitive", "stalled": "primitive", "needs_tool": "primitive"}


def _r(v, n=4):
    return [round(float(x), n) for x in v]


class IsaacOperator:
    """The tools. ``ns`` is the routine's globals (grippers, world, log, planner_lib's functions, ...)."""

    def __init__(self, ns, ctx, logbuf):
        self.ns, self.ctx, self.logbuf = ns, ctx, logbuf
        self.world = ns["world"]
        self.grippers = ns["grippers"]
        self.P = ns["P"]
        self.task = ctx.get("task_checks") or []
        self.group_checks = ctx.get("group_checks") or []
        self.l1 = (ctx.get("l1_goal") or {}).get("poses") or {}
        self.nodes = []
        self.pre_passed = set()   # group checks already passing before any action (set by routine_gap.py)
        self._main = threading.current_thread()

    # ------------------------------------------------------------------ helpers
    def _g(self, g):
        if not isinstance(g, int) or not 0 <= g < len(self.grippers):
            raise OpFailure("graph", f"gripper index {g!r} out of range (0..{len(self.grippers) - 1})")
        return self.grippers[g]

    def _name(self, name):
        if not isinstance(name, str) or not name:
            raise OpFailure("graph", f"bad object name {name!r}")
        if name.startswith("/"):
            return name
        try:
            if self.ns["resolve_name"](name):
                return name
        except Exception:  # noqa: BLE001
            pass
        try:
            self.world.pose(name)
            return name
        except Exception:  # noqa: BLE001
            raise OpFailure("graph", f"no object {name!r} on the stage")

    def _mechs(self):
        if getattr(self.world, "mechanisms", None) is None:
            return {}
        return self.P.mechanisms(self.world)

    def _mech(self, name):
        mechs = self._mechs()
        if name not in mechs:
            # a screw may be addressed by its body name
            try:
                self.P.find_screw(self.world, name)
                return name
            except Exception:  # noqa: BLE001
                raise OpFailure("graph", f"no mechanism {name!r}; scene has {sorted(mechs)[:20]}")
        return name

    def _prim(self, r, what):
        st = str(r.get("status"))
        out = {"status": st, "reason": str(r.get("reason", ""))[:300], "state": r.get("state_after") or r.get("state"),
               "t": float(r.get("t") or 0.0)}
        if isinstance(out["state"], (dict, list)):
            out["state"] = json.dumps(out["state"], default=str)[:120]
        if r.get("ok"):
            return out
        if st.startswith("guard:"):
            raise GuardViolation(f"{what}: {st} {out['reason']}")
        raise OpFailure(PRIM_LABEL.get(st, "primitive"), f"{what}: {st}: {out['reason']}")

    def _safe_move(self, gr, delta, speed=0.05, steps=(1.0, 0.5, 0.25), ignore=()):
        """Move gripper gr by `delta` (m, world) only along a collision-checked sweep (palm + pads vs the scene); try
        shorter fractions when blocked, else stay. Unchecked lifts hit a robot arm overhead (b972, 29e3)."""
        p0, q0 = tuple(gr.target_pos), tuple(gr.target_quat)
        w = gr.width()
        for f in steps:
            p1 = tuple(a + f * d for a, d in zip(p0, delta))
            if self.P._sweep_clear(self.world, p0, q0, p1, q0, w, tuple(ignore)):
                gr.move_to(p1, q0, speed=speed)
                return f
        return 0.0

    def _planner_events(self, since):
        ev = []
        for m in self.logbuf[since:]:
            if m.startswith("PLANNER "):
                try:
                    ev.append(json.loads(m[8:]))
                except Exception:  # noqa: BLE001
                    pass
        return ev

    # ------------------------------------------------------------------ state (sim.*)
    def list_objects(self, ctx) -> ObjectList:
        """Every named object: name, dynamic, origin position, AABB extent."""
        out = []
        for n in sorted(self.world.paths):
            try:
                p, _ = self.world.pose(n)
                lo, hi = self.world.bbox(n)
            except Exception:  # noqa: BLE001
                continue
            out.append({"name": n, "dynamic": n in self.world.dynamic, "position": _r(p),
                        "extent": _r([h - l for l, h in zip(lo, hi)])})
        return {"objects": out}

    def get_object_pose(self, ctx, object: str) -> Pose:
        """Object origin position (m) and orientation (quat xyzw), world frame, live."""
        p, q = self.world.pose(self._name(object))
        return {"position": _r(p), "quat": _r(q, 5)}

    def get_object_geometry(self, ctx, object: str) -> Geometry:
        """World AABB (lo, hi), extent, mass (kg), dynamic flag and pose of an object."""
        n = self._name(object)
        p, q = self.world.pose(n)
        lo, hi = self.world.bbox(n)
        try:
            m = float(self.ns["obj_mass"](n) or 0.0)
        except Exception:  # noqa: BLE001
            m = 0.0
        return {"lo": _r(lo), "hi": _r(hi), "extent": _r([h - l for l, h in zip(lo, hi)]), "mass": round(m, 4),
                "dynamic": n in self.world.dynamic, "position": _r(p), "quat": _r(q, 5)}

    def get_mechanisms(self, ctx) -> Mechanisms:
        """Every mechanism of the scene: {name: [type, state]}."""
        return {"mechanisms": {k: [str(t), str(s)] for k, (t, s) in self._mechs().items()}}

    def mechanism_state(self, ctx, mechanism: str) -> MechState:
        """Current runtime state of one mechanism (e.g. seated / threaded / loose, snapped / separate, open / closed)."""
        return {"name": mechanism, "state": self.P._mech_state(self.world, self._mech(mechanism))}

    def get_checks(self, ctx, indices: Optional[list] = None) -> Checks:
        """Task success checks (index, measure, args, op, value); default: this run's operation group."""
        idx = self.group_checks if indices is None else indices
        return {"checks": [dict(index=i, **{k: self.task[i].get(k) for k in ("measure", "args", "op", "value")})
                           for i in idx if 0 <= i < len(self.task)]}

    def _measure(self, idx):
        sc = getattr(self.world, "scene", None)
        if sc is None:
            raise OpFailure("graph", "no evaluator scene (twin without checks)")
        sc.sample(self.world.t)
        self.world.wait(0.05)
        sc.sample(self.world.t)
        vals, ps = [], []
        for i in idx:
            r = sc.measure(self.task[i])
            v = r.get("value")
            vals.append(round(v, 5) if isinstance(v, float) else v)
            ps.append(bool(r.get("pass")))
        return vals, ps

    def check_values(self, ctx, indices: Optional[list] = None) -> CheckValues:
        """Measure task checks NOW (live, no hold window) without raising. Default: this run's group."""
        idx = [i for i in (self.group_checks if indices is None else indices) if 0 <= i < len(self.task)]
        vals, ps = self._measure(idx)
        return {"values": vals, "passes": ps, "any_pass": any(ps), "all_pass": all(ps) and bool(ps)}

    def region(self, ctx, region: str) -> Region:
        """A task region's box (lo, hi) in world frame."""
        try:
            lo, hi = self.world.region_world(region)
        except Exception as exc:  # noqa: BLE001
            raise OpFailure("graph", f"no region {region!r}: {exc}")
        return {"lo": _r(lo), "hi": _r(hi), "frame": str((self.world.regions.get(region) or {}).get("frame", ""))}

    def wait(self, ctx, seconds: float = 0.5) -> Done:
        """Step physics for `seconds` (grippers keep their targets)."""
        self.world.wait(max(0.0, min(float(seconds), 10.0)))
        return {"ok": True}

    # ------------------------------------------------------------------ motion (robot.*)
    def _travel(self, gr, pos, quat, width, speed, ignore=()):
        if not self.P._travel(gr, self.world, tuple(pos), tuple(quat), width, ignore=ignore, speed=speed):
            raise OpFailure("path", f"no collision-free path for the gripper to {_r(pos)}")

    def move_to(self, ctx, g: int = 0, position: list = None, quat: Optional[list] = None, speed: float = 0.15,
                check_path: bool = True) -> GripperState:
        """Move gripper g's TCP to `position` (and `quat` xyzw; default keep). With check_path the planner sweeps the
        gripper boxes and goes up-over-down or around if the straight line is blocked; raises path if nothing is clear."""
        gr = self._g(g)
        if position is None or len(position) != 3:
            raise OpFailure("graph", "move_to needs position [x,y,z]")
        q = tuple(quat) if quat else tuple(gr.target_quat)
        if check_path:
            self._travel(gr, position, q, gr.width(), min(float(speed), 0.3))
        else:
            gr.move_to(tuple(position), q, speed=min(float(speed), 0.3))
        return self.get_gripper(ctx, g)

    def approach(self, ctx, g: int = 0, position: list = None, quat: Optional[list] = None, standoff: float = 0.08,
                 open_width: Optional[float] = None, speed: float = 0.04) -> GripperState:
        """Travel (collision-checked) to `standoff` m back along the gripper's approach axis from `position`, open to
        `open_width` (default full), then move straight in to `position` at `speed`."""
        gr = self._g(g)
        if position is None or len(position) != 3:
            raise OpFailure("graph", "approach needs position [x,y,z]")
        q = tuple(quat) if quat else tuple(gr.target_quat)
        R = self.ns["Rm"](q)
        back = R[:, 2]
        pre = tuple(float(a + standoff * b) for a, b in zip(position, back))
        w = float(open_width) if open_width else 0.085
        self._travel(gr, pre, q, w, 0.15)
        gr.open(width=min(w, 0.085))
        gr.move_to(tuple(position), q, speed=min(float(speed), 0.1))
        return self.get_gripper(ctx, g)

    def retreat(self, ctx, g: int = 0, distance: float = 0.08, lift: float = 0.10) -> GripperState:
        """Back gripper g out `distance` along its approach axis, then up `lift` m."""
        gr = self._g(g)
        back = tuple(float(v) * float(distance) for v in self.ns["Rm"](gr.target_quat)[:, 2])
        self._safe_move(gr, back, speed=0.05)
        self._safe_move(gr, (0.0, 0.0, float(lift)), speed=0.1)
        return self.get_gripper(ctx, g)

    def lift(self, ctx, g: int = 0, dz: float = 0.05, speed: float = 0.03) -> GripperState:
        """Move gripper g straight up by `dz` m (collision-checked sweep; shorter if blocked; raises path if it cannot
        move at all). Keeps the grip: for lifting / holding a grasped part (HOLD operations)."""
        gr = self._g(g)
        f = self._safe_move(gr, (0.0, 0.0, float(dz)), speed=min(float(speed), 0.1), steps=(1.0, 0.75, 0.5))
        if f == 0.0:
            raise OpFailure("path", f"gripper {g}: no clear way up")
        self.world.wait(0.2)
        return self.get_gripper(ctx, g)

    def open(self, ctx, g: int = 0, width: float = 0.085) -> GripperState:
        """Open gripper g to `width` m (max 0.085)."""
        self._g(g).open(width=min(float(width), 0.085))
        return self.get_gripper(ctx, g)

    def close(self, ctx, g: int = 0, force: float = 15.0, mode: str = "hold") -> GripperState:
        """Close gripper g: mode 'hold' (stop at contact and hold by position, no pad creep) or 'squeeze' (constant
        force per finger, N). Raises grasp if the jaws close on nothing."""
        gr = self._g(g)
        if mode not in ("hold", "squeeze"):
            raise OpFailure("graph", f"close mode {mode!r} (hold|squeeze)")
        try:
            gr.close(force=float(force), mode=mode)
        except TypeError:
            gr.close(force=float(force))
        if not gr.holding():
            raise OpFailure("grasp", f"gripper {g} closed on nothing (width {gr.width():.4f})")
        return self.get_gripper(ctx, g)

    def get_gripper(self, ctx, g: int = 0) -> GripperState:
        """TCP pose, jaw width, and whether the pads stopped on something."""
        gr = self._g(g)
        p, q = gr.tcp()
        return {"position": _r(p), "quat": _r(q, 5), "width": round(gr.width(), 4), "holding": bool(gr.holding())}

    # ------------------------------------------------------------------ grasp (grasp.*)
    def _valid_grasps(self, n, limit=40):
        ns = self.ns
        ign = ("/World/Doab", ns["obj_path"](n))
        p0, q0 = self.world.pose(n)
        cands = ns["grasp_candidates"](n)
        if not cands:
            raise OpFailure("grasp", f"{n}: no parallel-jaw slice fits the 85 mm stroke")
        valid = []
        for c in cands:
            ok, _ = ns["grasp_ok"](c, ign, (p0, q0), n)
            if ok:
                valid.append(c)
                if len(valid) >= limit:
                    break
        if not valid:
            raise OpFailure("grasp", f"{n}: {len(cands)} geometric grasps, all collide")
        valid.sort(key=lambda c: c["score"])
        return valid, ign

    def select(self, ctx, object: str, rank: int = 0) -> Grasp:
        """Planner grasp-select: the rank-th best collision-free parallel-jaw grasp on the object as it lies now
        (TCP position, quat, approach axis, open width). rank 1, 2, ... are the alternatives."""
        n = self._name(object)
        valid, _ = self._valid_grasps(n)
        if rank >= len(valid):
            raise OpFailure("grasp", f"{n}: only {len(valid)} valid grasps, rank {rank} asked")
        c = valid[rank]
        return {"position": _r(c["tcp"]), "quat": _r(c["q"], 5), "approach": _r(c["approach"]),
                "open_width": round(float(c["w_open"]), 4), "width": round(float(c["width"]), 4),
                "kind": str(c["kind"]), "rank": int(rank), "n_valid": len(valid)}

    def pick(self, ctx, object: str, g: int = 0, rank: int = 0, mode: str = "hold",
             force: Optional[float] = None, lift: float = 0.03) -> PickResult:
        """Grasp the object with gripper g (planner grasp of `rank`, free-space approach, close in `mode`), lift
        `lift` m and check it comes along. Raises grasp (no grasp / closed on nothing) or physics (did not lift)."""
        n = self._name(object)
        gr = self._g(g)
        ns = self.ns
        valid, ign = self._valid_grasps(n)
        if rank >= len(valid):
            raise OpFailure("grasp", f"{n}: only {len(valid)} valid grasps, rank {rank} asked")
        c = valid[rank]
        m = float(ns["obj_mass"](n) or 0.5)
        f = min(MAX_GRIP_N, float(force) if force else max(15.0, m * 9.81))
        ns["free_gripper_to"](gr, c["tcp"], c["q"], c["w_open"], ign, c["approach"])
        gr.move_to(tuple(c["tcp"]), tuple(c["q"]), speed=0.05)
        G = sys.modules.get("gripper")
        cs0 = getattr(G, "CLOSE_SPEED", None)
        if G is not None and cs0:
            G.CLOSE_SPEED = min(cs0, GENTLE_CLOSE)
        try:
            if mode == "grip":
                self.P.grip(gr, self.world, force=f, max_in=0.002)
            else:
                gr.close(force=f, mode=mode)
        except TypeError:
            gr.close(force=f)
        finally:
            if G is not None and cs0:
                G.CLOSE_SPEED = cs0
        self.world.wait(0.2)
        if not gr.holding():
            raise OpFailure("grasp", f"{n}: jaws closed on nothing")
        z0 = self.world.pose(n)[0][2]
        p = gr.target_pos
        gr.move_to((p[0], p[1], p[2] + float(lift)), speed=0.025)
        self.world.wait(0.2)
        dz = self.world.pose(n)[0][2] - z0
        if not gr.holding() or abs(dz - lift) > 0.012:
            att = []
            try:
                att = ns["attachments"](n)
            except Exception:  # noqa: BLE001
                pass
            why = f"attached by {att[0][0]}" if att else "slipped"
            raise OpFailure("physics", f"{n}: lift dz {dz:.4f} of {lift} ({why})")
        return {"held": True, "width": round(gr.width(), 4), "lift_dz": round(dz, 4)}

    def edge_pinch(self, ctx, object: str, g: int = 0, lift: float = 0.0, force: float = 10.0) -> PickResult:
        """Pinch a thin flat part (sheet, membrane, card, flap) at an EDGE: jaws across its thickness, fingers coming
        in from the edge, only where the lower pad fits under it (overhang / gap); pads may touch only the part, palm
        clear of the whole scene. Grips without pad creep, then lifts `lift` m (collision-checked). For parts lying
        flat that no top-down grasp fits."""
        n = self._name(object)
        gr = self._g(g)
        P = self.P
        path = self.world.paths.get(n, n)
        tried = 0
        for tcp, qq, w_open, th, u in P._pinch_candidates(self.world, path):
            tried += 1
            if tried > 400:
                break
            if not (P._clear(self.world, tcp, qq, w_open, (path,)) and P._clear(self.world, tcp, qq, 0.0, (), palm_only=True)
                    and P._clear(self.world, tcp, qq, th + 0.002, (path,))):
                continue
            pre = P._add(tcp, P._mul(u, 0.05))
            if not P._sweep_clear(self.world, pre, qq, tcp, qq, w_open, (path,)):
                continue
            gr.open(width=w_open, wait=0.3)
            if not P._travel(gr, self.world, pre, qq, w_open, (path,)):
                continue
            gr.move_to(tcp, qq, speed=0.02)
            if not P.grip(gr, self.world, force=float(force)):
                gr.open(width=w_open, wait=0.3)
                gr.move_to(pre, qq, speed=0.03)
                continue
            z0 = self.world.pose(n)[0][2]
            if lift:
                self._safe_move(gr, (0.0, 0.0, float(lift)), speed=0.02, steps=(1.0, 0.75, 0.5))
                self.world.wait(0.3)
            dz = self.world.pose(n)[0][2] - z0
            return {"held": bool(gr.holding()), "width": round(gr.width(), 4), "lift_dz": round(dz, 4)}
        raise OpFailure("grasp", f"{n}: no edge pinch with room for the lower pad ({tried} edge poses tried)")

    def slide_to_edge(self, ctx, object: str, g: int = 0, overhang: float = 0.015, force: float = 8.0) -> PrimResult:
        """Flat part with no edge to pinch (sheet / card / membrane lying flat): press it with a fingertip and drag it
        across its support until it overhangs the nearest edge by `overhang` m; then grasp.edge_pinch can take it."""
        import mech_prims as MP
        return self._prim(MP.slide_to_edge(self._g(g), self.world, self._name(object), float(overhang), float(force)),
                          f"slide_to_edge {object}")

    def release(self, ctx, g: int = 0) -> GripperState:
        """Open gripper g, back out 5 cm along its approach axis and rise 12 cm."""
        gr = self._g(g)
        gr.open(width=min(0.085, gr.width() + 0.02))
        self.world.wait(0.3)
        back = tuple(float(v) * 0.05 for v in self.ns["Rm"](gr.target_quat)[:, 2])
        self._safe_move(gr, back, speed=0.025)
        self._safe_move(gr, (0.0, 0.0, 0.12), speed=0.05)
        return self.get_gripper(ctx, g)

    # ------------------------------------------------------------------ place (place.*)
    def pick_place(self, ctx, object: str, goal: Optional[list] = None, check_indices: Optional[list] = None,
                   grip_mode: str = "hold", margin_level: int = 0, skip_grasps: int = 0,
                   attempts: int = 3, slow: bool = False, clear_blockers: int = 0) -> PlaceResult:
        """Planner pick-and-place (see _pick_place). slow: carry at half speed with slow wrist turns and hold grip
        (slips). clear_blockers N: when no grasp is collision-free because of loose neighbours, move up to N of the
        most-blocking neighbours >= 12 cm away from the object first (a sub-operation), then retry."""
        try:
            return self._pick_place(object, goal, check_indices, grip_mode, margin_level, skip_grasps, attempts, slow)
        except OpFailure as exc:
            if exc.label != "grasp" or clear_blockers <= 0:
                raise
            blockers = self._blockers(object, exc.detail)[:int(clear_blockers)]
            if not blockers:
                raise
            moved = []
            for bname in blockers:
                chk = {"measure": "distance", "args": {"a": bname, "b": self._name(object)}, "op": ">=", "value": 0.12}
                try:
                    self._pick_place(bname, None, None, "hold", 1, 0, 3, True, derive=[chk])
                    moved.append(bname)
                except OpFailure as e2:
                    self.ns["log"](f"clear_blockers: could not move {bname}: {e2}")
            if not moved:
                raise
            self.ns["log"](f"clear_blockers: moved {moved} aside; retrying {object}")
            r = self._pick_place(object, goal, check_indices, grip_mode, margin_level, skip_grasps, attempts, slow)
            r["detail"] = json.dumps({"moved_aside": moved, **json.loads(r.get("detail") or "{}")})
            return r

    def _blockers(self, object, detail):
        """Named loose objects that block the grasps, most frequent first, from the planner's reject list."""
        import re
        n = self._name(object)
        own = self.world.paths.get(n, n)
        out = []
        for path, cnt in sorted(((m.group(1), int(m.group(2))) for m in
                                 re.finditer(r"'start:([^']+)', (\d+)", detail)), key=lambda x: -x[1]):
            for name, p in self.world.paths.items():
                if name in self.world.dynamic and path.startswith(p + "/") or path == p:
                    if p != own and name not in out and name in self.world.dynamic:
                        out.append(name)
        return out

    def _pick_place(self, object, goal, check_indices, grip_mode, margin_level, skip_grasps, attempts, slow,
                    derive=None) -> PlaceResult:
        """Planner pick-and-place of `object` to `goal` [x,y,z,qx,qy,qz,qw] (default: its Level 1 goal pose, else a
        target derived from the checks `check_indices` / this group's checks on it). Grasp sampling, 6D transit with
        RRT fallback, place-then-drop, two grippers for long/heavy parts, slip retries. Alternatives: grip_mode
        'hold', margin_level 1|2 (tighter collision margins), skip_grasps N (skip the N best grasps)."""
        n = self._name(object)
        ns = self.ns
        if grip_mode not in ("hold", "squeeze", "grip"):
            raise OpFailure("graph", f"grip_mode {grip_mode!r} (hold|squeeze|grip)")
        step = {"kind": "pick_place", "object": n, "goal": None}
        if goal:
            if len(goal) != 7:
                raise OpFailure("graph", "goal must be [x,y,z,qx,qy,qz,qw]")
            step["goal"] = [float(v) for v in goal]
        elif derive:
            step["derive"] = derive
        elif n in self.l1 and check_indices is None:
            step["goal"] = [float(v) for v in self.l1[n]]
        else:
            idx = check_indices if check_indices is not None else self.group_checks
            der = [self.task[i] for i in idx if 0 <= i < len(self.task)
                   and (self.task[i].get("args") or {}).get("a") == n
                   and self.task[i]["measure"] in ("containment", "distance", "height")]
            if not der:
                if n in self.l1:
                    step["goal"] = [float(v) for v in self.l1[n]]
                else:
                    raise OpFailure("path", f"{n}: no goal given, no Level 1 goal pose, no derivable check")
            step["derive"] = der
        M = ns["MARGINS"]
        ns["_M"][:] = M[max(0, min(int(margin_level), len(M) - 1))]
        ns["_GRIP"][0] = grip_mode
        orig = ns["grasp_candidates"]
        if skip_grasps:
            ns["grasp_candidates"] = lambda name, _o=orig, _k=int(skip_grasps): _o(name)[_k:]
        speeds = {k: ns[k] for k in ("SPEED_CARRY", "SPEED_SLOW", "SPEED_TOUCH")}
        ext = ns.get("_EXT")
        if slow:
            ns["SPEED_CARRY"], ns["SPEED_SLOW"], ns["SPEED_TOUCH"] = 0.05, 0.03, 0.015
            if ext is not None:
                ext["ang_speed"] = 0.3
            ns["_GRIP"][0] = "grip" if grip_mode == "squeeze" else grip_mode
        since = len(self.logbuf)
        G = sys.modules.get("gripper")
        cs0 = getattr(G, "CLOSE_SPEED", None)
        if G is not None and cs0:
            G.CLOSE_SPEED = min(cs0, GENTLE_CLOSE)   # gentle close: the finger closing-speed guard on light parts
        try:
            ok = ns["pick_place"](step, attempts=max(1, int(attempts)), _keep_margin=True)
        finally:
            if G is not None and cs0:
                G.CLOSE_SPEED = cs0
            ns["grasp_candidates"] = orig
            ns.update(speeds)
            if ext is not None:
                ext["ang_speed"] = 0.6
        ev = self._planner_events(since)
        if ok:
            e = next((x for x in reversed(ev) if x.get("status") == "placed"), {})
            return {"status": "placed", "goal": _r(step.get("goal") or []), "xy_err": float(e.get("xy_err") or 0.0),
                    "detail": json.dumps({k: e.get(k) for k in ("dz", "tilt_err_deg", "path", "grippers")})}
        bad = [x for x in ev if x.get("status") in PLANNER_LABEL]
        if bad:
            b = bad[-1]
            raise OpFailure(PLANNER_LABEL[b["status"]], f"{n}: {b['status']}: {str(b.get('detail', ''))[:400]}")
        raise OpFailure("path", f"{n}: pick_place returned False without a status")

    def to_thread_start(self, ctx, screw: str, grip_mode: str = "hold", margin_level: int = 1,
                        skip_grasps: int = 0, attempts: int = 3, extra_out: float = 0.002) -> PlaceResult:
        """Pick-and-place a LOOSE screw / bolt / nut onto its hole: the mated orientation, on the thread axis,
        `extra_out` m beyond the thread start (thread_len_m out of the seat), where mech.screw_in catches the thread.
        Goal from the manifest seat pose (rel_pose on the part) and axis, live. For screws placed into holes (tiny
        parts): a hole that is closed in the collision geometry still gets a reachable goal (the thread start lies
        above the seat). Then call mech.screw_in to seat it."""
        sc = self.P.find_screw(self.world, self._mech(screw))
        ns = self.ns
        pa, qa = self.world.pose(sc.a)
        seat = ns["tf"](pa, qa, tuple(sc.rel["p"]))
        axis = ns["Rm"](qa) @ ns["_np"].asarray(sc.axis, float)
        axis = axis / (ns["_np"].linalg.norm(axis) or 1.0)
        tl = float(getattr(sc, "tl", 0.0) or 0.0)
        pos = [float(seat[i] + axis[i] * (tl + float(extra_out))) for i in range(3)]
        q = ns["qn"](ns["qmul"](qa, tuple(sc.rel.get("q") or (0, 0, 0, 1))))
        body = sc.b
        name = next((n for n, p in self.world.paths.items() if p == body), body)
        self.ns["log"](f"to_thread_start {screw}: body {name} goal {_r(pos)} axis {_r(axis)} thread_len {tl}")
        return self.pick_place(ctx, object=name, goal=pos + [float(v) for v in q], grip_mode=grip_mode,
                               margin_level=margin_level, skip_grasps=skip_grasps, attempts=attempts)

    # ------------------------------------------------------------------ mechanisms (mech.*)
    def _twist_fallback(self, r, gr, name, until, what):
        """Pinch-grasp screw primitive failed for lack of a grasp (flush / blocked head): fingertip friction twist."""
        why = str(r.get("reason", ""))
        if r.get("ok") or str(r.get("status")).startswith("guard:"):
            return r
        if r.get("status") == "needs_tool" or "no palm-clear grasp" in why or "head" in why:
            import mech_prims as MP
            r2 = MP.screw_twist(gr, self.world, name, until)
            r2["reason"] = f"pinch: {why[:120]}; twist: {r2.get('reason')}"
            self.ns["log"](f"{what}: pinch grasp failed, fingertip twist -> {r2.get('status')}")
            return r2
        return r

    def _pending_mech(self, name, target):
        """A screw already in `target` demonstrates nothing (its check passed at the start): use another mechanism
        of this run's group whose mechanism_state check wants `target` and is not there yet."""
        try:
            if self.P._mech_state(self.world, name) != target:
                return name
        except Exception:  # noqa: BLE001
            return name
        for i in self.group_checks:
            c = self.task[i]
            other = (c.get("args") or {}).get("a")
            if c.get("measure") == "mechanism_state" and c.get("value") == target and other and other != name \
                    and i not in self.pre_passed:
                try:
                    if self.P._mech_state(self.world, self._mech(other)) != target:
                        self.ns["log"](f"{name} is already {target}: working on {other} (same operation group)")
                        return self._mech(other)
                except OpFailure:
                    continue
        return name

    def screw_in(self, ctx, screw: str, g: int = 0) -> PrimResult:
        """Threaded/loose -> seated: grip the head across its axis, turn in 40 deg strokes along the pitch; heads
        that cannot be pinched (flush, blocked) are turned by a fingertip friction twist on the head."""
        gr, nm = self._g(g), self._mech(screw)
        nm = self._pending_mech(nm, "seated")
        r = self.P.screw_in(gr, self.world, nm)
        return self._prim(self._twist_fallback(r, gr, nm, "seated", f"screw_in {screw}"), f"screw_in {screw}")

    def screw_out(self, ctx, screw: str, g: int = 0, until: Optional[str] = None) -> PrimResult:
        """Seated -> cracked -> threaded -> loose (until='threaded' stops there); lifts a loose screw out and sets it
        beside the part. Nuts too. Heads that cannot be pinched: fingertip friction twist (no lift-out)."""
        kw = {"until": until} if until else {}
        gr, nm = self._g(g), self._mech(screw)
        nm = self._pending_mech(nm, until or "loose")
        r = self.P.screw_out(gr, self.world, nm, **kw)
        return self._prim(self._twist_fallback(r, gr, nm, until or "loose", f"screw_out {screw}"),
                          f"screw_out {screw}")

    def snap(self, ctx, mechanism: str, g: int = 0) -> PrimResult:
        """Swing / press a snap or latch part to its mated pose until the runtime reports joined. A free part that
        is not near its seat is first pick-placed just above the seat (pose from the mechanism's mated rel_pose)."""
        m = self._mech(mechanism)
        try:
            return self._prim(self.P.snap(self._g(g), self.world, m), f"snap {mechanism}")
        except OpFailure as exc:
            if "place it first" not in str(exc.detail) or not self._seat_place(m):
                raise
        return self._prim(self.P.snap(self._g(g), self.world, m), f"snap {mechanism} (after seat place)")

    SEAT_LIFTS = (0.008, 0.02)

    def _seat_place(self, mech):
        """Pick-and-place a mechanism's free part (unit body b) to its mated pose in body a's frame, lifted a few mm
        (the snap's press closes the rest). True when placed. Contact only: the planner's normal pick-and-place."""
        P = self.P
        try:
            u = P._mech_def(self.world, mech)["units"][0]
        except Exception as e:  # noqa: BLE001
            self.ns["log"](f"seat_place {mech}: no mechanism unit ({e})")
            return False
        b = u.b
        name = next((n for n, p in self.world.paths.items() if p == b), None)
        if name is None:
            name = next((n for n, p in self.world.paths.items() if b.startswith(p + "/")), b)
        last = None
        for dz in self.SEAT_LIFTS:
            pa, qa = self.world.pose(u.a)
            tp = P._add(pa, P._rot(qa, tuple(u.rel["p"])))
            tq = P._qmul(qa, tuple(u.rel["q"]))
            goal = [tp[0], tp[1], tp[2] + dz] + [float(v) for v in tq]
            try:
                self._pick_place(name, goal, None, "hold", 1, 0, 3, True)
                self.ns["log"](f"seat_place {mech}: {name} placed {dz * 1000:.0f} mm above its seat")
                return True
            except OpFailure as e:
                last = e
                self.ns["log"](f"seat_place {mech}: {name} at +{dz * 1000:.0f} mm: {e}")
                if e.label != "path":   # only a blocked placement depends on the goal height
                    raise
        return False

    def _joint_body(self, body, joint):
        """The moving body of a named joint (a joint_position check's args.joint): the joint's body1 (child)."""
        if not joint:
            return self._name(body)
        from pxr import UsdPhysics
        st = self.world._stage
        root = self.world.paths.get(body) if body else None
        for p in st.Traverse():
            if p.GetName() != joint or not (p.IsA(UsdPhysics.RevoluteJoint) or p.IsA(UsdPhysics.PrismaticJoint)):
                continue
            if root and not str(p.GetPath()).startswith(root.rsplit("/", 1)[0]):
                continue
            tg = UsdPhysics.Joint(p).GetBody1Rel().GetTargets()
            if tg:
                return str(tg[0])
        # not a joint name: authors sometimes pass the moving part itself (GX011115 'left_side_panel')
        for p in st.Traverse():
            if p.GetName() == joint and p.HasAPI(UsdPhysics.RigidBodyAPI) and (
                    not root or str(p.GetPath()).startswith(root.rsplit("/", 1)[0])):
                return str(p.GetPath())
        raise OpFailure("graph", f"no revolute/prismatic joint {joint!r} with a child body on the stage")

    def hinge(self, ctx, body: str, target_angle: float, g: int = 0, joint: Optional[str] = None) -> PrimResult:
        """Push (or pinch-and-carry) a revolute body (lid, door, flap) to joint angle `target_angle` (rad, PhysX
        joint coordinates). For a joint_position check pass its args.joint as `joint` (the joint's child body is
        moved; `body` = args.a, the articulation)."""
        b = self._joint_body(body, joint)
        import mech_prims as MP
        if os.environ.get("LEVEL2GAP_HINGE") == "old":       # validation baseline: the previous primitive only
            return self._prim(self.P.hinge(self._g(g), self.world, b, float(target_angle)), f"hinge {joint or body}")
        r = MP.hinge_arc(self._g(g), self.world, b, float(target_angle))
        if not r.get("ok") and not str(r.get("status")).startswith("guard:"):
            self.ns["log"](f"hinge_arc {joint or body}: {r.get('status')} {r.get('reason')}; falling back to P.hinge")
            r2 = self.P.hinge(self._g(g), self.world, b, float(target_angle))
            r2["reason"] = f"arc: {r.get('reason')}; then: {r2.get('reason')}"
            r = r2
        return self._prim(r, f"hinge {joint or body}")

    def slide(self, ctx, body: str, target: float, g: int = 0, joint: Optional[str] = None) -> PrimResult:
        """Push a prismatic body (drawer, slider) to joint position `target` (m); `joint` as for mech.hinge."""
        b = self._joint_body(body, joint)
        return self._prim(self.P.slide(self._g(g), self.world, b, float(target)), f"slide {joint or body}")

    def press(self, ctx, mechanism: str, g: int = 0) -> PrimResult:
        """Press a button / trigger along its manifest axis until its pressed state."""
        return self._prim(self.P.press(self._g(g), self.world, mechanism), f"press {mechanism}")

    def run_check(self, ctx, check_index: int, g: int = 0) -> PrimResult:
        """Generic mechanism step for one mechanism_state check (picks screw_in/out, snap or press from the
        mechanism type and goal state)."""
        if not 0 <= check_index < len(self.task):
            raise OpFailure("graph", f"check {check_index} out of range")
        if check_index in self.pre_passed:      # redirect to a check of the group that does not hold yet
            alt = [i for i in self.group_checks if i not in self.pre_passed]
            if alt:
                self.ns["log"](f"check {check_index} already holds at the start: using check {alt[0]}")
                check_index = alt[0]
        c = self.task[check_index]
        if c.get("measure") == "mechanism_state" and getattr(self.world, "mechanisms", None) is None:
            raise OpFailure("graph", "scene has no mechanism runtime (manifest lists no mechanisms)")
        ok = self.P.run({"kind": "mechanism", "check": c, "goal_state": c.get("value")}, world=self.world,
                        grippers=[self._g(g)] + [x for x in self.grippers if x is not self._g(g)], log=self.ns["log"])
        r = dict(getattr(self.P.run, "last", None) or {})
        nm = (c.get("args") or {}).get("a")
        if not ok and "place it first" in str(r.get("reason", "")) and nm:
            try:
                placed = self._seat_place(self._mech(nm))
            except OpFailure:
                placed = False
            if placed:
                ok = self.P.run({"kind": "mechanism", "check": c, "goal_state": c.get("value")}, world=self.world,
                                grippers=[self._g(g)] + [x for x in self.grippers if x is not self._g(g)],
                                log=self.ns["log"])
                r = dict(getattr(self.P.run, "last", None) or {})
        if not ok and c.get("value") in ("seated", "threaded", "loose") and nm:
            try:
                r = self._twist_fallback(r, self._g(g), self._mech(nm), c.get("value"), f"check {check_index}")
                ok = bool(r.get("ok"))
            except OpFailure:
                pass
        if ok:
            r["ok"] = True
        elif r.get("ok"):
            r["ok"], r["status"] = False, "no_engage"
            r["reason"] = f"primitive reported engaged but state is not {c.get('value')}"
        return self._prim(r, f"mechanism check {check_index}")

    def seal_press(self, ctx, seal: str, g: int = 0, force: float = 3.0, strips: int = 0) -> PrimResult:
        """Close a film bag's seal (mechanism type seal): with the jaws closed, press each top-lip strip
        (/root/Mechanisms/<seal>/top_k) straight down onto its bottom strip, force-limited (harness g.press), until
        the mechanism runtime reports the seal's joined state. `strips` limits how many strips are pressed (0 = all)."""
        import numpy as np
        w = self.world
        gr = self._g(g)
        name = self._mech(seal)
        rt = self.P._runtime(w)
        m = rt.mechs.get(name) or {}
        want = m.get("joined") or "closed"
        t0 = w.t
        tops = []
        for k in range(64):
            try:
                tops.append((k, np.asarray(w.pose(f"/root/Mechanisms/{name}/top_{k}")[0], float)))
            except Exception:  # noqa: BLE001
                break
        if not tops:
            raise OpFailure("graph", f"seal {name}: no top_k strip bodies")
        if strips:
            tops = tops[:int(strips)]
        gr.close(force=5.0, wait=0.3)
        zt = max(p[2] for _, p in tops) + 0.10
        guard = self.P._Guard(gr, w)
        for k, p in tops:
            gr.move_to((p[0], p[1], zt), speed=0.2)
            gr.move_to((p[0], p[1], p[2] + 0.075), speed=0.05)   # tips ~15 mm under the TCP: start ~6 cm above
            gr.press((0.0, 0.0, -1.0), float(force), max_travel=0.08, speed=0.01)
            w.wait(0.3)
            gr.stop()
            p2 = gr.tcp()[0]
            gr.move_to((p2[0], p2[1], zt), speed=0.1)
            why = guard.check()
            if why:
                raise GuardViolation(f"seal_press {name}: {why}")
            if self.P._mech_state(w, name) == want:
                break
        st = self.P._mech_state(w, name)
        r = {"status": "engaged" if st == want else "no_engage", "ok": st == want, "state": st,
             "reason": f"seal {name} is {st} after pressing {len(tops)} strips", "t": round(w.t - t0, 2)}
        return self._prim(r, f"seal_press {name}")

    def _bag_grasp(self, gr, CASE, guard):
        """Grip the item with the planner's collision-checked grasps (clutter-safe approach); a grasp counts only if
        the item rises with the gripper when lifted 15 mm (thin cards / rings: the width test alone is unreliable)."""
        valid, ign_i = self._valid_grasps(CASE)
        tried = []
        _Gm = sys.modules.get("gripper")
        for cg in valid[:6]:
            gr.open(width=0.085, wait=0.2)
            self._safe_move(gr, (0.0, 0.0, 0.05), speed=0.1)
            self.ns["free_gripper_to"](gr, cg["tcp"], cg["q"], cg["w_open"], ign_i, cg["approach"])
            gr.move_to(tuple(cg["tcp"]), tuple(cg["q"]), speed=0.03)
            z0 = self._item_z(CASE)
            cs0 = getattr(_Gm, "CLOSE_SPEED", None)
            if cs0:
                _Gm.CLOSE_SPEED = min(cs0, GENTLE_CLOSE)
            try:
                gr.close(force=10.0, wait=0.6, mode="hold")
            finally:
                if cs0:
                    _Gm.CLOSE_SPEED = cs0
            # lift-test straight up the line the gripper just came down (clear by construction); a swept check
            # would see the gripped item's own links (26d5: the lid on the gripped base) and refuse
            p_ = tuple(gr.target_pos)
            gr.move_to((p_[0], p_[1], p_[2] + 0.015), tuple(gr.target_quat), speed=0.02)
            why = guard.check()
            if why:
                raise GuardViolation(f"bag item grasp: {why}")
            rise = self._item_z(CASE) - z0
            if rise > 0.008:
                return cg
            tried.append(round(rise, 4))
            gr.open(width=0.085, wait=0.3)
        raise OpFailure("grasp", f"bag_open_insert: item not lifted by {len(tried)} planner grasps (rise m {tried})")

    def _item_z(self, CASE):
        """Lowest point of the item now: the evaluator's live collision points (an articulation link's USD pose can
        stay at its authored value: 26d5 / d678 boxes read 0.0 rise while held), else its body pose."""
        import numpy as np
        try:
            return float(np.asarray(self.world.points(CASE))[:, 2].min())
        except Exception:  # noqa: BLE001
            return float(self.world.pose(self.ns["obj_path"](CASE))[0][2])

    def _carry_to(self, gr, held, pos, quat, ign, speed=0.1):
        """Collision-checked carry of gripper + held item (both boxes) to (pos, quat): up, over, down."""
        import mech_prims as MP
        w = self.world
        p0, q0 = tuple(gr.target_pos), tuple(gr.target_quat)
        base = max(p0[2], pos[2])
        for dz in (0.0, 0.04, 0.08, 0.15, 0.25):
            H = base + dz
            legs = [((p0, q0), ((p0[0], p0[1], H), q0)), (((p0[0], p0[1], H), q0), ((pos[0], pos[1], H), quat)),
                    (((pos[0], pos[1], H), quat), (tuple(pos), tuple(quat)))]
            if all(MP._seg_clear(w, gr, held, a, b, ign, step=0.02)[0] for a, b in legs):
                for _, (p, q) in legs:
                    gr.move_to(p, q, speed=speed)
                return
        raise OpFailure("path", f"bag_open_insert: no clear carry (gripper + item) to {_r(pos)}")

    def bag_open_insert(self, ctx, bag: str, item: str, seal: Optional[str] = None, g_lip: int = 1, g_item: int = 0,
                        depth: float = 0.012, lift: float = 0.05, clearance: float = 0.003, g_pin: int = -1,
                        pin_force: float = 3.0, tilt_deg: float = 45.0, speed: float = 0.02,
                        push: bool = True, drag: float = 0.05) -> PrimResult:
        """Put a rigid item into a film pouch (two grippers; a third pins when g_pin >= 0).
        Mouth from the bag's simulated surface (the boundary loop of an open pouch; seal = the seal mechanism whose
        strips lie at that mouth). g_item grips the item with a planner grasp (lift-verified). Seal bag: g_lip pinches
        the seal's end strip and lifts it `lift` m to hold the mouth open. No seal: g_lip pins the closed end
        (fingertips, force-limited) so the bag is not dragged. The item is turned about z to its narrowest width
        across the mouth and carried in on a planned entry (level from outside the mouth, else nose-down at up to
        `tilt_deg` over a wall, pivoting level at the mouth), every segment checked with the gripper's AND the
        item's box, until it lies `clearance` m above the bottom film with its trailing face `depth` m inside the
        mouth. Released, the fingers back out along the entry; with `push` the closed fingertips then push the
        trailing face to that depth if it is short. When no entry is clear and the closed end is pinned, the pins
        first drag the bag `drag` m away from the obstacle. Result engaged if film lies below and above the item."""
        import numpy as np
        import mech_prims as MP
        w = self.world
        if len(self.grippers) < 2:
            raise OpFailure("graph", "bag_open_insert needs 2 grippers (run with grippers >= 2)")
        g0, g1 = self._g(g_item), self._g(g_lip)
        if g0 is g1:
            raise OpFailure("graph", "g_lip and g_item must differ")
        t0 = w.t
        CASE = self._name(item)
        BAG = self._name(bag)
        bag_path = w.paths.get(BAG, BAG)
        item_path = self.ns["obj_path"](CASE)      # the gripped body (articulated items: a link, e.g. 26d5 base)
        try:
            mo = MP.bag_mouth(w, BAG)
        except RuntimeError as exc:
            raise OpFailure("path", f"bag_open_insert: {exc}")
        if seal is not None and seal != mo["seal"]:
            strips = MP._seal_strips(w).get(self._mech(seal))
            if strips is not None:
                mo["seal"], mo["strips"] = self._mech(seal), np.array(strips)
        M, d, perp = mo["M"], mo["d"], mo["perp"]
        width0 = mo["width"]          # the opening as found (a dragged / crumpled film measures narrower)
        self.ns["log"](f"bag_open_insert: mouth ({mo['from']}) centre {_r(M)} inward {_r(d)} width "
                       f"{mo['width']:.3f} length {mo['length']:.3f} seal {mo['seal']}")
        guard = self.P._Guard(g0, w)
        guard1 = self.P._Guard(g1, w)
        yawq = self.ns["yaw_quat"]
        yaw_d = math.degrees(math.atan2(d[1], d[0]))
        Bz = np.asarray(w.points(BAG))[:, 2]
        top = float(Bz.max()) + 0.12
        # ---- 2. mouth: lift the seal strip, or pin the closed end
        lip_p = None
        gp = self._g(g_pin) if g_pin is not None and g_pin >= 0 else None
        if gp is not None and (gp is g0 or gp is g1):
            raise OpFailure("graph", "g_pin must differ from g_lip and g_item")
        pins = []
        if mo["seal"] is not None and mo["strips"] is not None:
            S = np.asarray(mo["strips"])
            order_s = sorted(range(len(S)), key=lambda k: -abs(float((S[k][:2] - M[:2]) @ perp)))
            Q1, why_all = None, []
            for side in order_s:   # end strips first (they open the mouth most), then the others
                sp = S[side]
                x, y, z, ww = w.pose(f"/root/Mechanisms/{mo['seal']}/top_{side}")[1]
                strip_yaw = math.degrees(math.atan2(2 * (ww * z + x * y), 1 - 2 * (y * y + z * z)))
                Q1v = yawq(strip_yaw + 90.0)
                # the strip's own size: jaws open its width across + 12 mm, tips at a quarter of its height (d678: the
                # fixed 16 mm opening closed on nothing)
                spath = f"/root/Mechanisms/{mo['seal']}/top_{side}"
                try:
                    slo, shi = w.local_extent(spath)
                    sq = w.pose(spath)[1]
                    yj = self.P._rot(Q1v, (0.0, 1.0, 0.0))
                    hs = [(b - a) / 2 for a, b in zip(slo, shi)]
                    ax_s = [self.P._rot(sq, e) for e in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
                    s_w = 2 * sum(abs(self.P._dot(ax_s[i], yj)) * hs[i] for i in range(3))
                    s_h = 2 * sum(abs(ax_s[i][2]) * hs[i] for i in range(3))
                except Exception:  # noqa: BLE001
                    s_w, s_h = 0.004, 0.003
                w_lip = min(0.085, s_w + 0.012)
                try:          # pinch at the centre of the strip's world box (its body origin can sit off it)
                    blo, bhi = MP.world_aabb(w, spath)
                    sp = np.array([0.5 * (blo[0] + bhi[0]), 0.5 * (blo[1] + bhi[1]), sp[2]])
                    tip = 0.5 * (blo[2] + bhi[2])
                except Exception:  # noqa: BLE001
                    tip = sp[2] - 0.25 * s_h
                self.ns["log"](f"bag_open_insert: strip top_{side} width {s_w:.4f} height {s_h:.4f}: open {w_lip:.3f}")
                P0 = (float(sp[0]), float(sp[1]), float(tip))
                # the palm is 140 mm long across the strip: lean it over the bag (about the strip axis) when a wall or
                # bin edge stands in front of the mouth (0953 white_bin_wall_y_lo)
                sa = (math.cos(math.radians(strip_yaw)), math.sin(math.radians(strip_yaw)), 0.0)
                ign_l = (bag_path, f"/root/Mechanisms/{mo['seal']}")
                why_l = []
                for a in (0.0, 25.0, 40.0, 55.0, -25.0, -40.0):
                    q = self.ns["qn"](self.ns["qmul"](self.P._aa(sa, math.radians(a)), Q1v))
                    Z = self.P._rot(q, (0.0, 0.0, 1.0))
                    if a and (Z[0] * d[0] + Z[1] * d[1]) < 0 and a > 0:
                        q = self.ns["qn"](self.ns["qmul"](self.P._aa(sa, -math.radians(a)), Q1v))
                        Z = self.P._rot(q, (0.0, 0.0, 1.0))
                    at = self.P._add(P0, self.P._mul(Z, 0.015))
                    up = (at[0] - d[0] * 0.005, at[1] - d[1] * 0.005, at[2] + float(lift))
                    if (self.P._clear(w, at, q, w_lip, ign_l, palm_only=True) and self.P._clear(w, up, q, 0.0, ign_l)
                            and self.P._clear(w, self.P._add(at, self.P._mul(Z, 0.035)), q, w_lip, ign_l)):
                        Q1 = q
                        break
                    why_l.append(a)
                why_all.append((side, why_l))
                if Q1 is not None:
                    break
            if Q1 is None and float(drag) > 0 and not getattr(self, "_bag_dragged", False):
                # the mouth lies against a wall (0953: bag in the white bin, every strip pinch hits the bin): pin
                # the closed end with g_lip, drag the bag away from the wall along d, re-measure and pick again
                self._bag_dragged = True
                try:
                    moved = self._bag_drag([g1, g0], BAG, bag_path, M, d, float(drag), float(pin_force), top)
                finally:
                    pass
                self.ns["log"](f"bag_open_insert: mouth blocked; dragged the bag {moved:.3f} m away")
                try:
                    return self.bag_open_insert(ctx, bag, item, seal, g_lip, g_item, depth, lift, clearance, g_pin,
                                                pin_force, tilt_deg, speed, push, drag)
                finally:
                    self._bag_dragged = False
            if Q1 is None:
                at0 = self.P._add(P0, (0.0, 0.0, 0.015))
                blk = sorted({h.split("/")[-2] if h.count("/") > 2 else h
                              for h in self.P._hits(w, at0, Q1v, w_lip, ign_l)})[:4]
                raise OpFailure("path", f"bag_open_insert: no palm-clear pinch of seal strip top_{side} "
                                        f"(lean angles {why_l}; upright pose hits {blk})")
            Zl = self.P._rot(Q1, (0.0, 0.0, 1.0))
            pre_l = self.P._add(P0, self.P._mul(Zl, 0.035 + 0.015))
            self._travel(g1, pre_l, Q1, w_lip, 0.3, ignore=(bag_path,))
            g1.open(width=w_lip, wait=0.3)
            g1.move_to(self.P._add(P0, self.P._mul(Zl, 0.035)), Q1, speed=0.05)
            g1.press(tuple(-z for z in Zl), 2.0, max_travel=0.02, speed=0.008)
            g1.stop()
            p_ = g1.tcp()[0]
            g1.move_to(self.P._add(p_, self.P._mul(Zl, 0.001)), Q1, speed=0.005)   # tips off the table
            _Gm = sys.modules.get("gripper")
            _cs0 = getattr(_Gm, "CLOSE_SPEED", None)
            if _cs0:
                _Gm.CLOSE_SPEED = min(_cs0, 0.03)
            try:
                g1.close(force=8.0, wait=0.6, mode="hold")
            finally:
                if _cs0:
                    _Gm.CLOSE_SPEED = _cs0
            self.ns["log"](f"bag_open_insert: lip pinch closed at width {g1.width():.4f}")
            if g1.width() < 0.0005:
                g1.open(width=0.03, wait=0.3)
                self._safe_move(g1, (0.0, 0.0, 0.1), speed=0.1)
                raise OpFailure("primitive", f"bag_open_insert: seal strip top_{side} of {mo['seal']} not pinched")
            p_ = g1.tcp()[0]
            g1.move_to((p_[0] - d[0] * 0.005, p_[1] - d[1] * 0.005, p_[2] + float(lift)), Q1, speed=0.02)
            why = guard1.check()
            if why:
                raise GuardViolation(f"bag lip pinch: {why}")
            lip_p = (self.P._add(P0, self.P._mul(Zl, 0.018)), Q1)   # lip lowered back: TCP 3 mm above the pinch
        else:
            pins.append(g1)
        if gp is not None:
            pins.append(gp)
        if pins:
            B = np.asarray(w.points(BAG))
            far = B[np.argsort(-((B[:, :2] - M[:2]) @ d))][:20].mean(0)
            for k, gq in enumerate(pins):
                pin = far[:2] - d * 0.015 + perp * (0.0 if len(pins) == 1 else (0.02 if k == 0 else -0.02))
                sel = B[np.linalg.norm(B[:, :2] - pin, axis=1) < 0.02]
                zf = float(sel[:, 2].max()) if len(sel) else float(B[:, 2].max())
                gq.close(force=5.0, wait=0.3)
                self._travel(gq, (pin[0], pin[1], zf + 0.12), yawq(yaw_d), 0.0, 0.3, ignore=(bag_path,))
                gq.move_to((pin[0], pin[1], zf + 0.015 + 0.01), yawq(yaw_d), speed=0.1)
                gq.press((0.0, 0.0, -1.0), float(pin_force), max_travel=0.02, speed=0.005)
                self.ns["log"](f"bag_open_insert: pinning closed end at {_r(pin)} with {pin_force} N")
        # ---- 1. item
        try:
            self._bag_grasp(g0, CASE, guard)
        except (OpFailure, GuardViolation):
            self._bag_abort(g0, lip_p, g1, pins, top)
            raise
        held = MP.HeldItem(w, g0, item_path)
        art = w.paths.get(CASE, CASE)
        if self._safe_move(g0, (0.0, 0.0, 0.045), speed=0.05, ignore=(item_path, art)) == 0.0:
            p_ = tuple(g0.target_pos)
            g0.move_to((p_[0], p_[1], p_[2] + 0.045), tuple(g0.target_quat), speed=0.03)
        # ---- 3. entry plan (gripper + item boxes; the bag and the item ignored)
        art_root = item_path.rsplit("/", 1)[0]
        ign = (bag_path, item_path, w.paths.get(CASE, CASE))
        if art_root not in ("/root/Robots", "/root/Objects", "/root", ""):
            ign += (art_root,)                       # the item's other links (d678 / 26d5 box lids) move with it
        if mo["seal"] is not None:
            ign += (f"/root/Mechanisms/{mo['seal']}",)   # the seal strips open with the lip
        tilts = tuple(t for t in (0, 15, 30, 45, 60) if t <= float(tilt_deg) + 1e-6) or (0,)
        plan = MP.plan_bag_entry(w, g0, held, mo, ign, clearance=float(clearance), inside=float(depth), tilts=tilts)
        self.ns["log"]("bag_open_insert: entry plan " + json.dumps(
            {k: v for k, v in plan.items() if k not in ("waypoints", "q_level")}, default=str)[:600])
        if "waypoints" not in plan and pins and float(drag) > 0:
            # no room in front of the mouth (26d5: the supply-bin wall 4 cm from it): the pins drag the bag by its
            # closed end away from the obstacle (friction under the pressed fingertips), then re-plan
            for gq in pins:
                p_ = tuple(gq.tcp()[0])
                q_ = tuple(gq.target_quat)
                for f in (1.0, 0.75, 0.5, 0.3):
                    p1 = (p_[0] + d[0] * float(drag) * f, p_[1] + d[1] * float(drag) * f, p_[2])
                    if self.P._sweep_clear(w, p_, q_, p1, q_, gq.width(), (bag_path,)):
                        gq.move_to(p1, q_, speed=0.01)
                        gq.press((0.0, 0.0, -1.0), float(pin_force), max_travel=0.01, speed=0.005)
                        break
            why = guard1.check()
            if why:
                raise GuardViolation(f"bag drag: {why}")
            mo2 = MP.bag_mouth(w, BAG)
            moved = float(np.dot((mo2["M"] - M)[:2], d))
            self.ns["log"](f"bag_open_insert: dragged the bag {moved:.3f} m along the inward direction")
            mo = dict(mo2, seal=mo["seal"], strips=mo["strips"])
            M, d, perp = mo["M"], mo["d"], mo["perp"]
            plan = MP.plan_bag_entry(w, g0, held, mo, ign, clearance=float(clearance), inside=float(depth),
                                     tilts=tilts)
            self.ns["log"]("bag_open_insert: entry plan after drag " + json.dumps(
                {k: v for k, v in plan.items() if k not in ("waypoints", "q_level")}, default=str)[:400])
        if plan["lateral_m"] > max(mo["width"], width0) + 0.002:
            self._bag_abort(g0, lip_p, g1, pins, top)
            raise OpFailure("primitive", f"bag_open_insert: item + fingers {plan['lateral_m']:.3f} m wide, mouth "
                                         f"{max(mo['width'], width0):.3f} m")
        if "waypoints" not in plan:
            self._bag_abort(g0, lip_p, g1, pins, top)
            raise OpFailure("path", "bag_open_insert: entry blocked: " + "; ".join(
                f"tilt {o['tilt']} at {o['blocked_at']}" for o in plan["options"])[:280])
        wps = plan["waypoints"]
        self._carry_to(g0, held, wps[0][0], wps[0][1], ign)
        for p, q in wps[1:]:
            cur = g0.target_pos
            n = max(1, int(math.dist(cur, p) / 0.01 + 0.999))
            for k in range(1, n + 1):
                u = k / n
                g0.move_to(tuple(a + u * (b - a) for a, b in zip(cur, p)), q, speed=min(float(speed), 0.05))
                why = guard.check()
                if why:
                    raise GuardViolation(f"bag insert: {why}")
        # ---- 4. release, back out along the entry, push the trailing face in if short
        wd = g0.width()
        g0.open(width=min(0.085, wd + 0.01), wait=0.6)
        p = g0.tcp()[0]
        g0.move_to((p[0], p[1], p[2] + 0.004), g0.target_quat, speed=0.005)
        for pq in reversed(wps[1:-1]):
            g0.move_to(pq[0][:2] + (pq[0][2] + 0.004,), g0.target_quat, speed=0.02)
        self._safe_move(g0, (0.0, 0.0, max(0.0, top - g0.tcp()[0][2])), speed=0.1)
        cs = np.array(MP.HeldItem(w, g0, item_path).corners(*g0.tcp()))   # item box now (rel. to the free gripper)
        trail = float(((cs[:, :2] - M[:2]) @ d).min())
        if push and trail < float(depth) * 0.6:
            lo_i, hi_i = (np.asarray(v, float) for v in w.bbox(item_path))
            zc = float(lo_i[2] + 0.5 * (hi_i[2] - lo_i[2]))
            src = M[:2] + d * (trail - 0.012)
            dst = M[:2] + d * (float(depth) - 0.006)
            qp = yawq(yaw_d + 90.0)
            g0.close(force=5.0, wait=0.3)
            tcp_s = (src[0], src[1], zc + 0.015)
            try:
                self._travel(g0, tcp_s, qp, 0.0, 0.2, ignore=ign)
                g0.move_to((dst[0], dst[1], zc + 0.015), qp, speed=0.01)
            except OpFailure:
                pass
            why = guard.check()
            if why:
                raise GuardViolation(f"bag push-in: {why}")
            self._safe_move(g0, (0.0, 0.0, max(0.0, top - g0.tcp()[0][2])), speed=0.1)
        self._bag_abort(None, lip_p, g1, pins, top)
        w.wait(2.0)
        lo2, hi2 = (np.asarray(v, float) for v in w.bbox(item_path))
        Bf = np.asarray(w.points(BAG))
        m = (Bf[:, 0] > lo2[0]) & (Bf[:, 0] < hi2[0]) & (Bf[:, 1] > lo2[1]) & (Bf[:, 1] < hi2[1])
        u = Bf[m, 2]
        below = int((u <= lo2[2] + 0.001).sum())
        above = int((u >= hi2[2] - 0.002).sum())
        verdict = ("inside" if below and above else "on_top" if below else "under_film" if above else "outside")
        r = {"status": "engaged" if verdict == "inside" else "no_engage", "ok": verdict == "inside",
             "reason": f"item {verdict}: film pts under footprint {len(u)} below {below} above {above}; entry tilt "
                       f"{plan.get('tilt')} yaw {plan.get('yaw_deg')}", "state": verdict, "t": round(w.t - t0, 2)}
        if not r["ok"]:
            raise OpFailure("primitive", f"bag_open_insert: {r['reason']}")
        return self._prim(r, "bag_open_insert")

    def _bag_drag(self, gqs, BAG, bag_path, M, d, drag, pin_force, top):
        """Press closed fingertips (one gripper, or two side by side) on the bag's closed end and drag the bag
        `drag` m along d (sweep-checked, both together); lift off. One pin barely moves a bag (26d5: 1 mm),
        two moved it 61 mm. Returns how far the mouth moved along d."""
        import numpy as np
        import mech_prims as MP
        w = self.world
        B = np.asarray(w.points(BAG))
        perp = np.array([-d[1], d[0]])
        far = B[np.argsort(-((B[:, :2] - M[:2]) @ d))][:20].mean(0)
        q = self.ns["yaw_quat"](math.degrees(math.atan2(d[1], d[0])))
        starts = []
        for k, gq in enumerate(gqs):
            pin = far[:2] - d * 0.015 + perp * (0.0 if len(gqs) == 1 else (0.02 if k == 0 else -0.02))
            sel = B[np.linalg.norm(B[:, :2] - pin, axis=1) < 0.02]
            zf = float(sel[:, 2].max()) if len(sel) else float(B[:, 2].max())
            gq.close(force=5.0, wait=0.3)
            self._travel(gq, (pin[0], pin[1], zf + 0.12), q, 0.0, 0.3, ignore=(bag_path,))
            gq.move_to((pin[0], pin[1], zf + 0.025), q, speed=0.1)
            gq.press((0.0, 0.0, -1.0), 2.0 * pin_force, max_travel=0.02, speed=0.005)
            starts.append(tuple(gq.tcp()[0]))
        f_ok = 0.0
        for f in (1.0, 0.75, 0.5, 0.3):
            if all(self.P._sweep_clear(w, p_, q, (p_[0] + d[0] * drag * f, p_[1] + d[1] * drag * f, p_[2]), q,
                                       gq.width(), (bag_path,)) for gq, p_ in zip(gqs, starts)):
                f_ok = f
                break
        if f_ok:
            w.parallel([(gq, (p_[0] + d[0] * drag * f_ok, p_[1] + d[1] * drag * f_ok, p_[2]), q, 0.01)
                        for gq, p_ in zip(gqs, starts)])
        for gq in gqs:
            gq.stop()
            p = gq.tcp()[0]
            gq.move_to((p[0], p[1], max(p[2] + 0.05, top)), q, speed=0.1)
        mo2 = MP.bag_mouth(w, BAG)
        return float(np.dot((mo2["M"] - M)[:2], d))

    def _bag_abort(self, g0, lip_p, g1, pins, top):
        """Let go of everything bag_open_insert holds: item gripper out and up, lip lowered and released, pins up."""
        if g0 is not None:
            g0.open(width=0.085, wait=0.4)
            self._safe_move(g0, (0.0, 0.0, max(0.0, top - g0.tcp()[0][2])), speed=0.1)
        if lip_p is not None:
            g1.move_to(tuple(lip_p[0]), lip_p[1], speed=0.02)
            g1.open(width=0.03, wait=0.5)
            self._safe_move(g1, (0.0, 0.0, max(0.0, top - g1.tcp()[0][2])), speed=0.2)
        for gq in pins:
            gq.stop()
            p = gq.tcp()[0]
            gq.move_to((p[0], p[1], max(p[2], top)), speed=0.1)

    # ------------------------------------------------------------------ verify (verify.*)
    def check(self, ctx, indices: Optional[list] = None, release: bool = True, settle_s: float = 0.5) -> CheckValues:
        """The check-and-retry gate: (optionally) open and lift every gripper clear, let the scene settle `settle_s`,
        then measure the checks (default: this run's operation group). Raises physics unless a check passes that did
        NOT already pass at the start state."""
        idx = [i for i in (self.group_checks if indices is None else indices) if 0 <= i < len(self.task)]
        if not idx:
            raise OpFailure("graph", "verify.check: no check indices")
        if release:
            for gr in self.grippers:
                if gr.holding() or gr.width() < 0.08:
                    gr.open(wait=False)
            self.world.run_until_done()
            self.world.wait(0.3)
            for gr in self.grippers:
                self._safe_move(gr, (0.0, 0.0, 0.08), speed=0.1)
            self.world.run_until_done()
        self.world.wait(max(0.0, float(settle_s)))
        vals, ps = self._measure(idx)
        res = {"values": vals, "passes": ps, "any_pass": any(ps), "all_pass": all(ps)}
        new = [i for i, p in zip(idx, ps) if p and i not in self.pre_passed]
        if not new:
            why = " (passing ones already passed at the start)" if any(ps) else ""
            raise OpFailure("physics", f"checks {idx} not met{why}: values {vals}")
        return res


# name -> (method, summary). Families as the brief asks: sim (state), robot (motion + jaws), grasp, place, mech, verify.
TOOLS = [
    ("sim.list_objects", "list_objects"), ("sim.get_object_pose", "get_object_pose"),
    ("sim.get_object_geometry", "get_object_geometry"), ("sim.get_mechanisms", "get_mechanisms"),
    ("sim.mechanism_state", "mechanism_state"), ("sim.get_checks", "get_checks"),
    ("sim.check_values", "check_values"), ("sim.region", "region"), ("sim.wait", "wait"),
    ("robot.move_to", "move_to"), ("robot.approach", "approach"), ("robot.retreat", "retreat"),
    ("robot.lift", "lift"), ("robot.open", "open"), ("robot.close", "close"), ("robot.get_gripper", "get_gripper"),
    ("grasp.select", "select"), ("grasp.pick", "pick"), ("grasp.edge_pinch", "edge_pinch"), ("grasp.release", "release"),
    ("place.pick_place", "pick_place"), ("place.to_thread_start", "to_thread_start"),
    ("place.slide_to_edge", "slide_to_edge"),
    ("mech.screw_in", "screw_in"), ("mech.screw_out", "screw_out"), ("mech.snap", "snap"), ("mech.hinge", "hinge"),
    ("mech.slide", "slide"), ("mech.press", "press"), ("mech.run_check", "run_check"),
    ("mech.bag_open_insert", "bag_open_insert"), ("mech.seal_press", "seal_press"),
    ("verify.check", "check"),
]


RESERVED_PARAMS = ("name", "ctx", "self")  # NodeContext.tool(name, **kw): a tool parameter called `name` collides


class IsaacConnector:
    """What gap.execute is handed. ``op`` is None for a schema-only connector (validation, catalog)."""

    def __init__(self, op=None):
        self.op = op
        self.nodes = op.nodes if op is not None else []
        self._tool_registry = None

    @property
    def tool_registry(self):
        if self._tool_registry is None:
            from gap_core.tools import ToolRegistry
            reg = ToolRegistry()
            target = self.op if self.op is not None else IsaacOperator.__new__(IsaacOperator)
            for name, meth in TOOLS:
                fn = getattr(target, meth)
                summary = (inspect.getdoc(fn) or name).split("\n")[0][:200]
                reg.register_callable(name, self._wrap(name, fn), summary=summary,
                                      tags=("privileged",) if name.startswith("sim.") else ())
            self._tool_registry = reg
        return self._tool_registry

    def _wrap(self, name, fn):
        op = self.op

        @functools.wraps(fn)
        def call(ctx, **kw):
            if op is None:
                raise RuntimeError("schema-only connector")
            if threading.current_thread() is not op._main:
                raise OpFailure("graph", "tool called off the physics thread (parallel fan-out is not allowed)")
            rec = {"node": getattr(ctx, "_node_id", None), "tool": name,
                   "args": {k: (v if isinstance(v, (int, float, str, bool, type(None))) else str(v)[:80]) for k, v in kw.items()},
                   "t0": round(op.world.t, 3)}
            op.nodes.append(rec)
            guards = [op.P._Guard(gr, op.world) for gr in op.grippers]
            op.ns["log"](f"GAPNODE start {rec['node']} {name} {json.dumps(rec['args'], default=str)[:300]}")
            try:
                out = fn(ctx, **kw)
            except OpFailure as exc:
                rec.update(ok=False, label=exc.label, detail=exc.detail, t1=round(op.world.t, 3))
                op.ns["log"](f"GAPNODE fail {rec['node']} {name} [{exc.label}] {exc.detail[:300]}")
                raise
            except Exception as exc:  # noqa: BLE001
                rec.update(ok=False, label="primitive", detail=f"{type(exc).__name__}: {exc}"[:600],
                           t1=round(op.world.t, 3))
                op.ns["log"](f"GAPNODE fail {rec['node']} {name} [primitive] {rec['detail'][:300]}")
                raise OpFailure("primitive", rec["detail"]) from exc
            except BaseException:
                rec.update(ok=False, label="budget", detail="routine budget exceeded", t1=round(op.world.t, 3))
                raise
            for gd in guards:
                why = gd.check()
                if why:
                    rec.update(ok=False, label="guard", detail=why, t1=round(op.world.t, 3))
                    op.ns["log"](f"GAPNODE guard {rec['node']} {name} {why}")
                    raise GuardViolation(f"{name}: {why}")
            rec.update(ok=True, t1=round(op.world.t, 3))
            return out

        return call


def catalog():
    """Tool catalog for the graph author: name, summary, parameters (name, type, default), output fields."""
    reg = IsaacConnector().tool_registry
    out = []
    for name, _ in TOOLS:
        d = reg.get(name)
        out.append({"tool": name, "summary": d.summary,
                    "inputs": {k: {"type": v.type_str, "required": v.required,
                                   **({"default": v.default} if not v.required else {})}
                               for k, v in d.schema.inputs.items()},
                    "outputs": sorted(d.schema.outputs)})
    return out


if __name__ == "__main__":
    print(json.dumps(catalog(), indent=1, default=str))
