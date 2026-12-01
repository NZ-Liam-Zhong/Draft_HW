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
        # moved Level 2 group (task level2_checks_*, run_gap.py): {key, predicate, checks}; its checks are not task
        # indices. verify.check / get_checks / check_values without indices then use the moved predicate.
        self.moved = ctx.get("moved") or None
        self.l1 = (ctx.get("l1_goal") or {}).get("poses") or {}
        self.nodes = []
        self.pre_passed = set()   # group checks already passing before any action (set by routine_gap.py)
        self._main = threading.current_thread()
        self._rest = {}           # deformable name -> its points at operator start (rest topology for edge pinches)
        for _n, _p in list(getattr(self.world, "paths", {}).items()):
            if "/Deformables/" in str(_p):
                try:
                    import numpy as _np
                    self._rest[_n] = _np.asarray(self.world.points(_n)).copy()
                except Exception:  # noqa: BLE001
                    pass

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

    def _safe_move(self, gr, delta, speed=0.05, steps=(1.0, 0.5, 0.25)):
        """Move gripper gr by `delta` (m, world) only along a collision-checked sweep (palm + pads vs the scene); try
        shorter fractions when blocked, else stay. Unchecked lifts hit a robot arm overhead (b972, 29e3)."""
        p0, q0 = tuple(gr.target_pos), tuple(gr.target_quat)
        w = gr.width()
        for f in steps:
            p1 = tuple(a + f * d for a, d in zip(p0, delta))
            if self.P._sweep_clear(self.world, p0, q0, p1, q0, w):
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
        if self.moved and indices is None:
            return {"checks": [dict(index=f"{self.moved['predicate']}[{i}]", **{k: c.get(k) for k in
                                ("measure", "args", "op", "value")}) for i, c in enumerate(self.moved["checks"])]}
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
        if self.moved and indices is None:
            vals, ps = self._moved_now()
            return {"values": vals, "passes": [p is True for p in ps], "any_pass": any(p is True for p in ps),
                    "all_pass": all(p is True for p in ps) and bool(ps)}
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
        why = {"clear": 0, "sweep": 0, "travel": 0, "grip": 0}
        cands = self._pinch_pts(n) if "/Deformables/" in path else P._pinch_candidates(self.world, path)
        for tcp, qq, w_open, th, u in cands:
            tried += 1
            if tried > 400:
                break
            if not (P._clear(self.world, tcp, qq, w_open, (path,)) and P._clear(self.world, tcp, qq, 0.0, (), palm_only=True)
                    and P._clear(self.world, tcp, qq, th + 0.002, (path,))):
                why["clear"] += 1
                continue
            pre = P._add(tcp, P._mul(u, 0.05))
            if not P._sweep_clear(self.world, pre, qq, tcp, qq, w_open, (path,)):
                why["sweep"] += 1
                continue
            gr.open(width=w_open, wait=0.3)
            if not P._travel(gr, self.world, pre, qq, w_open, (path,)):
                why["travel"] += 1
                continue
            gr.move_to(tcp, qq, speed=0.02)
            n_in0 = self._pts_between(n, gr, path, tcp, qq)
            min_w = max(0.0004, 0.5 * float(th))     # a thin part: contact width ~ its thickness, not >= 1.5 mm
            wc = self._thin_grip(gr, float(force), min_w)
            print("[edge_pinch] DIAG " + json.dumps({"k": tried, "tcp": [round(v, 4) for v in tcp], "pts_between_open": n_in0,
                  "pts_between_closed": self._pts_between(n, gr, path, tcp, qq), "width_now": round(gr.width(), 5),
                  "wc": round(self._last_wc, 5) if self._last_wc is not None else None, "min_w": round(min_w, 5)}), flush=True)
            if not wc:
                # a soft sheet: the stop detection fires late and reads ~0, but the jaws are HELD APART by the squeezed
                # sheet (019fea70: 0.4-0.6 mm, sheet points still between the pads) -> a pinch, held by the close force;
                # the lift below verifies it (rigid parts: no point test -> never taken)
                nb = self._pts_between(n, gr, path, tcp, qq)
                w_now = gr.width()
                if isinstance(nb, int) and nb > 0 and w_now >= max(0.0003, 0.3 * float(th)):
                    gr.close(force=float(force), wait=False)
                    self.world.wait(0.2)
                    wc = gr.width()
                    print("[edge_pinch] SOFT-PINCH " + json.dumps({"k": tried, "width": round(wc, 5), "pts_between": nb}), flush=True)
            if not wc:
                why["grip"] += 1
                gr.open(width=w_open, wait=0.3)
                gr.move_to(pre, qq, speed=0.03)
                continue
            z0 = self.world.pose(n)[0][2]
            if lift:
                self._safe_move(gr, (0.0, 0.0, float(lift)), speed=0.02, steps=(1.0, 0.75, 0.5))
                self.world.wait(0.3)
            dz = self.world.pose(n)[0][2] - z0
            held = gr.width() >= max(0.0003, 0.3 * float(th)) and (not lift or dz > 0.5 * float(lift))
            return {"held": bool(held), "width": round(gr.width(), 4), "contact_width": round(wc, 5),
                    "min_width": round(min_w, 5), "lift_dz": round(dz, 4)}
        raise OpFailure("grasp", f"{n}: no edge pinch with room for the lower pad ({tried} edge poses tried; "
                                 f"rejected: {why})")

    _last_wc = None

    def _pts_between(self, n, gr, path, p, q):
        """diag: sheet points inside the jaw box (TCP frame: |x| < 9 mm, |y| < width/2 + 1 mm, |z| < 12 mm)"""
        try:
            import numpy as np
            pts = np.asarray(self.world.points(n)) if "/Deformables/" in path else None
            if pts is None:
                return None
            R = np.asarray(self.P._quat_cols(q)) if hasattr(self.P, "_quat_cols") else None
            if R is None:
                x, y, z, w = q
                R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            loc = (pts - np.asarray(p)) @ R
            hw = gr.width() / 2 + 0.001
            return int(((np.abs(loc[:, 0]) < 0.009) & (np.abs(loc[:, 1]) < hw) & (np.abs(loc[:, 2]) < 0.012)).sum())
        except Exception as exc:  # noqa: BLE001
            return f"err {type(exc).__name__}: {exc}"

    def _thin_grip(self, gr, force, min_w, max_in=0.0005, timeout=0.6):
        """P.grip for a thin part: close at the normal ramp until the pads stop, then hold by position at contact
        width - 2*delta (no creep through the part). Contact below min_w = the pads met (nothing): 0."""
        G = sys.modules.get("gripper")
        world = self.world
        gr.close(force=force, wait=False)
        dt = world._s.dt
        cs = getattr(G, "CLOSE_SPEED", 0.05)
        prev, wc, slow = gr.width(), None, 0
        for i in range(int(timeout / dt)):
            world.step(1)
            w = gr.width()
            if i > 2 and prev - w < 0.3 * cs * dt * 2:
                slow += 1
                if slow >= 2:
                    wc = w
                    break
            else:
                slow = 0
            prev = w
        self._last_wc = wc
        if wc is None or wc < min_w:
            gr.open(width=0.0, wait=0.05)
            return 0.0
        delta = min(force / getattr(G, "DRIVE_K", 2000.0), max_in, 0.25 * wc)
        gr.open(width=max(0.0, wc - 2 * delta), wait=0.25)
        return wc

    def _pinch_pts(self, n):
        """_pinch_candidates for a deformable sheet, from its simulated points. With the points at operator start (the
        sheet's rest topology), each of its 4 free edges is found by point identity, so the pinch aims at where the
        edge IS now, droop included (019fea70: the 25 mm overhang hangs over the desk edge; jaws aimed from the AABB
        closed on air). Per edge sample: edge point = mean of the outer 6 mm strip, jaw axis = the local sheet normal
        (PCA of the outer 22 mm), fingers come in along the in-plane outward direction. Lowest (overhanging) edges
        first. Falls back to the AABB edges when the point count changed."""
        P = self.P
        import numpy as np
        pts = np.asarray(self.world.points(n))
        P0 = self._rest.get(n)
        if P0 is not None and len(P0) == len(pts) and len(pts) >= 16:
            c0 = P0.mean(0)
            _, _, vt = np.linalg.svd(P0 - c0, full_matrices=False)
            r = (P0 - c0) @ vt[:2].T                     # rest in-plane coordinates
            th = max(0.001, float(np.ptp((P0 - c0) @ vt[2])))
            w_open = min(0.085, th + 0.02)
            cands = []
            for i in (0, 1):
                o = 1 - i
                lo_o, hi_o = float(r[:, o].min()), float(r[:, o].max())
                for sg in (1.0, -1.0):
                    si = sg * r[:, i]
                    m = float(si.max())
                    outer = si >= m - 0.006
                    patch = si >= m - 0.022
                    inner = (si >= m - 0.022) & (si <= m - 0.012)
                    # out to the corners too: on 019fea70 only the x > 0.53 end of the y- edge overhangs free of the mount
                    for fr in (0.5, 0.3, 0.7, 0.15, 0.85, 0.92, 0.08):
                        tgt = lo_o + fr * (hi_o - lo_o)
                        win = np.abs(r[:, o] - tgt) < 0.012
                        E_m, I_m, Q_m = outer & win, inner & win, patch & win
                        if E_m.sum() < 2 or I_m.sum() < 2 or Q_m.sum() < 4:
                            continue
                        E, I, Q = pts[E_m].mean(0), pts[I_m].mean(0), pts[Q_m]
                        _, sv, vq = np.linalg.svd(Q - Q.mean(0), full_matrices=False)
                        nrm = vq[2] / (np.linalg.norm(vq[2]) + 1e-12)
                        d = E - I
                        d = d - nrm * float(d @ nrm)
                        if np.linalg.norm(d) < 1e-4:
                            continue
                        d = d / np.linalg.norm(d)
                        cands.append((float(E[2]), tuple(float(v) for v in E), tuple(float(v) for v in d),
                                      tuple(float(v) for v in nrm)))
            cands.sort(key=lambda c: c[0])                   # drooping / overhanging edges first
            for _, E, u, nv in cands:
                for depth in (0.015, 0.010, 0.006):
                    for Y in (nv, P._mul(nv, -1.0)):
                        X = P._norm(P._cross(Y, u))
                        yield P._add(E, P._mul(u, 0.015 - depth)), P._quat_from_cols(X, Y, u), w_open, th, u
            if cands:
                return
        lo, hi = pts.min(0), pts.max(0)
        half = [float(h - l) / 2 for l, h in zip(lo, hi)]
        ctr = tuple(float(l + h) / 2 for l, h in zip(lo, hi))
        axes = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
        k = min(range(3), key=lambda i: half[i])
        thin, th = axes[k], max(0.001, 2 * half[k])
        o = [i for i in range(3) if i != k]
        w_open = min(0.085, th + 0.02)
        for j in range(16):
            a = 2 * math.pi * j / 16
            u = P._norm(P._add(P._mul(axes[o[0]], math.cos(a)), P._mul(axes[o[1]], math.sin(a))))
            ext = sum(abs(P._dot(u, ax)) * h for ax, h in zip(axes, half))
            edge = P._add(ctr, P._mul(u, ext))
            for depth in (0.015, 0.010, 0.006):
                for Y in (thin, P._mul(thin, -1.0)):
                    X = P._cross(Y, u)
                    yield P._add(edge, P._mul(u, 0.015 - depth)), P._quat_from_cols(X, Y, u), w_open, th, u

    def slide_to_edge(self, ctx, object: str, g: int = 0, overhang: float = 0.015, force: float = 8.0) -> PrimResult:
        """Flat part with no edge to pinch (sheet / card / membrane lying flat): press it with a fingertip and drag it
        across its support until it overhangs the nearest edge by `overhang` m; then grasp.edge_pinch can take it."""
        import mech_prims as MP
        return self._prim(MP.slide_to_edge(self._g(g), self.world, self._name(object), float(overhang), float(force)),
                          f"slide_to_edge {object}")

    def fence_scoop(self, ctx, object: str, g: int = 0, side: str = "auto", gap: float = 0.003,
                    tilt_max: float = 36.0, lift: float = 0.03, force: float = 6.0, end_pinch: bool = True) -> PickResult:
        """Thin rigid shard lying flat (<= ~3 mm, no grasp fits, no room to push): one pad stood upright beside it as
        a fence (on `side` -x|+x|-y|+y, auto = straightest leading edge with room), the other pad pressed on its top;
        the jaw closing drags it into the fence, the gripper then turns about its trailing edge so the fence lifts
        the leading end (tip-up), and a lift test; if the tilted hold does not carry it, the jaws close across its
        length at table height (fence pad = one jaw) and lift `lift` m. Leaves it held for place.carry_held."""
        import mech_prims as MP
        n = self._name(object)
        gr = self._g(g)
        r = MP.fence_scoop(gr, self.world, n, side=str(side), gap=float(gap), tilt_max=float(tilt_max),
                           lift=float(lift), force=float(force), end_pinch=bool(end_pinch))
        keep = {k: r.get(k) for k in ("mode", "side", "roll_deg", "press_n", "fence_contact", "tilt_after_drag_deg",
                                      "tilt_max_deg", "tilt_stop", "tilt_lift_dz", "drag_trace", "tilt_trace",
                                      "end_pinch", "lat_off_mm", "w0_mm", "lead_gap0_mm")}
        self.ns["log"]("fence_scoop " + json.dumps({"status": r.get("status"), "reason": r.get("reason"), **keep},
                                                   default=str))
        if not r.get("ok"):
            self._prim(r, f"fence_scoop {object}")
        return {"held": bool(r.get("held")), "width": round(gr.width(), 4), "lift_dz": round(float(r.get("lift_dz") or 0.0), 4)}

    def carry_held(self, ctx, object: str, g: int = 0, check_indices: Optional[list] = None,
                   goal: Optional[list] = None) -> PlaceResult:
        """Carry a part ALREADY held by gripper g (grasp.fence_scoop / edge_pinch) the pick_place way: goal from
        `goal` [x,y,z,qx,qy,qz,qw] or derived from the checks on it (current orientation), transit planned for the
        held assembly (straight heights, RRT fallback), descent in 4 mm steps watching for contact, release."""
        n = self._name(object)
        gr = self._g(g)
        ns = self.ns
        import numpy as _np
        if not gr.holding(min_width=0.0004):
            raise OpFailure("grasp", f"gripper {g} holds nothing (width {gr.width():.4f})")
        if goal:
            if len(goal) != 7:
                raise OpFailure("graph", "goal must be [x,y,z,qx,qy,qz,qw]")
            goal = [float(v) for v in goal]
        else:
            idx = check_indices if check_indices is not None else self.group_checks
            der = [self.task[i] for i in idx if 0 <= i < len(self.task)
                   and (self.task[i].get("args") or {}).get("a") == n
                   and self.task[i]["measure"] in ("containment", "distance", "height")]
            why = "no derivable check"
            # the gripper keeps its grasp: the spot must leave its palm clear (planner margin) at the place height
            # and along the 5 cm descent above it (EM1-1129 g0: first spot put the palm 1 mm from the wall)
            p_h0, q_h0 = self.world.pose(n)
            tp0, tq0 = gr.tcp()
            Rm0, qmul0, qinv0, qn0 = ns["Rm"], ns["qmul"], ns["qinv"], ns["qn"]
            r_p = Rm0(q_h0).T @ (_np.asarray(tp0) - _np.asarray(p_h0))
            r_q = qn0(qmul0(qinv0(q_h0), tq0))
            w0 = max(gr.width(), 0.0)

            def _fit(o, q):
                tq_ = qmul0(q, r_q)
                for dz in (0.008, 0.03, 0.058):
                    tp_ = tuple(float(v) for v in (_np.asarray(o) + Rm0(q) @ r_p + _np.array((0.0, 0.0, dz))))
                    if not self.P._clear(self.world, tp_, tq_, w0, (ns["obj_path"](n),), palm_only=True):
                        return False
                return True
            ext = ns.get("_EXT")
            if ext is not None:
                ext["goal_fit"] = _fit
            try:
                for chk in der:
                    try:
                        goal, why = ns["derive_goal"](n, chk)
                    except Exception as exc:  # noqa: BLE001
                        goal, why = None, f"derive error {type(exc).__name__}: {exc}"
                    if goal:
                        break
            finally:
                if ext is not None:
                    ext.pop("goal_fit", None)
            if not goal:
                raise OpFailure("path", f"{n}: no goal ({why})")
        Rm, qmul, qinv, qn = ns["Rm"], ns["qmul"], ns["qinv"], ns["qn"]
        p_h, q_h = self.world.pose(n)
        tp, tq = gr.tcp()
        rels = [(tuple(Rm(q_h).T @ (_np.asarray(tp) - _np.asarray(p_h))), qn(qmul(qinv(q_h), tq)))]
        car = ns["Carry"](n, [gr], rels, [max(gr.width(), 0.0)])
        car.riders(p_h, q_h)
        p2, q2, _d, tilt_err = ns["goal_object_pose"](n, q_h, goal, exact=True)
        place = (p2[0], p2[1], p2[2] + 0.008)
        wps, how, H = ns["plan_transit"](car, p_h, q_h, place, q2)
        if wps is None:
            raise OpFailure("path", f"{n}: no transit for the held part (last hit {car.last_hit})")
        pf, qf = p_h, q_h
        for wp, wq in wps:
            ns["carry_to"](car, wp, wq, 0.05 if math.dist(pf, wp) > 0.05 else 0.03, pf, qf)
            pf, qf = wp, wq
            off = ns["obj_offset"](n, car)
            if off > 0.03:
                ns["_release"](car)
                raise OpFailure("physics", f"{n}: slipped {off:.3f} m off the grasp in transit")
        above = (place[0], place[1], place[2] + 0.05)
        if math.dist(pf, above) > 1e-4:
            ns["carry_to"](car, above, q2, 0.03, pf, qf)
        rel0 = ns["obj_offset"](n, car)
        z = above[2]
        while z > place[2] + 1e-6:
            z = max(place[2], z - 0.004)
            ns["carry_to"](car, (place[0], place[1], z), q2, 0.015)
            if ns["obj_offset"](n, car) - rel0 > 0.003:
                break
        self.world.wait(0.2)
        # release, then leave only along collision-checked sweeps (EM1-0114 run9: planner _release's blind 12 cm
        # rise put the palm into a robot finger above the goal spot)
        gr.open(width=min(0.085, gr.width() + 0.02))
        self.world.wait(0.3)
        back = tuple(float(v) * 0.04 for v in ns["Rm"](gr.target_quat)[:, 2])
        self._safe_move(gr, back, speed=0.025)
        self.world.wait(0.5)
        pa, _qa = self.world.pose(n)
        err = math.dist(pa[:2], p2[:2])
        return {"status": "placed", "goal": _r(goal), "xy_err": round(err, 4),
                "detail": json.dumps({"path": how, "H": H, "dz": round(pa[2] - p2[2], 4)})}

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
            return self._pick_place_cb(object, goal, check_indices, grip_mode, margin_level, skip_grasps, attempts,
                                       slow, clear_blockers)
        except OpFailure as exc:
            return self._flat_retry(ctx, object, exc, goal, check_indices)

    def _flat_retry(self, ctx, object, exc, goal, check_indices):
        """l2c: no collision-free grasp of a thin part lying flat (thickness <= 5 mm and its smallest extent; every
        geometric grasp hits the support or neighbours): take it with the existing contact-only fence_scoop (fence pad
        + presser, tip-up or end pinch; EM1-0114 g9 passes this way), else an existing edge_pinch where the lower pad
        fits under an edge, then carry_held places it the pick_place way. Otherwise the original failure stands."""
        import numpy as np
        if isinstance(exc, GuardViolation) or exc.label != "grasp" or "all collide" not in str(exc.detail):
            raise exc
        n = self._name(object)
        P = np.asarray(self.ns["world_points"](n))
        ext = P.max(0) - P.min(0)
        if not (ext[2] <= 0.005 and ext[2] <= min(ext[0], ext[1])):
            raise exc
        why = []
        for how in ("fence_scoop", "edge_pinch"):
            try:
                if how == "fence_scoop":
                    r = self.fence_scoop(ctx, n, g=0)
                else:
                    r = self.edge_pinch(ctx, n, g=0, lift=0.03)
                if not r.get("held") or not self._g(0).holding(min_width=0.0004):
                    raise OpFailure("grasp", f"{n}: {how} did not hold it (lift_dz {r.get('lift_dz')})")
            except GuardViolation:
                raise
            except OpFailure as e2:
                why.append(f"{how}: {e2}")
                self.ns["log"](f"flat_retry: {how} failed: {e2}")
                if self._g(0).width() > 0.0:
                    self._g(0).open(width=min(0.085, self._g(0).width() + 0.02), wait=0.3)
                    self._safe_move(self._g(0), (0.0, 0.0, 0.06), speed=0.03)
                continue
            self.ns["log"](f"flat_retry: {n} held by {how} {json.dumps(r, default=str)}; carry_held")
            out = self.carry_held(ctx, n, g=0, check_indices=check_indices, goal=goal)
            out["detail"] = json.dumps({"flat_grasp": how, **json.loads(out.get("detail") or "{}")})
            return out
        raise OpFailure("grasp", f"{exc.detail}; flat part: " + " | ".join(why)[:600])

    def _pick_place_cb(self, object, goal, check_indices, grip_mode, margin_level, skip_grasps, attempts, slow,
                       clear_blockers):
        try:
            return self._pick_place(object, goal, check_indices, grip_mode, margin_level, skip_grasps, attempts, slow)
        except OpFailure as exc:
            if exc.label == "path" and not goal and "no free spot" in str(exc.detail):
                r = self._screw_seat_route(object, check_indices, exc, grip_mode, margin_level, skip_grasps, attempts)
                if r is not None:
                    return r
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

    def _screw_seat_route(self, object, check_indices, exc, grip_mode, margin_level, skip_grasps, attempts):
        """level2gap l2b: a loose screw / bolt / nut of a modelled screw mechanism, placed by a distance / containment
        check at its seat: its shank fills the bore, so no collision-free resting pose exists there and the spot search
        fails ("no free spot", mate_hit on the host's colliders; 13 groups of the all5 run). Do what the mechanism
        models instead: place.to_thread_start (hole axis, thread start, contact-only pick-and-place) then
        mech.screw_in (turns it along the pitch until the runtime reports seated). The check itself is still judged
        by verify.check. None (caller re-raises the original failure) when the object is not such a screw or its
        seat is not at the check's target."""
        n = self._name(object)
        path = self.world.paths.get(n, n)
        idx = check_indices if check_indices else self.group_checks
        tgts = [(self.task[i].get("args") or {}).get("b") for i in idx if 0 <= i < len(self.task)
                and (self.task[i].get("args") or {}).get("a") == n
                and self.task[i].get("measure") in ("containment", "distance")]
        if not tgts:
            return None
        np_ = self.ns["_np"]
        best = None
        for nm, (typ, st) in self._mechs().items():
            if typ != "screw" or st not in ("loose", "threaded"):
                continue
            try:
                sc = self.P.find_screw(self.world, nm)
            except Exception:  # noqa: BLE001
                continue
            if sc.b != path and sc.b.split("/")[-1] != n:
                continue
            pa, qa = self.world.pose(sc.a)
            seat = np_.asarray(self.ns["tf"](pa, qa, tuple(sc.rel["p"])), float)
            dmin = None
            for b in tgts:
                try:   # a named body / site: the seat must be at it; a region (no pose) is judged by verify.check
                    pb = np_.asarray(self.world.pose(b)[0], float)
                except Exception:  # noqa: BLE001
                    continue
                d = float(np_.linalg.norm(seat - pb))
                dmin = d if dmin is None else min(dmin, d)
            if dmin is not None and dmin > 0.03:
                self.ns["log"](f"screw_seat_route {n}: {nm} seat is {dmin * 1000:.0f} mm from {tgts}: not this check")
                continue
            if best is None or (dmin or 0.0) < best[0]:
                best = (dmin or 0.0, nm)
        if best is None:
            return None
        nm = best[1]
        self.ns["log"](f"screw_seat_route {n}: no free spot in the bore ({str(exc.detail)[:80]}); "
                       f"to_thread_start + screw_in via {nm}")
        r = self.to_thread_start(None, nm, grip_mode=grip_mode, margin_level=max(1, int(margin_level)),
                                 skip_grasps=skip_grasps, attempts=attempts)
        gr = self._g(0)
        r2 = self._prim(self._twist_fallback(self.P.screw_in(gr, self.world, nm), gr, nm, "seated",
                                             f"screw_in {nm}"), f"screw_in {nm}")
        r = dict(r)
        r["detail"] = json.dumps({"screw_seat_route": nm, "screw_in": r2.get("status"),
                                  "place": r.get("detail")}, default=str)[:600]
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
        jo = getattr(self.P, "_joint_of", None)
        if jo is not None and jo(self.world, b, ("PhysicsPrismaticJoint",))[0] is None \
                and jo(self.world, b, ("PhysicsRevoluteJoint",))[0] is not None:
            # graph asked to slide a revolute body (joint_position check on a hinge): same joint coordinate (rad)
            self.ns["log"](f"slide {joint or body}: body is carried by a revolute joint -> hinge to {float(target):.3f} rad")
            return self.hinge(ctx, body, float(target), g=g, joint=joint)
        return self._prim(self.P.slide(self._g(g), self.world, b, float(target)), f"slide {joint or body}")

    def press(self, ctx, mechanism: str, g: int = 0) -> PrimResult:
        """Press a button / trigger along its manifest axis until its pressed state."""
        return self._prim(self.P.press(self._g(g), self.world, mechanism), f"press {mechanism}")

    def plug_in(self, ctx, mechanism: str, g: int = 0, grip_mode: str = "hold", margin_level: int = 1,
                skip_grasps: int = 0) -> PrimResult:
        """Seat a connector (plug mechanism: wall adapter, charger, USB plug) in its socket: pick it, line it up
        3 cm out on the socket's insert axis in the mated orientation, push it in along the axis until the runtime
        reports plugged, release. Alternatives: skip_grasps 1..2, margin_level 2."""
        m = self._mech(mechanism)
        import mech_prims as MP
        return self._prim(MP.plug_in(self, m, g=int(g), grip_mode=str(grip_mode), margin_level=int(margin_level),
                                     skip_grasps=int(skip_grasps)), f"plug_in {mechanism}")

    def plug_out(self, ctx, mechanism: str, g: int = 0) -> PrimResult:
        """Unplug a seated connector: grip it, pull it out along the socket's insert axis until the runtime reports
        unplugged; it stays held 4 cm out (follow with place.carry_held to put it down)."""
        m = self._mech(mechanism)
        import mech_prims as MP
        return self._prim(MP.plug_out(self, m, g=int(g)), f"plug_out {mechanism}")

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

    def bag_open_insert(self, ctx, bag: str, item: str, seal: Optional[str] = None, g_lip: int = 1, g_item: int = 0,
                        depth: float = 0.07, lift: float = 0.07, clearance: float = 0.006, g_pin: int = -1,
                        pin_force: float = 3.0, tilt_deg: float = 0.0, speed: float = 0.02) -> PrimResult:
        """Put a rigid item into a film bag (from the film agent's d678 push-in routine): g_lip pinches an end strip
        of the bag's top lip (seal mechanism strips) and lifts it to hold the mouth open; g_item pinches the item with
        jaws along the insertion direction, carries it level just above the bottom film, slides it `depth` m through
        the mouth, releases, lifts its pads above the item before withdrawing; g_lip lowers the lip and lets go.
        Result status engaged if film is found both below and above the item (inside), else primitive failure.
        Film-agent findings (d678, patched export): the free-lying bag gets dragged. g_pin >= 0 (needs a 3rd gripper)
        presses the bag's closed end onto the table with closed fingertips, force-limited (harness g.press,
        pin_force N) for the whole insertion; tilt_deg tips the item's leading edge down (deg) so it rides the bottom
        film instead of going under the lip; speed is the insertion speed (m/s). Use the film re-exports (cap 0.2)."""
        import numpy as np
        w = self.world
        if len(self.grippers) < 2:
            raise OpFailure("graph", "bag_open_insert needs 2 grippers (run with grippers >= 2)")
        g0, g1 = self._g(g_item), self._g(g_lip)
        t0 = w.t
        CASE = self._name(item)
        self._bag_live = []   # grippers left on the bag (pin pressing, lip pinched): released by the wrapper on failure
        B = np.asarray(w.points(self._name(bag)))
        bag_path = w.paths.get(self._name(bag), self._name(bag))
        if seal is None:
            seals = [k for k, (t, _) in self._mechs().items() if str(t) == "seal"]
            dig = "".join(ch for ch in bag if ch.isdigit())[-1:]
            seal = next((s for s in seals if dig and s.endswith(dig)), seals[0] if seals else None)
        strips = []
        for k in range(12 if seal else 0):
            try:
                strips.append(np.asarray(w.pose(f"/root/Mechanisms/{seal}/top_{k}")[0], float))
            except Exception:  # noqa: BLE001
                break
        C = np.median(B, 0)
        if strips:
            S = np.array(strips)
            lip_from = f"seal {seal} strips"
        else:
            # no seal mechanism (e.g. 26d5 work_bag): the mouth's raised lip is the bag's highest film
            S = B[B[:, 2] >= np.percentile(B[:, 2], 95)]
            lip_from = "highest 5% of the film (no seal mechanism)"
        M = S.mean(0)
        d = (C - M)[:2]
        if np.linalg.norm(d) < 1e-3:
            raise OpFailure("path", f"bag {bag}: cannot find the mouth direction ({lip_from})")
        d /= np.linalg.norm(d)
        perp = np.array([-d[1], d[0]])
        side = max(range(len(S)), key=lambda k: abs((S[k][:2] - M[:2]) @ perp))
        sp = S[side]
        near = B[np.linalg.norm(B[:, :2] - C[:2], axis=1) < 0.03]
        z0 = float(np.percentile(near[:, 2], 10)) if len(near) else float(B[:, 2].min())
        self.ns["log"](f"bag_open_insert: mouth from {lip_from}: middle {_r(M)} inward {_r(d)} pinch {_r(sp)}")
        lo, hi = (np.asarray(v, float) for v in w.bbox(CASE))
        yawq = self.ns["yaw_quat"]
        guard = self.P._Guard(g0, w)
        yaw_d = math.degrees(math.atan2(d[1], d[0]))
        gp = None
        if g_pin is not None and g_pin >= 0:
            gp = self._g(g_pin)
            if gp is g0 or gp is g1:
                raise OpFailure("graph", "g_pin must differ from g_lip and g_item")
            far = B[np.argsort(-((B[:, :2] - M[:2]) @ d))][:20].mean(0)   # the closed end, deepest along d
            pin = far[:2] - d * 0.015
            zf = float(B[np.linalg.norm(B[:, :2] - pin, axis=1) < 0.02][:, 2].max()) if len(B) else float(B[:, 2].min())
            gp.close(force=5.0, wait=0.3)
            self._travel(gp, (pin[0], pin[1], zf + 0.15), yawq(yaw_d), 0.0, 0.3, ignore=(bag_path,))
            gp.move_to((pin[0], pin[1], zf + 0.015 + 0.01), yawq(yaw_d), speed=0.1)
            gp.press((0.0, 0.0, -1.0), float(pin_force), max_travel=0.02, speed=0.005)
            self._bag_live.append(("pin", gp, (pin[0], pin[1], zf + 0.15)))
            self.ns["log"](f"bag_open_insert: pinning closed end at {_r(pin)} with {pin_force} N")
        # g_lip: pinch the end strip across its width (no seal: jaws along d, across the lip edge), lift straight up
        if strips:
            x, y, z, ww = w.pose(f"/root/Mechanisms/{seal}/top_{side}")[1]
            strip_yaw = math.degrees(math.atan2(2 * (ww * z + x * y), 1 - 2 * (y * y + z * z)))
            Q1 = yawq(strip_yaw + 90.0)
            tip = sp[2] - 0.00075 - 0.0015
        else:
            Q1 = yawq(yaw_d - 90.0)
            tip = sp[2] - 0.002
        top = max(float(sp[2]) + 0.12, float(B[:, 2].max()) + 0.10)
        self._travel(g1, (sp[0], sp[1], top), Q1, 0.016, 0.3, ignore=(bag_path,))
        g1.open(width=0.016, wait=0.3)
        g1.move_to((sp[0], sp[1], tip + 0.035), Q1, speed=0.1)
        # force-limited descent (film agent's routine drove the tips into the table: finger-force guard): stop at
        # 2 N of pad contact or at the pinch height, whichever comes first
        g1.press((0.0, 0.0, -1.0), 2.0, max_travel=0.02, speed=0.008)
        g1.stop()
        _Gm = sys.modules.get("gripper")
        _cs0 = getattr(_Gm, "CLOSE_SPEED", None)
        if _cs0:
            _Gm.CLOSE_SPEED = min(_cs0, GENTLE_CLOSE)   # lip pinch: gentle close (closing-speed guard on the table)
        try:
            g1.close(force=8.0, wait=0.6, mode="hold")
        finally:
            if _cs0:
                _Gm.CLOSE_SPEED = _cs0
        g1.move_to((sp[0], sp[1], tip + 0.035), Q1, speed=0.02)
        off = sp[:2] - d * 0.005
        g1.move_to((off[0], off[1], sp[2] + float(lift)), Q1, speed=0.02)
        self._bag_live.append(("lip", g1, None))
        why = guard.check()
        if why:
            raise GuardViolation(f"bag lip pinch: {why}")
        # g_item: pinch the item, jaws along d (palm narrow across the mouth)
        Q0 = yawq(yaw_d - 90.0)
        th = math.radians(float(tilt_deg)) / 2       # leading edge down: rotate about the horizontal perp to d
        Qt = self.ns["qn"](self.ns["qmul"]((perp[0] * math.sin(th), perp[1] * math.sin(th), 0.0, math.cos(th)), Q0))
        cc = 0.5 * (lo + hi)
        gz = lo[2] + 0.004 + 0.015
        qthin = None
        if hi[2] - lo[2] < 0.008:
            # thin item lying flat (ring/washer, 0953): the centre pinch's pads pass over it
            qthin = self._thin_item_grasp(g0, CASE, lo, hi, cc, yaw_d - 90.0, top, bag_path)
        if qthin is not None:
            Q0 = qthin
            Qt = self.ns["qn"](self.ns["qmul"]((perp[0] * math.sin(th), perp[1] * math.sin(th), 0.0, math.cos(th)), Q0))
            gz = float(g0.tcp()[0][2])
        else:
            g0.open(width=0.08, wait=0.3)
            self._travel(g0, (cc[0], cc[1], max(top, hi[2] + 0.1)), Q0, 0.08, 0.3, ignore=(bag_path, w.paths.get(CASE, CASE)))
            g0.move_to((cc[0], cc[1], gz + 0.03), Q0, speed=0.15)
            g0.move_to((cc[0], cc[1], gz), Q0, speed=0.03)
            g0.close(force=10.0, wait=0.6, mode="hold")
        if not g0.holding():
            # naive centre pinch closed on nothing (e.g. a ring: the jaws close through its hole): the planner's best
            # collision-free grasp on the item, carried in that orientation
            g0.open(width=0.085, wait=0.3)
            self._safe_move(g0, (0.0, 0.0, 0.06), speed=0.05)
            valid, ign_i = self._valid_grasps(CASE)
            cg = valid[0]
            self.ns["free_gripper_to"](g0, cg["tcp"], cg["q"], cg["w_open"], ign_i, cg["approach"])
            g0.move_to(tuple(cg["tcp"]), tuple(cg["q"]), speed=0.03)
            g0.close(force=10.0, wait=0.6, mode="hold")
            if not g0.holding():
                raise OpFailure("grasp", f"bag_open_insert: item {item} not gripped (centre pinch and planner grasp)")
            Q0 = tuple(cg["q"])
            Qt = Q0 if not tilt_deg else self.ns["qn"](self.ns["qmul"]((perp[0] * math.sin(th), perp[1] * math.sin(th),
                                                                         0.0, math.cos(th)), Q0))
            gz = float(cg["tcp"][2])
        p_ = g0.target_pos
        g0.move_to((p_[0], p_[1], p_[2] + 0.05), Q0, speed=0.05)
        z_in = z0 + float(clearance) + (gz - lo[2])
        self._bag_live = [e for e in self._bag_live if e[0] != "item"]   # leaving the pick column: no way back
        out = M[:2] - d * (0.5 * (hi[0] - lo[0]) + 0.03)
        self._travel(g0, (out[0], out[1], z_in + 0.05), Q0, g0.width(), 0.1, ignore=(bag_path, w.paths.get(CASE, CASE)))
        g0.move_to((out[0], out[1], z_in + 0.05), Qt, speed=0.05)   # turn in place, then descend
        g0.move_to((out[0], out[1], z_in), Qt, speed=0.03)
        ign_ins = (bag_path, w.paths.get(CASE, CASE))
        p_in = M[:2] + d * float(depth)
        if not self.P._sweep_clear(w, (out[0], out[1], z_in), Qt, (p_in[0], p_in[1], z_in), Qt, g0.width(), ign_ins):
            hit = self.P._hits(w, (p_in[0], p_in[1], z_in), Qt, g0.width(), ign_ins)
            g0.open(width=0.085, wait=0.4)
            self._safe_move(g0, (0.0, 0.0, 0.1), speed=0.1)
            raise OpFailure("path", f"bag_open_insert: insertion path blocked by {[h.split('/')[-1] for h in hit][:3]}")
        for k in range(1, 11):
            tgt = M[:2] + d * (float(depth) * k / 10.0)
            g0.move_to((tgt[0], tgt[1], z_in), Qt, speed=min(float(speed), 0.05))
        why = guard.check()
        if why:
            raise GuardViolation(f"bag insert: {why}")
        g0.open(width=0.085, wait=0.6)
        p = g0.tcp()[0]
        g0.move_to((p[0], p[1], p[2] + (hi[2] - lo[2]) + 0.002), Qt, speed=0.01)  # pads above the item first
        p = g0.tcp()[0]
        back = np.array(p[:2]) - d * (float(depth) + 0.08)
        g0.move_to((back[0], back[1], p[2]), Qt, speed=0.03)
        p = g0.tcp()[0]
        self._safe_move(g0, (0.0, 0.0, max(0.0, top - p[2])), speed=0.2)
        g1.move_to((sp[0], sp[1], sp[2] + 0.01), Q1, speed=0.02)
        g1.open(width=0.03, wait=0.5)
        p = g1.tcp()[0]
        self._safe_move(g1, (0.0, 0.0, max(0.0, top - p[2])), speed=0.2)
        if gp is not None:
            gp.stop()
            p = gp.tcp()[0]
            gp.move_to((p[0], p[1], max(p[2], top)), speed=0.1)
        w.wait(2.0)
        lo2, hi2 = (np.asarray(v, float) for v in w.bbox(CASE))
        Bf = np.asarray(w.points(self._name(bag)))
        m = (Bf[:, 0] > lo2[0]) & (Bf[:, 0] < hi2[0]) & (Bf[:, 1] > lo2[1]) & (Bf[:, 1] < hi2[1])
        u = Bf[m, 2]
        below = int((u <= lo2[2] + 0.001).sum())
        above = int((u >= hi2[2] - 0.002).sum())
        verdict = ("inside" if below and above else "on_top" if below else "under_film" if above else "outside")
        r = {"status": "engaged" if verdict == "inside" else "no_engage", "ok": verdict == "inside",
             "reason": f"item {verdict}: film pts under footprint {len(u)} below {below} above {above}",
             "state": verdict, "t": round(w.t - t0, 2)}
        if not r["ok"]:
            raise OpFailure("primitive", f"bag_open_insert: {r['reason']}")
        return self._prim(r, "bag_open_insert")

    _bag_open_insert_body = bag_open_insert

    @functools.wraps(_bag_open_insert_body)
    def bag_open_insert(self, ctx, *args, **kwargs):
        self._bag_live = []
        try:
            return self._bag_open_insert_body(ctx, *args, **kwargs)
        except BaseException:
            self._bag_release()
            raise

    def _bag_release(self):
        """After a failed bag_open_insert: let go of the bag so the next try starts clear (0953: the pin stayed
        pressed on the bin floor and every later try had no collision-free path). The pin leaves the way it came,
        straight up its own descent column (checked from 1 cm up, the first cm reverses its press); the lip
        gripper opens and rises along a checked sweep."""
        w = self.world
        for kind, gr, up in reversed(getattr(self, "_bag_live", []) or []):
            try:
                if kind == "lip":
                    gr.open(width=0.03, wait=0.4)
                    self._safe_move(gr, (0.0, 0.0, 0.06), speed=0.03)
                else:
                    if kind == "item":
                        gr.open(width=0.085, wait=0.4)   # put the item down where it was picked
                    p, q = tuple(gr.target_pos), tuple(gr.target_quat)
                    p1 = (p[0], p[1], p[2] + 0.01)
                    if self.P._sweep_clear(w, p1, q, tuple(up), q, gr.width()):
                        gr.move_to(p1, q, speed=0.01)
                        gr.move_to(tuple(up), q, speed=0.1)
                        self.ns["log"](f"bag_open_insert: failed try -> {kind} gripper back up its column to {_r(up)}")
                    else:
                        self.ns["log"](f"bag_open_insert: failed try -> {kind} column blocked, gripper stays")
            except Exception as exc:  # noqa: BLE001
                self.ns["log"](f"bag_open_insert: release {kind} failed: {exc}")
        self._bag_live = []

    def _thin_item_grasp(self, gr, CASE, lo, hi, cc, yaw0, top, bag_path):
        """Thin item lying flat (< 8 mm: a ring or washer): the pads straddle it and park with their tips just above
        its support (the planner's thin-part height, collision-checked with its gripper boxes, pads grazing loose
        neighbours <= 3 mm), then touch down force-limited (<= 2 N, <= 4 mm) and close gently, as at the bag lip.
        Yaws from the mouth-friendly one outwards in 15 deg steps. Returns the grasp quat, or None (nothing clear)."""
        import numpy as np
        w, ns = self.world, self.ns
        hits = ns.get("hits_gripper")
        if hits is None:
            return None
        yawq = ns["yaw_quat"]
        ign = ("/World/Doab", ns["obj_path"](CASE))
        wo = min(0.085, float(max(hi[0] - lo[0], hi[1] - lo[1])) + 0.016)
        m0 = float((ns.get("_M") or [0.003])[0])
        zh = float(lo[2]) + 0.015 + m0 + 0.0008
        zt = max(float(top), float(hi[2]) + 0.1)
        why = {}
        for k in range(12):
            yaw = yaw0 + 15.0 * ((k + 1) // 2) * (1 if k % 2 else -1)
            q = yawq(yaw)
            h = []
            for z in [zh] + list(np.arange(zh + 0.02, zt, 0.03)):
                try:   # at the grasp height the pads may only graze neighbours sideways, never sit on a flat neighbour
                    h = hits((cc[0], cc[1], float(z)), q, wo, ign, pin=(z == zh))   # (0953 rings: pads on ring_02/03)
                except TypeError:   # planner_lib without pin=
                    h = hits((cc[0], cc[1], float(z)), q, wo, ign)
                if h:
                    break
            if h:
                why[h[0].split("/")[-1]] = why.get(h[0].split("/")[-1], 0) + 1
                continue
            gr.open(width=wo, wait=0.3)
            # registered BEFORE the descent: a straddle that misses the item still leaves the gripper among the
            # neighbours at the floor; the failure cleanup lifts it back up its column (0953 g3 t2: it stayed there and
            # every later try had no collision-free path)
            self._bag_live.append(("item", gr, (float(cc[0]), float(cc[1]), float(zt))))
            self._travel(gr, (cc[0], cc[1], zt), q, wo, 0.3, ignore=(bag_path, ns["obj_path"](CASE)))
            gr.move_to((cc[0], cc[1], zh + 0.02), q, speed=0.1)
            gr.move_to((cc[0], cc[1], zh), q, speed=0.02)
            gr.press((0.0, 0.0, -1.0), 2.0, max_travel=0.004, speed=0.004)
            gr.stop()
            _Gm = sys.modules.get("gripper")
            _cs0 = getattr(_Gm, "CLOSE_SPEED", None)
            if _cs0:
                _Gm.CLOSE_SPEED = min(_cs0, GENTLE_CLOSE)
            try:
                gr.close(force=10.0, wait=0.6, mode="hold")
            finally:
                if _cs0:
                    _Gm.CLOSE_SPEED = _cs0
            self.ns["log"](f"bag_open_insert: thin item {CASE} ({round(float(hi[2] - lo[2]) * 1000, 1)} mm) straddle"
                           f" grasp yaw {round(yaw, 1)} open {round(wo, 4)} tips at {round(zh - 0.015, 4)} held {gr.holding()}")
            return tuple(q)
        self.ns["log"](f"bag_open_insert: thin item {CASE}: no clear straddle yaw {why}")
        return None

    # ------------------------------------------------------------------ verify (verify.*)
    def _moved_now(self):
        """The moved predicate's rows NOW, as level2.py judges them: rows with history / event / time-scope keys from
        level2.py's L2Sem (same verdict code, samples so far); plain rows measured live (level2.py holds them over its
        final window). (values, passes); pass None = not scored (never counted as passed)."""
        import moved_groups as MG
        sim = getattr(self.world, "_s", None)
        sem = getattr(sim, "l2sem", None)
        verd = sem.verdicts() if sem is not None else {}
        rows = {(r.get("key"), r.get("predicate")): r for r in (sem.rows if sem is not None else [])}
        sc = getattr(self.world, "scene", None)
        vals, ps = [], []
        for name, c in zip(MG.row_predicates(self.moved), self.moved["checks"] or [None]):
            r = rows.get((self.moved["key"], name))
            if r is not None:
                if id(r) in verd:
                    ok, v, _ = verd[id(r)]
                else:
                    ok, v = None, None                       # unscored at Level 2: never assumed passed
            elif c is None or sc is None:
                ok, v = None, None
            else:
                sc.sample(self.world.t)
                m = sc.measure(c)
                ok, v = (bool(m.get("pass")) if m.get("pass") is not None else None), m.get("value")
            vals.append(round(v, 5) if isinstance(v, float) else v)
            ps.append(ok)
        return vals, ps

    def check(self, ctx, indices: Optional[list] = None, release: bool = True, settle_s: float = 0.5) -> CheckValues:
        """The check-and-retry gate: (optionally) open and lift every gripper clear, let the scene settle `settle_s`,
        then measure the checks (default: this run's operation group). Raises physics unless a check passes that did
        NOT already pass at the start state."""
        moved = bool(self.moved) and indices is None
        idx = [i for i in (self.group_checks if indices is None else indices) if 0 <= i < len(self.task)]
        if not idx and not moved:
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
        if moved:   # a moved predicate passes only if EVERY row of it passes (history rows latch, start excluded)
            vals, ps = self._moved_now()
            res = {"values": vals, "passes": [p is True for p in ps], "any_pass": any(p is True for p in ps),
                   "all_pass": all(p is True for p in ps) and bool(ps)}
            if not res["all_pass"]:
                raise OpFailure("physics", f"moved predicate {self.moved['predicate']} not met: values {vals}, "
                                           f"passes {ps}")
            return res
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
    ("grasp.fence_scoop", "fence_scoop"), ("place.carry_held", "carry_held"),
    ("mech.screw_in", "screw_in"), ("mech.screw_out", "screw_out"), ("mech.snap", "snap"), ("mech.plug_in", "plug_in"), ("mech.plug_out", "plug_out"), ("mech.hinge", "hinge"),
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
