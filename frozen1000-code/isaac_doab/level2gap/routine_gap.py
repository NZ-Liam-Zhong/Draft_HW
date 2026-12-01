# routine_gap.py: level2.py routine that executes a graph-as-policy workflow (deterministic, no LLM).
# level2.py exec's this file with the routine globals (grippers, g, world, log, yaw_quat, quat_yaw_deg, math, STROKE).
# $GAP_CTX names a JSON file: workflow dir, gap source, task checks, the group's checks, Level 1 goal, output dir.
# Loads planner_lib.py's functions (not its PLAN loop) and primitives.py, builds the Isaac connector and calls
# gap.execute on THIS thread (the physics thread). Writes <out>/gap_nodes.json and logs one "GAPRESULT {...}" line.
import json as _json
import os as _os
import sys as _sys
import time as _time

CTX = _json.loads(open(_os.environ["GAP_CTX"]).read())
for _p in (CTX["level2_dir"], CTX["level2gap_dir"], CTX["gap_src"] + "/gap-core/src", CTX["gap_src"]):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)

_LOGBUF = []
_log0 = log  # noqa: F821  (routine global)


def log(*m):  # noqa: F811
    _LOGBUF.append(" ".join(map(str, m)))
    _log0(*m)


import ext_patches as _EP  # noqa: E402  (level2gap-only source patches; shared files unchanged)
_src = open(_os.path.join(CTX["level2_dir"], "planner_lib.py")).read()
_cut = _src.find("\n_placed = 0\n")
_src = _EP.apply(_src[:_cut] if _cut > 0 else _src, _EP.PLANNER, "planner_lib.py")
exec(compile(_src, "planner_lib.py", "exec"), globals())
import types as _types  # noqa: E402
_ppath = _os.path.join(CTX["level2_dir"], "primitives.py")
P = _types.ModuleType("primitives")
P.__file__ = _ppath
exec(compile(_EP.apply(open(_ppath).read(), _EP.PRIMITIVES, "primitives.py"), _ppath, "exec"), P.__dict__)
_sys.modules["primitives"] = P
_PRIM = P   # for patched planner code: planner_lib's pick_place shadows `P` with a points array
import gap_connector as GC  # noqa: E402

_op = GC.IsaacOperator(globals(), CTX, _LOGBUF)
_conn = GC.IsaacConnector(_op)
_res = {"workflow": CTX["workflow"], "group": CTX.get("group"), "t_start": round(world.t, 3)}  # noqa: F821
# checks of the group that ALREADY pass before any action: they demonstrate nothing, so they cannot make this
# operation pass (verify.check ignores them; run_gap.py and rescore_loose.py exclude them)
try:
    _v0, _p0 = _op._measure(CTX.get("group_checks") or [])
    _op.pre_passed = {i for i, p in zip(CTX.get("group_checks") or [], _p0) if p}
except Exception as _exc:  # noqa: BLE001
    _op.pre_passed = set()
    log(f"pre-pass measure failed: {_exc}")
_res["pre_passed"] = sorted(_op.pre_passed)
_parked = [gr.palm_stats.get("steps", 0) for gr in grippers]  # noqa: F821
if _op.pre_passed and set(CTX.get("group_checks") or []) <= _op.pre_passed:
    _res.update(exit_status="failure", label="start_trivial",
                detail="every check of the group already passes at the start state: nothing to demonstrate")
elif any(_parked):
    # the harness's parked start pose already touches the scene: the run is invalid before the graph starts
    _res.update(exit_status="failure", label="guard", detail="palm contact at the parked start pose",
                parked_palm_steps=_parked)
else:
    from gap.runtime.execute import execute as _execute
    _t0 = _time.time()
    _er = None
    try:
        _er = _execute(CTX["workflow"], _conn, skills=[], inputs={"group": CTX.get("group")},
                       trace_dir=_os.path.join(CTX["out"], "gap_trace"), checkpoints="off", max_node_workers=1)
    finally:
        _res["wall_s"] = round(_time.time() - _t0, 1)
        _res["nodes"] = _op.nodes
        _fails = [n for n in _op.nodes if n.get("ok") is False]
        if _er is not None:
            _res["exit_status"] = _er.exit_status
            _res["success"] = bool(_er.success)
            if _er.error is not None:
                _res["error"] = f"{type(_er.error).__name__}: {_er.error}"[:800]
        else:
            _res["exit_status"] = "budget"
        # the operation's failure label: the last failing node (the last retry's reason)
        if not _res.get("success"):
            # the operation's label: the last failure that is not a graph-level error (an appended template try
            # that does not fit the scene must not hide the real failure class)
            _real = [n for n in _fails if n.get("label") != "graph"]
            _last = (_real or _fails)[-1] if _fails else None
            _res["label"] = _last["label"] if _last else ("graph" if _res.get("error") else "physics")
            _res["detail"] = (_last or {}).get("detail") or _res.get("error") or "graph ended in failure"
        _res["t_end"] = round(world.t, 3)  # noqa: F821
        open(_os.path.join(CTX["out"], "gap_nodes.json"), "w").write(_json.dumps(_res, indent=1, default=str))
        log("GAPRESULT " + _json.dumps({k: _res.get(k) for k in ("exit_status", "success", "label", "detail")},
                                       default=str))
if "nodes" not in _res:
    open(_os.path.join(CTX["out"], "gap_nodes.json"), "w").write(_json.dumps(_res, indent=1, default=str))
    log("GAPRESULT " + _json.dumps({k: _res.get(k) for k in ("exit_status", "label", "detail")}, default=str))
for _gr in grippers:  # noqa: F821  (collision-checked final lift; level2.py then parks the grippers)
    _op._safe_move(_gr, (0.0, 0.0, 0.05), speed=0.05)
world.run_until_done()  # noqa: F821
