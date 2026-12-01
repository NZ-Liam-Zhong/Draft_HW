"""b8f1_goal3.py OUT : the five fan boxes in one aligned row along the shipping box's +y ("top") inner wall (fixer2).
Actual PhysX collision (physx_rays.py): +y inner wall y = 0.1953 - 0.068 x (yaw -3.5 deg, as the E agent found), floor
top z 0.016, flat up to y 0.165 (a fillet rises behind it toward the wall). The row runs parallel to the wall, back faces
on the flat floor's rear edge; each box stands on a long edge (its 64/68 mm side along the row, its longest side across
the box, so the row fits the 0.43 m inner length: 0.34 m); order 7,5,6,4,3 (the next_to chain), 4 mm gaps."""
import json, math, sys
import numpy as np
from scipy.spatial.transform import Rotation as R
th = math.atan(-0.0612); c, s = math.cos(th), math.sin(th)
u = np.array([c, s, 0.]); v = np.array([-s, c, 0.]); up = np.array([0, 0, 1.])
gap, x_start, y_back0, floor = 0.004, -0.172, 0.163, 0.016
boxes = [("fan_box_7", (0.0808, 0.1011, 0.032), "x", "z", "y"), ("fan_box_5", (0.0552, 0.0943, 0.032), "x", "z", "y"),
         ("fan_box_6", (0.0758, 0.1006, 0.032), "x", "z", "y"), ("fan_box_4", (0.0472, 0.0338, 0.09), "x", "y", "z"),
         ("fan_box_3", (0.0476, 0.0344, 0.09), "x", "y", "z")]
idx = {"x": 0, "y": 1, "z": 2}
B0 = np.array([x_start, y_back0, 0.]); pos_u = 0.0; poses = {}
for name, h, a_up, a_row, a_dep in boxes:
    hw, hd, hu = h[idx[a_row]], h[idx[a_dep]], h[idx[a_up]]
    cu = pos_u + hw; pos_u += 2 * hw + gap
    M = np.zeros((3, 3)); M[:, idx[a_up]] = up; M[:, idx[a_row]] = u; M[:, idx[a_dep]] = v
    if np.linalg.det(M) < 0: M[:, idx[a_dep]] = -v
    p = B0 + cu * u - hd * v; p[2] = floor + hu + 0.002
    poses[name] = [round(float(x), 5) for x in p] + [round(float(x), 6) for x in R.from_matrix(M).as_quat()]
    print(name, [round(float(x), 4) for x in p])
print("row end x %.3f" % (B0 + pos_u * u)[0])
json.dump({"poses": poses, "joints": {}, "mechanisms": {}}, open(sys.argv[1], "w"), indent=1)
