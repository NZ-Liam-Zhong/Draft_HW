# fixer2n state (2026-11-13 ~23:35Z). Claims: e77b8baf claimed_by fixer2n. 112768bd resolved:fixer2n. Video_74b66 = decision-needed:fixer2n.
## 112768bd DONE: staged ACCEPTED at 23:15Z. stg.sh had failed because fixes2/<F> was not symlinked and requal_rest5 / overlap_q.json were missing.
 Fixed by running l4h f2m/stage_n.sh: tools/fx.sh F goal (symlink, start, L1, rest5) + tools/ovq.sh + SC=1 stg.sh. FIX text is in f2m/FIX.md.
 VERIFY base_twin_scene_sha256 (a586f222..) added by hand and uploaded. Rows updated. Release agent a9a5d16 told. mtest/ deleted.
 NOTE for e77b: use the same sequence (fx.sh, then ovq.sh, then SC=1 stg.sh). Plain stg.sh fails with requal_native FileNotFoundError.
## e77b: still waiting for Release K. At 23:30Z doab_eval was f2e5e8bc on l4h, l4g and l4i. Steps unchanged (see STATE_f2m.md UPDATE / NEXT).
## egoinfinity__Video_74b66f021ad0 (goal_invalid) -> waiting_exporter (coordinator routed to fixer1r; do NOT touch stability check): re-ran L1 x3 on l4g under the current evaluator (level1 ab0530a5), l4g:~/rss/fixes2/f2n/v74b66/l1_r1..3.
 Result: checks 8/8 every run, no joint breaks, but stable=False. The only movers are the invisible screw carriers
 (/root/Mechanisms/*/carrier: no collider, gravity off, undamped along threaded_slide): central 86 mm, leg_1 20 mm, others 4-12 mm.
 All task bodies settle within about 3 mm. Fixing it means either excluding collider-less carriers from the stability check (evaluator)
 or damping or pinning the carriers (exporter/mechanism). Both need a decision, so it is not applied.
## 7af68b32 l2-goal-region-unsupported: diagnosed. This is a HARNESS BUG, not a scene defect. Queue row re-labelled; needs the level2 owner.
 Level 2 g3 (l4d ~/rss/doab_level2gap/..._g3 and twins/..._level2gap_g3/doability/level2gap_run1/level2_log.json): the organizer is at its goal pose (0.065,0,0.3203), yaw 90 deg.
 isaac_doab/level2/planner_lib.py derive_goal -> _target_box -> doab_eval.box(): world-axis offsets from the frame origin, NO rotation, so
 compartment_1 (local x -0.276..-0.1635) maps to world x -0.211..-0.099, and the derived target is (-0.147,0.002,0.334): off the organizer, so the part falls 0.32 m.
 The evaluator's containment (doab_eval ~l.1754) uses region_frame = the frame's FULL pose, so compartment_1 is world y about -0.22 (the L1 goal part_01 (0.1,-0.22) is VALID).
 Fix (level2 owner): in derive_goal for a frame-attached region, sample the candidates in region_frame local coordinates, transform them by the frame pose, and use the rotated inside() as the predicate. Then requeue level2gap g3.
