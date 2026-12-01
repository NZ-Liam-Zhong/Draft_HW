egoinfinity__fb51a9f7eedf4d93a69f933dcc7d5662: user decision 2026-11-14: film folds are Level 2 (fixer6; continues fixer4h/4i's work). Task change only; scene.py is unchanged.

The decision: the "flaps folded over" film state is a HELD clause. The film cannot hold a crease, and RSS does not model film plasticity. fixer4i's pack12 showed that a settled 180 deg lip springs back 2.7-4.6 cm, so tip-to-closed-end comes out at 0.306-0.335 m against the 0.30 limit.
Change (twin/task.json only): the 5 checks distance(bag_N, bag_N, point_a=flap_tip_centroid, point_b=closed_end_centroid) <= 0.30 m, hold 1 s, are moved UNCHANGED to level2_checks_fixer2[flap_folded], with a native_coverage_fixer2 note for final_state[1]. This follows the 019ffb05 / addl2 precedent. Nothing is dropped or weakened.
Level 1 keeps the other 25 checks: 20 per-box containments and 5 bags in packed_stack. The goal is the packed, UNFOLDED stack: fixer4i's isaac_pack_4h (3982c740) with topology_layers, without fold_after_pack (pack_cfg_nofold.json).
- The isaac_pack gate passes: all 5 tents clear, and bag_2 no longer enters box_05..08, since that only happened after the fold.
- L1 PASS 25/25 stable twice (the packer L1 and a standalone level1.py), doab_eval 55662132 / level1 471fbd16.
- measure_start: stable, and every check agrees with holds_at_start.
Scene bundle: the film re-export, ACCEPTED 2026-11-13T22:41Z (film_reexport/out/<sid>/isaac, usda 1e9d6d2b). The NAS rss bundle (97ddd04a) is older; this fix needs the re-export released with it.
Goal files: goal_used.json plus bag_1..5_points.npy (deformable_points, world frame).
There is an older un-accepted staged dir, fixes_staged/<sid>, from an earlier fixer. It is left untouched; this fix is staged at fixes_staged/<sid>__fixer6.
