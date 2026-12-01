"""z095_carriers2.py MANIFEST GOAL : put each screw carrier where its threaded_slide joint frame puts it on the host's
goal pose (host * (localPos0, localRot0)); level1.apply_goal leaves carriers where they were built. (fixer2)"""
import json, sys
import numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation as R
from pxr import Usd, UsdPhysics
m = json.load(open(sys.argv[1])); g = json.load(open(sys.argv[2]))
st = Usd.Stage.Open(str(Path(sys.argv[1]).parent / m["stage"]))
P = m["body_poses_xyz_xyzw"]
def T(p): M = np.eye(4); M[:3, :3] = R.from_quat(p[3:7]).as_matrix(); M[:3, 3] = p[:3]; return M
goalw = {"/root/Objects/" + k: T(v) for k, v in g["poses"].items() if not k.startswith("/")}
mech = {d["name"]: d for d in m["mechanisms"]}
for n in ["central_bolt_thread", "central_nut_thread"] + [f"seat_screw_{i}_thread" for i in range(1, 5)]:
    d = mech[n]; host, part = d["bodies"][:2]
    goalw.setdefault(host, T(P[host]))
    rp = d["params"]["rel_pose"]; goalw[part] = goalw[host] @ T(rp["p"] + rp["q"])
    J = UsdPhysics.Joint(st.GetPrimAtPath(f"/root/Mechanisms/{n}/threaded_slide"))
    assert str(J.GetBody0Rel().GetTargets()[0]) == host
    lp = np.array(J.GetLocalPos0Attr().Get(), float); q = J.GetLocalRot0Attr().Get()
    L = np.eye(4); L[:3, :3] = R.from_quat([q.GetImaginary()[0], q.GetImaginary()[1], q.GetImaginary()[2], q.GetReal()]).as_matrix(); L[:3, 3] = lp
    C = goalw[host] @ L
    g["poses"][d["params"]["carrier"]["body"]] = [float(x) for x in C[:3, 3]] + [float(x) for x in R.from_matrix(C[:3, :3]).as_quat()]
    print(n, [round(x, 4) for x in C[:3, 3]])
json.dump(g, open(sys.argv[2], "w"), indent=1)
