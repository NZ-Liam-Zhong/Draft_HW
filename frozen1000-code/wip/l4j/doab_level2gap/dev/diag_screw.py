# diag_screw.py: level2.py routine (no motion). For each screw in $DIAG_SCREWS, report why primitives'
# _plan_screw_grasp finds no grasp: head geometry (radius, length, proud height above the seat), and per tilt the
# number of azimuths whose palm / pads (grip width) / approach (open width) are clear, with the blocking bodies.
import json as _json
import os as _os
import sys as _sys
_sys.path.insert(0, _os.path.expanduser("~/rss/isaac_doab/level2"))
import primitives as P  # noqa: E402

out = {}
for name in _os.environ.get("DIAG_SCREWS", "").split(","):
    if not name:
        continue
    try:
        sc = P.find_screw(world, name)  # noqa: F821
    except Exception as exc:  # noqa: BLE001
        out[name] = {"error": str(exc)}
        continue
    geo = P._ScrewGeo(world, sc)  # noqa: F821
    pa, qa = world.pose(sc.a)  # noqa: F821
    seat = P._add(pa, P._rot(qa, tuple(sc.rel["p"])))
    proud = P._dot(P._sub(geo.head, seat), geo.axis)
    ign = (sc.b,)
    w_grip, w_open = 2 * geo.r + 0.001, min(0.085, 2 * geo.r + 0.02)
    dmax = min(geo.length * 0.8, 0.012)
    rows = []
    for th_deg in (0, 15, 30, 45, 60, 75, 90):
        th = P.math.radians(th_deg)
        cnt = {"palm": 0, "pads": 0, "open": 0}
        blk = {}
        for k in range(24):
            phi = P.math.radians(15 * k)
            for d in (dmax, max(0.0015, dmax / 2)):
                tcp, q = geo.pose(phi, th, d)
                pal = P._clear(world, tcp, q, w_grip, ign, palm_only=True)  # noqa: F821
                pad = P._clear(world, tcp, q, w_grip, ign)  # noqa: F821
                opn = P._clear(world, tcp, q, w_open, ign)  # noqa: F821
                cnt["palm"] += pal
                cnt["pads"] += pad
                cnt["open"] += opn
                if not pad:
                    for h in P._hits(world, tcp, q, w_grip, ign):  # noqa: F821
                        b = h.split("/")[-2] if h.count("/") > 2 else h
                        blk[b] = blk.get(b, 0) + 1
        rows.append({"tilt": th_deg, **cnt, "of": 48, "blockers": sorted(blk.items(), key=lambda x: -x[1])[:4]})
    out[name] = {"state": sc.state, "r_mm": round(geo.r * 1000, 2), "len_mm": round(geo.length * 1000, 2),
                 "proud_mm": round(proud * 1000, 2), "axis": [round(v, 3) for v in geo.axis],
                 "body": sc.b, "part": sc.a, "rows": rows}
log("DIAGSCREW " + _json.dumps(out))  # noqa: F821
