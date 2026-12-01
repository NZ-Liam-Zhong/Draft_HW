"""z095_carriers.py MANIFEST GOAL : add screw carriers to a Level 1 goal so they move with their moved hosts
(level1.apply_goal moves the host but leaves its mechanism carrier where it was built: the bolt's carrier was left 0.43 m
away and tore the joints). carrier_goal = host_goal * host_start^-1 * carrier_start. (fixer2)"""
import json, sys
import numpy as np
from scipy.spatial.transform import Rotation as R
m = json.load(open(sys.argv[1])); g = json.load(open(sys.argv[2])); P = dict(m["body_poses_xyz_xyzw"])
from pxr import Usd, UsdGeom
from pathlib import Path
st = Usd.Stage.Open(str(Path(sys.argv[1]).parent / m["stage"])); xc = UsdGeom.XformCache()
for d in m["mechanisms"]:
    car = ((d.get("params") or {}).get("carrier") or {}).get("body")
    if car:
        M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(car))).T
        P[car] = [float(x) for x in M[:3, 3]] + [float(x) for x in R.from_matrix(M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0)).as_quat()]
def T(p): M = np.eye(4); M[:3, :3] = R.from_quat(p[3:7]).as_matrix(); M[:3, 3] = p[:3]; return M
def un(M): return [float(x) for x in M[:3, 3]] + [float(x) for x in R.from_matrix(M[:3, :3]).as_quat()]
goalw = {}
for k, v in g["poses"].items(): goalw["/root/Objects/" + k] = T(v)
mech = {d["name"]: d for d in m["mechanisms"]}
order = ["central_bolt_thread", "central_nut_thread"] + [f"seat_screw_{i}_thread" for i in range(1, 5)]
for n in order:
    d = mech[n]; host, part = d["bodies"][:2]
    if host not in goalw:
        goalw[host] = T(P[host])          # host not moved by the goal
    rp = d["params"]["rel_pose"]; goalw[part] = goalw[host] @ T(rp["p"] + rp["q"])   # where level1 puts the seated part
    car = d["params"]["carrier"]["body"]
    rel = np.linalg.inv(T(P[host])) @ T(P[car])
    g["poses"][car] = [round(x, 6) for x in un(goalw[host] @ rel)]
    print(n, "host", host.split("/")[-1], "carrier ->", [round(x, 4) for x in g["poses"][car][:3]])
json.dump(g, open(sys.argv[2], "w"), indent=1)
