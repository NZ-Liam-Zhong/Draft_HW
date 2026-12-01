"""census_an.py: volume deformables in 71 to_gcp bundles: export start vs rest (Isaac's parse rescale) + goals writing them."""
import glob, json, os, sys
import numpy as np
from pxr import Usd

out = {}
for f in sorted(glob.glob("census/usda/*.usda")):
    sid = os.path.basename(f)[:-5]
    st = Usd.Stage.Open(f)
    bodies = {}
    for p in st.Traverse():
        if p.GetTypeName() != "TetMesh":
            continue
        lo = p.GetMetadata("apiSchemas")
        api = [str(x) for x in (list(lo.prependedItems) + list(lo.explicitItems)) ] if lo else []
        if "OmniPhysicsVolumeDeformableSimAPI" not in api:
            continue
        P = np.asarray(p.GetAttribute("points").Get(), float)
        R = np.asarray(p.GetAttribute("omniphysics:restShapePoints").Get(), float)
        bind = any(a.startswith("OmniPhysicsDeformablePoseAPI") for a in api)
        s = float((P.max(0) - P.min(0)).max() / (R.max(0) - R.min(0)).max())
        bodies[p.GetName()] = {"path": str(p.GetPath()), "n": len(P), "parse_scale": round(s, 4),
                               "vol_factor": round(s ** 3, 4), "has_bind": bind}
    goals = {}
    for g in glob.glob(f"census/goal/{sid}/doability/goal.json") + glob.glob(f"census/staged/{sid}/*.json"):
        try:
            gd = json.load(open(g))
        except Exception:
            continue
        dp = [k for k in (gd.get("deformable_points") or {}) if k in bodies]
        if dp:
            goals[g.split("/")[1] + ":" + os.path.basename(g)] = dp
    out[sid] = {"bodies": bodies, "goal_writes_volume": goals}
json.dump(out, open("census/census.json", "w"), indent=1)
start_aff = {s: {b: v["parse_scale"] for b, v in d["bodies"].items() if abs(v["parse_scale"] - 1) > 0.005} for s, d in out.items()}
start_aff = {s: v for s, v in start_aff.items() if v}
goal_aff = {s: d["goal_writes_volume"] for s, d in out.items() if d["goal_writes_volume"]}
print("volume scenes", len(out), "bodies", sum(len(d["bodies"]) for d in out.values()))
print("export start rescaled >0.5%:", len(start_aff)); [print("  ", s, v) for s, v in start_aff.items()]
print("goal writes a volume body:", len(goal_aff)); [print("  ", s, v) for s, v in goal_aff.items()]
