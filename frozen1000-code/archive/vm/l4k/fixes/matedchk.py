# world position of each snap's mated pose (descriptor rel_pose composed with part a's world pose; /root = world)
# vs the start pose of the part currently seated in the same socket (the old toner)
import json, sys
import numpy as np
def qrot(q, v):
    x, y, z, w = q; u = np.array([x, y, z]); v = np.asarray(v, float)
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)
for tag in ("shipped", "staged"):
    try: m = json.load(open(f"{sys.argv[1]}/{tag}/isaac/manifest.json"))
    except Exception as e: print(tag, "no manifest"); continue
    bp = m["body_poses_xyz_xyzw"]; snaps = [x for x in m["mechanisms"] if x["type"] == "snap" and "toner" in x["name"]]
    for x in snaps:
        a, b = x["bodies"]; rel = x["params"]["rel_pose"]["p"]
        pa = bp.get(a, [0, 0, 0, 0, 0, 0, 1])
        w = np.asarray(pa[:3]) + qrot(pa[3:], rel)
        print(tag, x["name"], x["initial_state"], "a=", a, "mated world", np.round(w, 3), "b start", np.round(bp[b][:3], 3))
