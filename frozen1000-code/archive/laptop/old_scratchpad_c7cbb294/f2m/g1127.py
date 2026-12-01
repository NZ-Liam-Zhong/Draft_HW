"""g1127.py STAGED OUT.json [STAND=0] : fixer2m goal for 112768bd (fixer2j plan step 5): yellow_bin_1 flat on the free strip of left_shelf
at (-0.509, 0.030), yaw 64 deg (mesh long axis along world y), resting (base on 0.520); part_1/2 stacked flat in its compartment 5 counted
along +y; part_3/4 stacked flat in yellow_bin_2's compartment 1 counted along -y (bin_2 at its authored pose). 1 mm clearances."""
import sys, json, numpy as np
from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
S = Path(sys.argv[1]); t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
B = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
def M(path): return np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(path)))
def pts(path):
    Minv = np.linalg.inv(M(path)); V = []
    for q in Usd.PrimRange(st.GetPrimAtPath(path)):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); V.append((np.c_[P, np.ones(len(P))] @ (M(str(q.GetPath())) @ Minv))[:, :3])
    return np.vstack(V)
chk = {tuple(c["pred_args"]): c for c in tr["success"]["checks"] if c.get("comp_fixer2")}
def comp_centre(part, cont):   # body-frame centre + floor of the ordinal compartment, ordinal resolved with the check's own view_right at pose (R, o)
    b = chk[(part, cont)]["args"]["b"]; return b
P = {}
qb1 = [0, 0, 0.5299, 0.8480]; Rb1 = Rot.from_quat(qb1).as_matrix(); Vb1 = pts(B["yellow_bin_1"]); ob1 = np.array([-0.509, 0.030, 0.520 - (Vb1 @ Rb1.T)[:, 2].min() + 0.0005])
P["yellow_bin_1"] = [*ob1.round(5).tolist(), *qb1]
Mb2 = M(B["yellow_bin_2"]); Rb2 = Mb2[:3, :3].T / np.linalg.norm(Mb2[:3, :3], axis=1); ob2 = Mb2[3, :3]
def place(cont, Rc, oc, parts):
    b = chk[(parts[0], cont)]["args"]["b"]; comps = b["compartments"]; vr = np.array(b["view_right_world"])
    cen = [np.array([(q["xy_ranges"][0] + q["xy_ranges"][2]) / 2, (q["xy_ranges"][1] + q["xy_ranges"][3]) / 2, q["z_range"][0] + 0.005]) for q in comps]
    order = sorted(range(len(comps)), key=lambda i: (Rc @ cen[i] + oc) @ vr); k = order[b["ordinal"] - 1]; c = cen[k]
    z = (Rc @ c + oc)[2]
    for nm in parts:
        V = pts(B[nm]); cc = V.mean(0); ev, E = np.linalg.eigh(np.cov((V - cc).T)); thin = E[:, 0]
        R0 = Rot.from_matrix(M(B[nm])[:3, :3].T / np.linalg.norm(M(B[nm])[:3, :3], axis=1)); tw = R0.apply(thin)
        a = np.cross(tw, [0, 0, 1.0]); s = np.linalg.norm(a); ang = np.arctan2(s, tw[2])
        Ra = (Rot.from_rotvec(a / s * ang) if s > 1e-9 else Rot.identity()) * R0; Q = Ra.apply(V)
        xy = Rc @ c + oc; org = np.array([xy[0], xy[1], 0.0]) - np.r_[Ra.apply(cc)[:2], 0]
        org[2] = z + 0.001 - Q[:, 2].min(); z = org[2] + Q[:, 2].max()
        P[nm] = [*org.round(5).tolist(), *np.round(Ra.as_quat(), 6).tolist()]
        print(nm, cont, "compartment", k + 1, "(ordinal", b["ordinal"], "along", vr.tolist(), ") origin", org.round(4))
place("yellow_bin_1", Rb1, ob1, ["part_1", "part_2"]); place("yellow_bin_2", Rb2, ob2, ["part_3", "part_4"])
json.dump({"poses": P, "joints": {}, "mechanisms": {}, "_fixer2m": "g1127.py: bin_1 on the left_shelf free strip, parts stacked flat"}, open(sys.argv[2], "w"), indent=1)
