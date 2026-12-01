import json, sys, numpy as np
from scipy.spatial.transform import Rotation as R
d = json.load(open(sys.argv[1])); g = json.load(open(sys.argv[2]))["poses"]
for b, f in d["final"].items():
    n = b.split("/")[-2].replace("asset_", "")
    if n not in g: continue
    s = np.array(d["series"][b]); M = R.from_quat(f[3:]).as_matrix()
    print(n, "final", np.round(f[:3], 4).tolist(), "goal", g[n][:3], "tilt deg %.1f" % np.degrees(np.arccos(np.max(np.abs(M[2, :])))), "moved mm", int(1000 * np.linalg.norm(s[-1] - s[0])))
