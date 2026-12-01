raw_b8f1b53fb677 eval retrofit, goal only (fixer2, 2026-11-13). Package files are unchanged (scene.usda = NAS eval_4/raw_b8f1b53fb677, md5 8bd78082). staged/doab/task_rss.json and doab_info.json are the round-4 conversion unchanged: the next_to pairs are already measured distances. Only a valid goal is added: staged/doab/goal_fixer2.json, made by fixes2 b8f1_goal4.py + box_axes.py.

Why the earlier row goal overflowed: every fan box is the same 92 x 180 x 64 mm carton, but each mesh sits rotated inside its body frame (fan_box_7 -26 deg, 6 -21, 5 -6, 4 -2, 3 -3 about z). Laid out by body-frame extents, the boxes were turned and collided.
Measured from PhysX scene queries on the cooked collision:
- the shipping box's +y ("top") inner wall runs y = 0.1953 - 0.068 x (yaw -3.5 deg);
- the floor top is z 0.016, flat to y 0.165, with a fillet behind it.

Goal: the five boxes in one row parallel to that wall, in next_to order 7, 5, 6, 4, 3. Each lies on a long side, the same way up: 92 mm up, 64 mm along the row, 180 mm across. Back faces sit on the flat floor's rear edge, with 4 mm gaps. The row is 0.336 m of the ~0.43 m inner length, and every box is inside the box. Origins are at z 0.062, inside every converted Inside z band.

Verified from the staged copy with the deployed evaluator:
- measure_start agrees and is stable;
- Level 1 passes 9/9 (5 Inside + 4 next_to distances 0.068-0.074 m), stable, no joint breaks;
- the boxes settle within 2 mm of the goal.

Verdict (fixer2, 2026-11-13T05:49Z): PASS {"start_agreement": true, "start_stable": true, "level1_pass": true, "level1_stable": true, "no_joint_breaks": true, "package_unchanged_vs_nas": true}
