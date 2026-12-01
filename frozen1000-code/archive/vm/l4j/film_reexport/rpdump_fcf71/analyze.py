# analyze.py <res dir>: for each arm's last interpenetration dump, where are the inside film points (item frame) and
# their signed distance to each collider OBB (negative = inside that solid). Run with robosimstudio .venv python -I.
import sys, json, glob, os, numpy as np
def qmat(q):
    x, y, z, w = np.asarray(q, float) / (np.linalg.norm(q) or 1.0)
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
for arm in sorted(glob.glob(sys.argv[1] + "/*/dump")):
    ts = sorted(glob.glob(arm + "/test_*.json"))
    if not ts: print(arm, "no dump"); continue
    t = json.load(open(ts[-1])); F = np.load(ts[-1].replace("test_", "film_").replace(".json", ".npy"))
    print("==", arm, "tests", len(ts), "item", t["item"], "n", t["n"], "body", t["body"])
    R = qmat(t["pose_q"]); fp = np.array(t["pose_p"])
    for i in t["inside_idx"]:
        x = F[i]; L = (x - fp) @ R; ds = []
        for lo, hi, p, q in t["obbs"]:
            xl = (x - np.array(p)) @ qmat(q); c = (np.array(lo) + np.array(hi)) / 2; h = (np.array(hi) - np.array(lo)) / 2
            d = np.abs(xl - c) - h; ds.append(float(np.linalg.norm(np.maximum(d, 0)) + min(d.max(), 0)))
        k = int(np.argmin(ds))
        print(f"  v{i} local_mm {np.round(L*1e3,2)} nearest_obb {k} sdf_mm {ds[k]*1e3:.2f}")
    print("  obbs (lo,hi mm in own frame):", [(np.round(np.array(o[0])*1e3,1).tolist(), np.round(np.array(o[1])*1e3,1).tolist()) for o in t["obbs"]])
