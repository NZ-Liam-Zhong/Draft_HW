# flatgoal.py usda base_goal.json out_dir zbot bag:xc,yc,yaw_deg[:item,item..] ...
# fg1: place a bag FLAT (its export start shape, which is its flat as-built rest on the tray) at (xc,yc) with film bottom at zbot,
# yaw about z; bag xform pose moved by the same rigid transform; its items put flat (identity orientation) at the bag centre
# (isaac_pack's grid then lays them out inside the bag). Writes goal.json + <bag>_points.npy.
import sys, json, os, numpy as np
from pxr import Usd, UsdGeom
from scipy.spatial.transform import Rotation as R
st = Usd.Stage.Open(sys.argv[1]); g = json.load(open(sys.argv[2])); d = sys.argv[3]; zbot = float(sys.argv[4]); os.makedirs(d, exist_ok=True)
g.pop('_isaac_pack', None); g.setdefault('deformable_points', {})
for sp in sys.argv[5:]:
    head, *its = sp.split(':')[0:1] + (sp.split(':')[2].split(',') if sp.count(':') > 1 else [])
    bag = head; v = [float(x) for x in sp.split(':')[1].split(',')]
    prim = st.GetPrimAtPath('/root/Deformables/' + bag)
    P = np.array(UsdGeom.PointBased(prim).GetPointsAttr().Get(), float)
    M = np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)).T  # column-vector 4x4
    W = P @ M[:3, :3].T + M[:3, 3]
    c = W.mean(0); Rz = R.from_euler('z', v[2], degrees=True)
    Q = Rz.apply(W - c); t = np.array([v[0], v[1], zbot - Q[:, 2].min()])
    np.save(f'{d}/{bag}_points.npy', (Q + t).astype(np.float32))
    g['deformable_points'][bag] = {'file': f'{bag}_points.npy', 'frame': 'world', 'n': len(W),
        'source': 'fg1: bag flat (export start = flat as-built rest) at (%.3f,%.3f) yaw %.0f, bottom z %.4f' % (v[0], v[1], v[2], zbot)}
    if bag in g['poses']:
        p = np.array(g['poses'][bag][:3]); q = R.from_quat(g['poses'][bag][3:7])
        # pose: rigid transform of the start xform
        p0 = M[:3, 3]; q0 = R.from_matrix(M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0))
        g['poses'][bag] = [float(x) for x in Rz.apply(p0 - c) + t] + [float(x) for x in (Rz * q0).as_quat()]
    for i, it in enumerate(its):
        g['poses'][it] = [float(t[0]), float(t[1]), float(t[2] + 0.004)] + [0.0, 0.0, 0.0, 1.0]
    print(bag, np.round((Q + t).min(0), 4).tolist(), np.round((Q + t).max(0), 4).tolist(), its)
json.dump(g, open(d + '/goal.json', 'w'), indent=1)
