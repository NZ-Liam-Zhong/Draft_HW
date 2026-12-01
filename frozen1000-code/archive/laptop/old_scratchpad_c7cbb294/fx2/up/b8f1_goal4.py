"""b8f1_goal4.py BOX_AXES OUT : the five fan boxes in one aligned row along the shipping box's +y ("top") inner wall
(fixer2, 2026-11-13). Facts used: every fan box is the same 92 x 180 x 64 mm carton, but each mesh sits rotated inside
its body frame (7: -26 deg, 6: -21, 5: -6, 4: -2, 3: -3 about z); box_axes.py finds its true axes. The actual PhysX
collision of the shipping box (physx_rays.py): +y inner wall y = 0.1953 - 0.068 x (yaw -3.5 deg), floor top z 0.016,
flat to y 0.165 (a fillet rises behind). Row parallel to the wall, back faces on the flat floor's rear edge, every box
the same way up: lying on a long side (92 mm up), 64 mm along the row, 180 mm across; order 7,5,6,4,3 (the next_to
chain), 4 mm gaps -> 0.336 m of the 0.43 m inner length. Origins 0.062 high: inside every converted Inside z band."""
import json, math, sys
import numpy as np
from scipy.spatial.transform import Rotation as R
ax = json.load(open(sys.argv[1]))
th = math.atan(-0.0612); c, s = math.cos(th), math.sin(th)
u = np.array([c, s, 0.]); v = np.array([-s, c, 0.]); up = np.array([0, 0, 1.])
gap, x_start, y_back0, floor = 0.004, -0.170, 0.163, 0.016
B0 = np.array([x_start, y_back0, 0.]); pos_u = 0.0; poses = {}
for name in ("fan_box_7", "fan_box_5", "fan_box_6", "fan_box_4", "fan_box_3"):
    Q = np.array(ax[name]["R_body_from_box"]); h = np.array(ax[name]["half"])
    i_up, i_row, i_dep = int(np.argmin(np.abs(h - 0.046))), int(np.argmin(h)), int(np.argmax(h))
    D = np.zeros((3, 3)); D[:, i_up] = up; D[:, i_row] = u; D[:, i_dep] = v
    if np.linalg.det(D) < 0: D[:, i_dep] = -v
    Rw = D @ Q.T
    hw, hd, hu = h[i_row], h[i_dep], h[i_up]
    cu = pos_u + hw; pos_u += 2 * hw + gap
    p = B0 + cu * u - hd * v; p[2] = floor + hu + 0.002
    poses[name] = [round(float(x), 5) for x in p] + [round(float(x), 6) for x in R.from_matrix(Rw).as_quat()]
    print(name, [round(float(x), 4) for x in p], "up/row/depth halves", hu, hw, hd)
print("row end x %.3f" % (B0 + pos_u * u)[0])
json.dump({"poses": poses, "joints": {}, "mechanisms": {}}, open(sys.argv[2], "w"), indent=1)
