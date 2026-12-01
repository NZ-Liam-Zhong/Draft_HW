# fixer2i, 2026-11-13: eval_4__1e6e342c37f84ad78dd43d06a4c76fa0 STAGED
- Coordinator decision by precedent: held/history clauses are Level 2; the clearance check belongs to the held clause.
- ClearOf(action_camera, glass_table), height >= 0.8202 (50 mm above the table top), removed from Level 1. It is kept whole in level2_checks_fixer2[held_by(action_camera, robot gripper)].clearance_check, so it is checked with the hold at Level 2, not dropped. The parse-correction reason and native_coverage_fixer2 were updated (f2i/ed1e6e.py).
- Level 1 adds the camera parts of the held clause (a176 precedent):
  - not_in(action_camera, white_bowl): containment <= 0 in the bowl body frame, footprint +-0.1122 m, z from base -5 mm to rim +60 mm.
  - not_on(action_camera, room_floor): room_shell floor, world z 0 to +60 mm.
- Bowl checks unchanged: OnTop containment, height, Upright 5 deg.
- Goal goal_f2i.json: bowl moved to (0.10, -0.06) on the glass top, start orientation. Camera set down flat at (0.40, 0.15, 0.7679), start orientation, away from the bowl. Fixer2h's block (no stable rest at z >= 0.8202) goes away now that clearance is a Level 2 hold-time check.
- Negative probe goal_neg_f2i.json (camera dropped into the bowl): not_in is flagged (1.0), L1 fails as expected.
- Result: Level 1 5/5 stable. Start stable and agreeing; rest 5 s stable; overlap clean; scene unchanged. stg PASS -> gs://rss-frozen1000-sync/fixes_staged/eval_4__1e6e342c37f84ad78dd43d06a4c76fa0. Backup: staged/doab/task_rss.json.pre_f2i.
