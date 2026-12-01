# fixer1al: CPU-only scan of the DEPLOYED fold (isaac_pack_new.py _fold_volume, source extracted verbatim at run time) on a twin npz.
# foldscan.py PACKER NPZ "b,a,xm" ...   -> one JSON line per spec (report + folded thickness)
import sys, json, math, re, textwrap, numpy as np
src = open(sys.argv[1]).read().split("\n")
i0 = next(i for i, l in enumerate(src) if l.strip().startswith("def _fold_volume("))
ind = len(src[i0]) - len(src[i0].lstrip())
i1 = next(i for i in range(i0 + 1, len(src)) if src[i].strip() and (len(src[i]) - len(src[i].lstrip())) <= ind)
code = textwrap.dedent("\n".join(src[i0:i1]))
d = np.load(sys.argv[2]); R = d["vertices"].astype(float); T = d["tets"].astype(int)
class _A:
    def __init__(s, v): s.v = v
    def Get(s): return s.v
class _P:
    def GetAttribute(s, n):
        return _A(T.ravel().tolist()) if n in ("omniphysics:restTetVtxIndices", "tetVertexIndices") else _A(R.tolist())
class _S:
    def GetPrimAtPath(s, p): return _P()
class _Pre:
    def deformable_of(s, it): return it
    def deform_points(s, p): return R.copy()
ns = {"np": np, "math": math, "stage": _S(), "pre": _Pre(), "res": {}}
exec(code, ns)
for spec in sys.argv[3:]:
    b, a, xm = map(float, spec.split(","))
    rs = {"mode": "fold", "axis_rest": [1, 0, 0], "up_rest": [0, 0, 1], "hinge_from_min_end_m": [b, a], "mirror_from_min_end_m": xm,
          "gap_m": float(__import__("os").environ.get("GAP","0.002")), "over": __import__("os").environ.get("OVER","top"), "planar": True, **({"hinge_in_stack": True, "hinge_margin_m": float(__import__("os").environ.get("HM","0"))} if __import__("os").environ.get("FLAT") else {})}
    try:
        N, rep = ns["_fold_volume"]("w", rs); err = None
    except Exception as e:
        rep = ns["res"].get("reshape", {}).get("w", {}); err = str(e); N = None
    out = {"spec": spec, "err": err, **{k: rep.get(k) for k in ("edge_ratio_min", "edge_ratio_max", "tet_J_min", "tet_J_max", "volume_ratio",
           "self_intersections", "vertices_inside_other_tets", "layer_gap_min_m", "extent_m")}}
    print(json.dumps(out), flush=True)
    if N is not None: np.save(sys.argv[2].replace(".npz", "") + f"_fold_{__import__("os").environ.get("OVER","top")}{"_flat" if __import__("os").environ.get("FLAT") else ""}_{spec}.npy", N)
