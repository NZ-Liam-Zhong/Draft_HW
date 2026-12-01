# diag_grasp.py: level2.py routine (GAP_CTX as routine_gap.py). For $DIAG_OBJS (comma list): object geometry, the
# body under it, and for the planner's grasp candidates which gripper box (palm / pad) hits what at the grasp pose,
# and how much the TCP must rise to clear it. Read-only: no gripper motion. Logs one "DIAGGRASP {...}" line per object.
import json as _json
import os as _os
import sys as _sys

CTX = _json.loads(open(_os.environ["GAP_CTX"]).read())
for _p in (CTX["level2_dir"], CTX["level2gap_dir"], CTX["gap_src"] + "/gap-core/src", CTX["gap_src"]):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import ext_patches as _EP  # noqa: E402
_src = open(_os.path.join(CTX["level2_dir"], "planner_lib.py")).read()
_cut = _src.find("\n_placed = 0\n")
_src = _EP.apply(_src[:_cut] if _cut > 0 else _src, _EP.PLANNER, "planner_lib.py")
exec(compile(_src, "planner_lib.py", "exec"), globals())
import numpy as _np  # noqa: E402


def _boxhits(tp, tq, w, ign):
    out = []
    for i, (c, h, q) in enumerate(gripper_boxes(tp, tq, w)):  # noqa: F821
        hit = world.overlap(c, tuple(x + _M[0] for x in h), q, ignore=ign)  # noqa: F821
        if hit:
            out.append(("palm" if i == 0 else "pad", hit[:3]))
    return out


for n in [x for x in _os.environ.get("DIAG_OBJS", "").split(",") if x]:
    res = {"obj": n}
    try:
        res["resolved"] = bool(resolve_name(n))  # noqa: F821
        res["path"] = world.paths.get(n)  # noqa: F821
        p0, q0 = world.pose(n)  # noqa: F821
        Pw = world_points(n)  # noqa: F821
        lo, hi = Pw.min(0), Pw.max(0)
        res["ext"] = [round(float(x), 4) for x in hi - lo]
        res["zbot"] = round(float(lo[2]), 4)
        res["dynamic"] = n in world.dynamic  # noqa: F821
        ign = ("/World/Doab", obj_path(n))  # noqa: F821
        # support top under the centre: highest z where a thin probe hits something
        ctr = 0.5 * (lo + hi)
        sup = None
        for dz in _np.arange(0.006, -0.012, -0.0005):
            h = world.overlap((float(ctr[0]), float(ctr[1]), float(lo[2]) + float(dz)), (0.003, 0.003, 0.00025), ignore=ign)  # noqa: F821
            if h:
                sup = (round(float(dz), 4), h[:2])
                break
        res["support_top_minus_zbot"] = sup
        cands = grasp_candidates(n)  # noqa: F821
        res["n_cands"] = len(cands)
        res["gdbg"] = _GDBG.get(n)  # noqa: F821
        kinds = {}
        samples = []
        for c in cands[:300]:
            hits = _boxhits(c["tcp"], c["q"], c["w_open"], ign)
            key = c["kind"] + ":" + ("+".join(sorted({b for b, _ in hits})) or "clear")
            kinds[key] = kinds.get(key, 0) + 1
            if hits and len(samples) < 8 and (c["kind"] == "top" or len(samples) < 4):
                need = None
                for r in _np.arange(0.001, 0.031, 0.001):
                    tp2 = (c["tcp"][0], c["tcp"][1], c["tcp"][2] + float(r))
                    if not _boxhits(tp2, c["q"], c["w_open"], ign):
                        need = round(float(r), 3)
                        break
                # pad contact left after the raise: object height above the fingertips
                tips = c["tcp"][2] + (need or 0) - 0.015
                samples.append({"kind": c["kind"], "yaw": round(c["yaw"]), "tcp_z_minus_zbot": round(c["tcp"][2] - float(lo[2]), 4),
                                "w_open": round(c["w_open"], 4), "width": round(c["width"], 4), "hits": hits,
                                "raise_to_clear": need, "contact_above_tips": round(float(hi[2]) - tips, 4)})
            ok, why = grasp_ok(c, ign, (p0, q0), n)  # noqa: F821
            kinds["ok" if ok else "rej:" + why.split(":")[0]] = kinds.get("ok" if ok else "rej:" + why.split(":")[0], 0) + 1
        res["kinds"] = kinds
        res["samples"] = samples
    except Exception as exc:  # noqa: BLE001
        import traceback
        res["error"] = traceback.format_exc()[-800:]
    log("DIAGGRASP " + _json.dumps(res, default=str))  # noqa: F821
