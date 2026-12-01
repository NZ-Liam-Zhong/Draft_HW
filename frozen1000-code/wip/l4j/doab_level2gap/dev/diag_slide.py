# diag_slide.py: slide_to_edge on $DIAG_OBJ, then geometry and edge-pinch blockers
import json as _json, os as _os, sys as _sys
_sys.path[:0] = [_os.path.expanduser("~/rss/isaac_doab/level2"), _os.path.expanduser("~/rss/l2gap_dev/code")]
import numpy as np  # noqa: E402
import primitives as P  # noqa: E402
import mech_prims as MP  # noqa: E402
o = _os.environ.get("DIAG_OBJ", "membrane")
path = world.paths.get(o, o)  # noqa: F821
pts0 = np.asarray(world.points(o))  # noqa: F821
_lo, _hi = pts0.min(0), pts0.max(0)
_c = 0.5 * (_lo + _hi)
_sup = {}
for _h in world.overlap((float(_c[0]), float(_c[1]), float(_lo[2]) - 0.003), (0.004, 0.004, 0.002), ignore=("/World/Doab", path)):  # noqa: F821
    try:
        _sup[_h] = {"bbox": [list(map(lambda v: round(v, 4), x)) for x in world.bbox(_h)],  # noqa: F821
                    "world_aabb": [list(map(lambda v: round(v, 4), x)) for x in MP.world_aabb(world, _h)]}  # noqa: F821
    except Exception as e:  # noqa: BLE001
        _sup[_h] = str(e)
r = MP.slide_to_edge(g, world, o, overhang=float(_os.environ.get("DIAG_OVER", "0.03")))  # noqa: F821
pts = np.asarray(world.points(o))  # noqa: F821
out = {"slide": {k: r.get(k) for k in ("status", "reason", "moved")}, "before": [pts0.min(0).round(4).tolist(), pts0.max(0).round(4).tolist()],
       "after": [pts.min(0).round(4).tolist(), pts.max(0).round(4).tolist()], "local_extent": world.local_extent(o), "support": _sup}  # noqa: F821
for nm in ("keyboard_base",):
    try:
        out[nm] = [list(map(lambda v: round(v, 4), x)) for x in world.bbox(nm)]  # noqa: F821
    except Exception as e:  # noqa: BLE001
        out[nm] = str(e)
blk = {}
n = 0
for tcp, qq, w_open, th, u in P._pinch_candidates(world, path):  # noqa: F821
    n += 1
    for h in P._hits(world, tcp, qq, w_open, (path,)):  # noqa: F821
        k = h.split("/")[-2] if h.count("/") > 2 else h
        blk[k] = blk.get(k, 0) + 1
    if not P._clear(world, tcp, qq, 0.0, (), palm_only=True):  # noqa: F821
        blk["PALM"] = blk.get("PALM", 0) + 1
out["pinch_candidates"] = n
out["thickness_used"] = th if n else None
out["blockers"] = sorted(blk.items(), key=lambda x: -x[1])[:6]
log("DIAGSLIDE " + _json.dumps(out, default=str))  # noqa: F821
