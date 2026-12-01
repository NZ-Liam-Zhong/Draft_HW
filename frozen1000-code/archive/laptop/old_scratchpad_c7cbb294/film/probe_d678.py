# probe: log the geometry the push-in routine needs (no motion)
import numpy as np
def R(v): return [round(float(x), 4) for x in v]
for p in ("/root/Robots/base", "/root/Robots/base/base", "/root/Robots/base/lid"):
    try: log("pose", p, *[R(x) for x in world.pose(p)])
    except Exception as e: log("pose err", p, repr(e))
try:
    lo, hi = world.bbox("/root/Robots/base/base"); log("case base bbox", R(lo), R(hi))
    lo, hi = world.bbox("/root/Robots/base/lid"); log("case lid bbox", R(lo), R(hi))
except Exception as e: log("bbox err", repr(e))
P = np.asarray(world.points("plastic_bag_1")); log("bag pts", len(P), "min", R(P.min(0)), "max", R(P.max(0)), "median", R(np.median(P, 0)))
for k in range(4):
    for s in ("top", "bottom"):
        try: log("strip", s, k, *[R(x) for x in world.pose(f"/root/Mechanisms/bag_seal_1/{s}_{k}")])
        except Exception as e: pass
log("names", [n for n in world.names() if "box" in n or "bag" in n or "case" in n][:30])
log("tcp g0", R(grippers[0].tcp()[0]), "g1", R(grippers[1].tcp()[0]) if len(grippers) > 1 else None)
