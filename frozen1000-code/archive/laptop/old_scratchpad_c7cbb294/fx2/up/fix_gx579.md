GX011579 eval retrofit (fixer2, 2026-11-13). Package files are unchanged (scene.usda and task_definition.json = NAS eval_1/GX011579_402110b7df75). Only staged/doab/task_rss.json changes. The generator is fixes2/tools/gx579_make.py, and each change is documented in the check's source / fix_fixer2 fields.

1) aligned_with_guide(strip_2, machine_platen) was voter-only. It is now measured. The platen has real guide geometry: machine_platen_rear_guide is a 20 x 25 mm bar along the bed's rear edge, at yaw -24.06 deg. Its front face sits at across = 0.5944 m along the rear normal n = (0.4078, 0.9131). Three checks:
   (a, b) height with landmarks: strip_2's origin to a point on the guide front face (platen body frame [0.0184, 0.0411, -0.0427]), measured along n. The value must lie in [-0.0351, -0.0306] m. Flush means minus the half width (32.1 mm), with a 0-3 mm gap allowed (-1.5 mm for contact).
   (c) upright: strip_2's long axis (body y) is parallel to the guide direction (0.9131, -0.4078) within 3 deg (unsigned).
2) A CHECK DEFECT was found and fixed. The OnTop(strip_k, machine_platen) region and height used the roof of the upper OVERHANG (z 0.8275) as the support deck, so the earlier GOAL VALID (goal_c0) had both strips lying on top of the press overhang. The source says the strips rest on the grooved bed UNDER the overhang (bed top z 0.700, 92 mm clearance). The region z_range is now [-0.0572, -0.0442] from the platen origin (strip origin z 0.698-0.711), and the height threshold is 0.697. xy is unchanged.
New goal (goal_fixer2.json): strip_2 on the bed, flush on the guide (0.5 mm gap, yaw along the guide), and strip_1 on the bed in front of it, 3 mm clear.
Verified from the staged copy with the deployed evaluator: measure_start agrees and is stable. Level 1 passes 7/7, stable, no joint breaks. Measured guide gap 0.54 mm, yaw cos 0.999998.
Note: the earlier "verified" status row (goal_c0, 4/4) was a false positive (strips on the overhang roof).

ROUND 2 (2026-11-13, after the release agent's refusal: checks_cover_all_native_predicates was false). Every native final condition is now covered (VERIFY.native_coverage):
- "Both strips outside cardboard_box and resting stably on the platen": 2 not-inside(cardboard_box) checks (box footprint, floor to 70 mm above its rim, value <= 0), plus OnTop; "stably" = Level 1 stability.
- "strip_1 rests on the rear right section of the platen under the overhang": 2 landmark checks (strip_1's centre in the bed's rear half toward the guide, and in its right half as seen from the open front), plus OnTop on the bed, which lies under the overhang.
- "strip_2 rests flat ... flush against the rear guide stop": upright(strip_2) >= cos 5 deg, plus the guide-distance and yaw checks.
- "The robot grippers have released both strips": excluded_actor_clause. It describes the robot, not the scene state, so a goal-state check cannot measure it; Level 2 checks release.
New goal: both strips flush on the guide. strip_2 is on the left (gap 0.5 mm). strip_1 is to its right (rear right), with its far end 62 mm past the bed end and its centre well on the bed.
Re-verified: Level 1 12/12, stable, no breaks; measure_start agrees and is stable (the strips start inside the cardboard box, so every new check is false at start).
