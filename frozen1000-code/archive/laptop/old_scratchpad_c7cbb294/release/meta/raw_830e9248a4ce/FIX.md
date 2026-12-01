raw_830e9248a4ce (fixer2, 2026-11-13). user-approved: slot-capacity pile cartridges required + upright restored.
Base: NAS eval_4/raw_830e9248a4ce (scene.usda md5 2ec23b8e) + overlay (staged/scene.usda) + staged/doab.

A) Converter cavity (bug fix). The r3 cavity march started at the jar centre, where the insert plate reaches rim height, so it found zero extent and every Inside xy range was inverted. The Inside(001..012) region is now the jar interior at the floor band (collision slices), z 0.7578-0.7926.
B) Jar end wall (asset bug fix). The jar asset was open at its +x end in both the visual mesh and the collision. The source video (raw_019fdbf3...seg_2, frames at 14 / 23 / 41 s) shows closed round tubs. Added visual_fixer2_end_wall (the jar's clear-plastic material) and collision_fixer2_end_wall. Cartridges dropped against it stay inside.
C) Pile cartridges made dynamic (bug fix). ink_cartridge_011..032 were kinematic, so nothing could be packed. The pile rests still (5 s, <0.5 mm).
D) Task, user-approved option (a):
   - The modelled jar's insert covers most of the opening. Capacity measured in Isaac: 4 upright cartridges in the slot next to the insert, along the south wall. A 5th does not fit, and the 4th tilts at a 4.5-cartridge pitch.
   - Required now: ink_cartridge_013..016 (pile cartridges) standing in that slot, with a containment check (slot region in the jar body frame) and an upright check (long axis within 20 deg of vertical) for each.
   - Also: the native inside(011/012) (start in the jar, second layer), and Upright(plastic_jar) restored (the jar's own up axis within 5 deg).
   - The native inside(017..032) is out of scope by the user's decision (capacity). "not grasped(robot, jar)" is an excluded actor clause.
Goal (goal_fixer2.json): the E agent's floor layer + 013..016 standing in the slot.
Verified with the deployed evaluator:
- Level 1: 23/23, stable, no joint breaks.
- measure_start agrees and is stable. The START does NOT satisfy the task: the 4 slot-containment and 4 upright checks are false; the jar's keep conditions and the 12 already-in-jar cartridges are true.
- Requalification: rest 5 s finite and stable, max 0.44 mm, so BENCHMARK_STATUS = ready (reason and evidence inside).


Re-verified 2026-11-13 under the current evaluator (doab_eval/level1 md5s in VERIFY.library_md5).

Verdict (fixer2, 2026-11-13T07:13Z): FAIL {"start_agreement": true, "start_stable": true, "level1_pass": true, "level1_stable": true, "no_joint_breaks": true, "package_unchanged_vs_nas": false, "checks_cover_all_native_predicates": false}
