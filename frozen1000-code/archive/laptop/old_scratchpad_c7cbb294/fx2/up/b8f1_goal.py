"""b8f1_goal.py OUT [gap] : the five fan boxes in one aligned row against the shipping box's +y inner wall (fixer2).
Wall face (collision rays): y = 0.1985 + 0.0612 x (yaw +3.5 deg). Each box stands on a long edge (its 64/68 mm side
along the row, its longest side across the box), back face 2 mm off the wall, gaps between boxes; order 7,5,6,4,3."""
import json, math, sys
import numpy as np
from scipy.spatial.transform import Rotation as R
gap = float(sys.argv[2]) if len(sys.argv) > 2 else 0.003
wall_in = float(sys.argv[3]) if len(sys.argv) > 3 else 0.002
floor = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0065
th = math.atan(0.0612); c, s = math.cos(th), math.sin(th)
u = np.array([c, s, 0.]); v = np.array([-s, c, 0.]); up = np.array([0, 0, 1.])
W0 = np.array([0., 0.1985, 0.])
# (name, half extents body xyz, which body axis goes: up / along row / across(depth))
boxes = [("fan_box_7", (0.0808, 0.1011, 0.032), "x", "z", "y"), ("fan_box_5", (0.0552, 0.0943, 0.032), "x", "z", "y"),
         ("fan_box_6", (0.0758, 0.1006, 0.032), "x", "z", "y"), ("fan_box_4", (0.0472, 0.0338, 0.09), "x", "y", "z"),
         ("fan_box_3", (0.0476, 0.0344, 0.09), "x", "y", "z")]
idx = {"x": 0, "y": 1, "z": 2}
total = sum(2 * b[1][idx[b[3]]] for b in boxes) + gap * (len(boxes) - 1)
pos_u = -total / 2; poses = {}; rep = []
for name, h, a_up, a_row, a_dep in boxes:
    hw, hd, hu = h[idx[a_row]], h[idx[a_dep]], h[idx[a_up]]
    cu = pos_u + hw; pos_u += 2 * hw + gap
    M = np.zeros((3, 3)); M[:, idx[a_up]] = up; M[:, idx[a_row]] = u; M[:, idx[a_dep]] = v
    if np.linalg.det(M) < 0: M[:, idx[a_dep]] = -v
    p = W0 + cu * u - (wall_in + hd) * v; p[2] = floor + hu + 0.002
    q = R.from_matrix(M).as_quat()
    poses[name] = [round(float(x), 5) for x in p] + [round(float(x), 6) for x in q]
    rep.append((name, round(cu, 4), [round(float(x), 4) for x in p]))
json.dump({"poses": poses, "joints": {}, "mechanisms": {}}, open(sys.argv[1], "w"), indent=1)
print("row length %.3f" % total); [print(r) for r in rep]
