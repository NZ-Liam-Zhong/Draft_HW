# standing-pouch goal for b0d62d1d: pouches stand mouth-up in the destination bin's front strip (between the bin's front
# wall and the standing stock row), faces toward the wall; bands vertical in the pouch plane, low in the pouch.
import json, numpy as np
from scipy.spatial.transform import Rotation as R
rest = json.load(open('ctx/gb0d6/rest.json')); g0 = json.load(open('ctx/gb0d6/b08q_gf/goal.json'))
Rb = R.from_euler('z', 90, degrees=True) * R.from_euler('y', -90, degrees=True)   # rest +x (mouth) -> +z, normal -> y
Ri = R.from_euler('x', 90, degrees=True)                                            # flat band -> vertical, in the xz plane
floor, ymid = 0.766, 0.0975
g = {'poses': {}, 'mechanisms': g0['mechanisms']}
if 'joints' in g0: g['joints'] = g0['joints']
for i, xb in enumerate((-0.13, 0.0, 0.13), 1):
    c = np.array(rest[f'bag_{i}']['c']); tgt = np.array([0.6 + xb, ymid, floor + 0.0611 + 0.003])
    g['poses'][f'bag_{i}'] = [float(v) for v in tgt - Rb.apply(c)] + [float(v) for v in Rb.as_quat()]
    for j in range(4):
        b = f'band_{(i - 1) * 4 + j + 1:02d}'; cb = np.array(rest[b]['c'])
        tb = np.array([tgt[0] + (-0.016 if j % 2 == 0 else 0.016), ymid, floor + 0.022 + (j // 2) * 0.03])
        g['poses'][b] = [float(v) for v in tb - Ri.apply(cb)] + [float(v) for v in Ri.as_quat()]
json.dump(g, open('ctx/gb0d6/fg1s/goal.json', 'w'), indent=1)
print(json.dumps(g['poses']['bag_1']), json.dumps(g['poses']['band_01']))
