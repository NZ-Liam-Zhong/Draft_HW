# diag_pinch.py: level2.py routine (GAP_CTX as routine_gap.py). 019fea70 g1: slide the membrane to the edge
# (overhang $DP_OVER), then for every edge-pinch candidate report which box (palm / pad+ / pad-) hits which collider in
# each clearance check, plus alternative pose families (fingers tilted between horizontal and the droop direction).
# Read-only after the slide (no grip). Logs "DIAGPINCH {...}" lines.
import json as _json
import os as _os
import sys as _sys
import math as _math

CTX = _json.loads(open(_os.environ["GAP_CTX"]).read())
for _p in (CTX["level2_dir"], CTX["level2gap_dir"], CTX["gap_src"] + "/gap-core/src", CTX["gap_src"]):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
_LOGBUF = []
import ext_patches as _EP  # noqa: E402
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
_PRIM = P
import gap_connector as GC  # noqa: E402
import numpy as np  # noqa: E402

_op = GC.IsaacOperator(globals(), CTX, _LOGBUF)
W = world  # noqa: F821
N = "membrane"
path = W.paths.get(N, N)


def out(**k):
    log("DIAGPINCH " + _json.dumps(k, default=str))  # noqa: F821


def boxhits(tcp, q, w, ign, palm_only=False):
    r = {}
    for nm, (c, h, qq) in zip(("palm", "padA", "padB"), P._boxes(tcp, q, w)):
        if palm_only and nm != "palm":
            continue
        hh = W.overlap(c, h, qq, ignore=("/World/Doab",) + tuple(ign))
        if hh:
            r[nm] = [x.split("/")[-2] + "/" + x.split("/")[-1] for x in hh[:3]]
    return r


def evalc(tcp, q, w_open, th, u):
    c1 = boxhits(tcp, q, w_open, (path,))
    c2 = boxhits(tcp, q, 0.0, (), palm_only=True)
    c3 = boxhits(tcp, q, th + 0.002, (path,))
    sw = None
    if not (c1 or c2 or c3):
        pre = P._add(tcp, P._mul(u, 0.05))
        sw = P._sweep_clear(W, pre, q, tcp, q, w_open, (path,))
    return c1, c2, c3, sw


pts0 = np.asarray(W.points(N))
out(stage="start", n=len(pts0), lo=pts0.min(0).round(4).tolist(), hi=pts0.max(0).round(4).tolist())
over = float(_os.environ.get("DP_OVER", "0.025"))
try:
    r = _op.slide_to_edge(None, N, 0, over, 8.0)
    out(stage="slide", res=str(r)[:400])
except Exception as exc:  # noqa: BLE001
    out(stage="slide", error=str(exc)[:400])
W.wait(0.5)
pts = np.asarray(W.points(N))
out(stage="after", lo=pts.min(0).round(4).tolist(), hi=pts.max(0).round(4).tolist())
# what is under / around the membrane: supports (colliders a thin probe hits just below points)
sup = {}
for i in range(0, len(pts), max(1, len(pts) // 60)):
    p = pts[i]
    hh = W.overlap((float(p[0]), float(p[1]), float(p[2]) - 0.004), (0.002, 0.002, 0.002), ignore=("/World/Doab", path))
    for x in hh:
        sup[x] = sup.get(x, 0) + 1
out(stage="support", sup=sup)
for b in list(sup)[:6]:
    try:
        import mech_prims as MP
        lo, hi = MP.world_aabb(W, b)
        out(stage="aabb", body=b, lo=[round(float(v), 4) for v in lo], hi=[round(float(v), 4) for v in hi])
    except Exception as exc:  # noqa: BLE001
        out(stage="aabb", body=b, error=str(exc)[:200])

# 1) the connector's own candidates
summ = {}
ok = 0
k = 0
for tcp, q, w_open, th, u in _op._pinch_pts(N):
    c1, c2, c3, sw = evalc(tcp, q, w_open, th, u)
    key = "c1:" + "+".join(sorted(c1)) + "|c2:" + "+".join(sorted(c2)) + "|c3:" + "+".join(sorted(c3))
    summ[key] = summ.get(key, 0) + 1
    if not (c1 or c2 or c3) and sw:
        ok += 1
    if k < 14 or (k % 6 == 0):
        out(stage="cand", k=k, tcp=[round(v, 4) for v in tcp], u=[round(v, 3) for v in u], th=round(th, 4),
            w=round(w_open, 4), c1=c1, c2=c2, c3=c3, sweep=sw)
    k += 1
out(stage="cand_summary", n=k, ok=ok, kinds=summ)

# 2) alternative families: from each edge point of the connector's candidates, tilt the finger axis between the
# horizontal outward direction (tilt 0) and straight down (90), jaw axis perpendicular in the vertical plane
seen = set()
alt = {}
alt_ok = []
for tcp, q, w_open, th, u in _op._pinch_pts(N):
    E = P._add(tcp, P._mul(u, -0.0))
    key = tuple(round(v, 3) for v in u[:2])
    if key in seen:
        continue
    seen.add(key)
    h = np.array([u[0], u[1], 0.0])
    if np.linalg.norm(h) < 1e-3:
        continue
    h = h / np.linalg.norm(h)
    for tilt in (0, 10, 20, 30, 45, 60):
        t = _math.radians(tilt)
        uu = tuple(float(v) for v in (h * _math.cos(t) + np.array([0, 0, -1.0]) * _math.sin(t)))
        side = tuple(float(v) for v in np.cross(h, [0, 0, 1.0]))
        Y = P._norm(P._cross(uu, side))
        for dz in (0.0, -0.004, -0.008):
            for sg in (1.0, -1.0):
                YY = P._mul(Y, sg)
                X = P._norm(P._cross(YY, uu))
                qq = P._quat_from_cols(X, YY, uu)
                tp = P._add(tcp, (0.0, 0.0, dz))
                c1, c2, c3, sw = evalc(tp, qq, w_open, th, uu)
                kk = f"tilt{tilt}:" + ("ok" if not (c1 or c2 or c3) and sw else
                                        "c1:" + "+".join(sorted(c1)) + "|c2:" + "+".join(sorted(c2)) + "|c3:" + "+".join(sorted(c3)) + ("|sweep" if sw is False else ""))
                alt[kk] = alt.get(kk, 0) + 1
                if not (c1 or c2 or c3) and sw and len(alt_ok) < 12:
                    alt_ok.append(dict(tilt=tilt, dz=dz, sg=sg, tcp=[round(v, 4) for v in tp], u=[round(v, 3) for v in uu]))
                if (c1 or c3) and len(alt) < 40 and tilt in (0, 30):
                    out(stage="altcand", tilt=tilt, dz=dz, sg=sg, tcp=[round(v, 4) for v in tp], c1=c1, c2=c2, c3=c3)
out(stage="alt_summary", kinds=alt, ok=alt_ok)
# droop profile: membrane points within 40 mm of the lowest edge, z vs outward distance
try:
    zmin = float(pts[:, 2].min())
    low = pts[pts[:, 2] < zmin + 0.02]
    out(stage="droop", zmin=round(zmin, 4), zmax=round(float(pts[:, 2].max()), 4), n_low=int(len(low)),
        low_ctr=low.mean(0).round(4).tolist() if len(low) else None)
except Exception as exc:  # noqa: BLE001
    out(stage="droop", error=str(exc)[:200])
world.run_until_done()  # noqa: F821
