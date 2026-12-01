import json, glob, os, sys
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from pxr import Usd, UsdGeom, UsdPhysics
root = os.path.expanduser("~/rss/fixes/E_pkgs")
for pk in sorted(glob.glob(root + "/eval_*")):
    td = next((p for p in (pk + "/task_definition.json", pk + "/original/task_definition.json") if os.path.exists(p)), None)
    usd = pk + "/scene.usda"
    if not td or not os.path.exists(usd):
        continue
    t = json.load(open(td))
    preds = [p for p in ((t.get("success_conditions") or {}).get("all_scene_predicates") or []) if p.get("predicate") == "OnTop"]
    if not preds:
        continue
    st = Usd.Stage.Open(usd)
    bc = UsdGeom.BBoxCache(0, ["default", "proxy", "guide", "render"])
    byname = {}
    for p in st.Traverse():
        byname.setdefault(p.GetName(), p)
    try:
        di = json.load(open(pk + "/doab/doab_info.json"))
        def _walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, dict) and (v.get("asset_root") or v.get("body_prim")):
                        q = st.GetPrimAtPath(v.get("asset_root") or v.get("body_prim"))
                        if q:
                            byname[k] = q
                    else:
                        _walk(v)
        _walk(di)
    except Exception:
        pass
    for pr in preds:
        a, b = pr["args"][:2]
        P = byname.get(b)
        if P is None:
            print("OHSCAN", os.path.basename(pk), a, b, "no prim"); continue
        cols = [q for q in Usd.PrimRange(P) if q.HasAPI(UsdPhysics.CollisionAPI)]
        boxes = []
        for q in cols:
            r = bc.ComputeWorldBound(q).ComputeAlignedRange()
            if not r.IsEmpty():
                boxes.append((list(r.GetMin()), list(r.GetMax())))
        if not boxes:
            r = bc.ComputeWorldBound(P).ComputeAlignedRange(); boxes = [(list(r.GetMin()), list(r.GetMax()))]
        lo = [min(x[0][k] for x in boxes) for k in range(3)]; hi = [max(x[1][k] for x in boxes) for k in range(3)]
        cols_tops = []
        for i in range(9):
            for j in range(9):
                x = lo[0] + (hi[0] - lo[0]) * (i + 0.5) / 9; y = lo[1] + (hi[1] - lo[1]) * (j + 0.5) / 9
                tops = sorted({round(bx[1][2], 3) for bx in boxes if bx[0][0] <= x <= bx[1][0] and bx[0][1] <= y <= bx[1][1]}, reverse=True)
                if len(tops) > 1 and tops[0] - tops[-1] > 0.02:
                    cols_tops.append(tuple(tops[:3]))
        flag = len(cols_tops) >= 3
        common = sorted(set(cols_tops), key=lambda t: -cols_tops.count(t))[:2]
        print("OHSCAN", os.path.basename(pk), a, b, "aabb_top=%.4f" % hi[2], "n_boxes=%d" % len(boxes), "overhang_cols=%d" % len(cols_tops), "tops=", common, "OVERHANG" if flag else "ok")
app.close()
