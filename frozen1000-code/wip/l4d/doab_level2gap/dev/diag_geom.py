# diag_geom.py: AABBs ($DIAG_OBJS), membrane-style support analysis, overlaps above/below each object.
import json as _json, os as _os, sys as _sys
CTX = _json.loads(open(_os.environ["GAP_CTX"]).read())
for _p in (CTX["level2_dir"], CTX["level2gap_dir"]):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import numpy as _np
import mech_prims as _MP
out = {}
for n in [x for x in _os.environ.get("DIAG_OBJS", "").split(",") if x]:
    r = {}
    try:
        path = world.paths.get(n, n)  # noqa: F821
        r["path"] = path
        try:
            pts = _np.asarray(world.points(n))  # noqa: F821
            r["pts_lo"], r["pts_hi"] = [round(float(x), 4) for x in pts.min(0)], [round(float(x), 4) for x in pts.max(0)]
            r["npts"] = len(pts)
        except Exception as e:  # noqa: BLE001
            r["pts_err"] = str(e)[:100]
        lo, hi = _MP.world_aabb(world, n)  # noqa: F821
        r["aabb"] = [[round(x, 4) for x in lo], [round(x, 4) for x in hi]]
        if "pts_lo" in r:
            lo, hi = r["pts_lo"], r["pts_hi"]
        c = [(a + b) / 2 for a, b in zip(lo, hi)]
        h = [max(0.001, (b - a) / 2) for a, b in zip(lo, hi)]
        r["below"] = world.overlap((c[0], c[1], lo[2] - 0.003), (h[0] * 0.9, h[1] * 0.9, 0.002), ignore=("/World/Doab", path))[:8]  # noqa: F821
        r["above"] = world.overlap((c[0], c[1], hi[2] + 0.004), (h[0] * 0.9, h[1] * 0.9, 0.003), ignore=("/World/Doab", path))[:8]  # noqa: F821
        r["below_aabbs"] = {}
        for b in r["below"][:5]:
            try:
                l2, h2 = _MP.world_aabb(world, b)  # noqa: F821
                r["below_aabbs"][b] = [[round(x, 4) for x in l2], [round(x, 4) for x in h2]]
            except Exception as e:  # noqa: BLE001
                r["below_aabbs"][b] = str(e)[:80]
    except Exception as e:  # noqa: BLE001
        r["err"] = str(e)[:300]
    out[n] = r
log("DIAGGEOM " + _json.dumps(out, default=str))  # noqa: F821
