# l2a planner changes rebased onto l2op 09ff6d75 (2026-11-15 ~08:15 UTC)
09ff6d75 = 4cf66e0a + grasp_candidates change only; my v2r diff (made on 4cf66e0a) applies with offset +7 lines, identical hunks.
- planner_lib.v2r9.py   md5 0548311e6e37a470b0283a0e0d24aca7  = 09ff6d75 + palm_overhead_r (_free_rrt fallback in free_gripper_to,
                         _Free, _escape_up after failed grasp + in _release). diff: palm_overhead_on_09ff6d75.diff
- planner_lib.v5r9.py   md5 1c00d991871b532da929f81dfbd91603  = v2r9 + release_recentre (_release: re-centre pads on grip point, 1 cm back-off steps
                         with drag watch). diff vs 09ff6d75: palm_overhead+recentre_on_09ff6d75.diff ; increment: recentre_on_v2r.diff
Evidence: palm_overhead_r on 4cf66e0a: scratch/l2dev/l2a/palm_overhead_r/table.md. recentre: GX011416 g1 roller strict (v5), controls strict.
Smoke on 09ff6d75 base queued: toolkits jobpool/inputs/l2a/toolkit/l2tk_5596ac98... (v2r9, 9 jobs p9) and l2tk_14cb39b7... (v5r9, roller r9).
