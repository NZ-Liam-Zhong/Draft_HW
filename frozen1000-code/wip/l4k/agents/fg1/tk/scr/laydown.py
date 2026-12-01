# laydown.py src_dir dst_dir zbot bag:xc,yc[,yaw_deg] ...  : lay standing packed pouches (bag + its contents) down flat, rigidly
# (bag points, bag pose, item poses rotated together: normal -> +z, up-axis -> +x, then yaw about z), centroid to (xc,yc), film bottom at zbot.
import sys, json, os, numpy as np
from scipy.spatial.transform import Rotation as R
s, d, zbot = sys.argv[1], sys.argv[2], float(sys.argv[3]); os.makedirs(d, exist_ok=True)
g = json.load(open(s + '/goal.json'))
chk = json.load(open(sys.argv[-1])) if sys.argv[-1].endswith('task.json') else None
spec = [a for a in sys.argv[4:] if ':' in a]
items = {}
for c in (json.load(open(os.environ['TASK']))['success']['checks'] if os.environ.get('TASK') else []):
    a = c.get('args') or {}
    if c.get('measure') == 'containment' and isinstance(a.get('b'), str): items.setdefault(a['b'], []).append(a['a'])
rep = {}
for sp in spec:
    bag, v = sp.split(':'); v = [float(x) for x in v.split(',')]
    f = g['deformable_points'][bag]['file']; P = np.load(s + '/' + f).astype(float)
    c = P.mean(0); w, V = np.linalg.eigh((P - c).T @ (P - c)); n = V[:, 0]
    up = np.array([0, 0, 1.0]) - n * n[2]; up /= np.linalg.norm(up)
    qb = R.from_quat(g['poses'][bag][3:7]); best = None
    for sn in (1, -1):  # lay it on the face that leaves the bag closest to its as-built (rest) orientation
        for yw in (0, 180):
            nn = sn * n; A = np.stack([up, np.cross(nn, up), nn], 0)
            if np.linalg.det(A) < 0: A[1] *= -1
            Rt = R.from_euler('z', (v[2] if len(v) > 2 else 0) + yw, degrees=True) * R.from_matrix(A)
            ang = (Rt * qb).magnitude()
            if best is None or ang < best[0]: best = (ang, Rt)
    Rot = best[1]
    Q = Rot.apply(P - c)
    t = np.array([v[0], v[1], zbot - Q[:, 2].min()])
    np.save(d + '/' + f, (Q + t).astype(np.load(s + '/' + f).dtype))
    for it in [bag] + items.get(bag, []):
        p = np.array(g['poses'][it][:3]); q = R.from_quat(g['poses'][it][3:7])
        g['poses'][it] = [float(x) for x in Rot.apply(p - c) + t] + [float(x) for x in (Rot * q).as_quat()]
    g['deformable_points'][bag]['source'] = g['deformable_points'][bag].get('source', '') + ' | fg1: packed pouch laid down flat (rigid, with its contents) at (%.3f,%.3f), bottom z %.4f' % (v[0], v[1], zbot)
    Qe = Q + t; rep[bag] = {'lo': np.round(Qe.min(0), 4).tolist(), 'hi': np.round(Qe.max(0), 4).tolist(), 'moved': items.get(bag, [])}
g.pop('_isaac_pack', None)
json.dump(g, open(d + '/goal.json', 'w'), indent=1); print(json.dumps(rep, indent=0))
