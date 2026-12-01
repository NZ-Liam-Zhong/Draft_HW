import json, sys, numpy as np
d = sys.argv[1]; a = dict(np.load(sys.argv[2]))
m = json.load(open(d + '/isaac/manifest.json')); P = m['body_poses_xyz_xyzw']
c = json.load(open(d + '/isaac/isaac_check.json'))
lab = [x for x in c['deformables'] if x['prim'].endswith('/label')]
print('label', lab, 'deformables_ok', c.get('deformables_ok'), 'rigid_ok', c.get('rigid_ok'))
rows = []
for i in range(31):
    k = f'stock_{i:02d}'; b = '/root/Objects/' + k + '_keyholder'
    if b in P:
        rows.append((round(float(np.linalg.norm(np.array(P[b][:3]) - a[k + '_keyholder__pose'][:3])) * 1000, 1), k))
print('RSS export-settle holder motion mm:', sorted(rows, reverse=True)[:12])
print('median', np.median([r[0] for r in rows]))
