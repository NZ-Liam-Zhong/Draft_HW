egoinfinity__Video_206a839b8614: ignored-task-args, history -> Level 2 (fixer6b, 2026-11-14; coordinator row, precedent fixer6 Video_8256 / GX011187 / 019fd53f t0201). Task change only; scene.usda and scene.py unchanged.

Release K (doab_eval 55662132) refuses joint_position.visited_range at Level 1 (evaluator ADVICE: LEVEL 2, a history over the run).
Changes (staged_twin/task.json only):
- c4 joint_position(paper_tray, slide) >= -0.008 with visited_range [-0.43,-0.25] is moved UNCHANGED to level2_checks_fixer2[tray_opened_then_closed] (clause "Loading paper is contained in tray 1, and the drawer is closed"), with native_coverage_fixer2 recording it.
- Level 1 keeps the static part: joint_position(paper_tray, slide) >= -0.008 (the drawer closed at the end), without visited_range. holds_at_start is set to true, because the drawer starts closed (q 0.0 measured at start).
- c0 and c5 (sequence / min_presses) are unchanged; the evaluator already defers them as history.
Level 1 (level1.py 471fbd16 + doab_eval 55662132, shipped bundle, the L1 agent's goal fef4c7f5 unchanged): PASS, stable and finite in r2 and r3 (r2's level1 ran on the task version that differed only in c4 holds_at_start, which level1 does not read; its measure_start and all of r3 used the final task). Start: stable, and every judged check agrees with holds_at_start (c0/c5 unjudged history).
