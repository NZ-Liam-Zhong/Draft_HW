# bagfit.py <goal_in.json> <goal_out.json> bag:start.npy:goal.npy ... : rigid (Kabsch) fit start->goal points; bag pose = fit (bag prim at identity)
# writes goal without deformable_points, with bag poses
import json, sys, numpy as np
from scipy.spatial.transform import Rotation as R
g = json.load(open(sys.argv[1])); g.pop("deformable_points", None)
for spec in sys.argv[3:]:
    b, s, t = spec.split(":"); S, T = np.load(s), np.load(t)
    A, B = S - S.mean(0), T - T.mean(0)
    U, _, Vt = np.linalg.svd(A.T @ B); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    Rot = Vt.T @ D @ U.T; tr = T.mean(0) - Rot @ S.mean(0)
    res = np.linalg.norm(S @ Rot.T + tr - T, axis=1)
    print(b, "rot_deg", round(np.degrees(np.linalg.norm(R.from_matrix(Rot).as_rotvec())), 2), "t", np.round(tr, 4), "resid med/max mm", round(1e3*np.median(res), 2), round(1e3*res.max(), 2))
    g.setdefault("poses", {})[b] = list(map(float, tr)) + list(map(float, R.from_matrix(Rot).as_quat()))
json.dump(g, open(sys.argv[2], "w"), indent=1)
