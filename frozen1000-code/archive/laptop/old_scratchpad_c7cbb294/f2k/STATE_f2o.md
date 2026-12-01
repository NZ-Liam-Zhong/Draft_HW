# fixer2o state (2026-11-14 ~00:30Z). Claims (queue csv, f2k/qset2.py ID FAMILY VALUE handles duplicate ids such as t0094):
# e77b8baf=fixer2o, t0094 marginal-settle=fixer2o. 9b0e marginal-latch + 74fe = resolved:fixer2o.
Tools: scratchpad f2o/ (relax2.py = relax.py + --stop-motion; goals). l4g ~/rss/fixes2/f2o/{tools,l1rss.sh,t0094,74fe};
l4h ~/rss/fixes2/f2o/{row_add_hp.py,l1rss.sh,9b0e}. RELEASE WENT LIVE ~23:35Z: doab_eval 55662132, level1 471fbd16, measure_start 1423756b (l4 drift).

## DONE
- 9b0e9e45 marginal-latch: no scene change. The released r4 (usda 4824df5e, catch 17 N*m) gave L1 x3 on l4h, all snapped, err 0, 0 breaks.
  The volatility came from the stale suite case bundle on l4i (Nov-7, 0.5 N*m). Evaluator agent a61367a refreshes the case in the Release L gate.
- 74fe261d: the RSS rebuild was released (eval_1__74fe, usda 776a505f); L1 GOAL INVALID because the cable was unsettled (99 mm). relax.py: 3 passes -> 7.3 mm.
  L1 x3 on l4g + x1 on l4m pass/stable, start agrees. Staged ACCEPTED via l4m fx4b_tools/stage_goalonly.sh (dir l4m ~/rss/fixes/eval_1__74fe...).
  Rows updated, release agent told.

## t0094 DONE 00:5xZ: staged ACCEPTED (fixes_staged/openaoe__raw_139350_seg_19__t0094); L1 6/6 pass/stable, start agrees; rows updated;
## release agent + evaluator agent told. (Older notes follow.)
## t0094 (openaoe__raw_139350_seg_19__t0094, marginal-settle)
- glue_cord (fixture cable, 7 edge bodies) lies near the cabinet edge (x .445) and creeps toward the edge. relax (l4g t0094/relax) wrote
  the cord poses into the goal: goal_it2 = orig suite goal (l4i regress/cases/ropefam_t0094/goal.json) + 7 glue_cord poses (from it1).
- Verify on l4g: L1 x3 pass/stable, moved>20mm none, glue not in the worst list. On l4m ~/rss/fixes/openaoe__raw_139350_seg_19__t0094/f2o:
  vf (L1 + start), vf2, vf3 RUNNING (bg). NEXT: if all pass, write FIX.md and stage with
  `bash fx4b_tools/stage_goalonly.sh openaoe__raw_139350_seg_19__t0094 openaoe__raw_139350_seg_19__t0094 <dir>/f2o/goal_fin.json <dir>/f2o/vf "note"`
  (src/ holds isaac, twin, status.json from NAS; md5 98b317f8). Then rows; tell release agent a9a5d16 and evaluator a61367a (suite case ropefam_t0094 goal).

## e77b (UNBLOCKED: doab_eval no longer f2e5e8bc)
- Row checks ADDED in staged task_rss.json (backup .pre_f2o) by l4h ~/rss/fixes2/f2o/row_add_hp.py (row_add.py + horizontal_project true):
  7 checks upright(local thin axis, world_axis [0,1,0], unsigned, horizontal_project) >= 0.9659.
- PROBLEM: the f2m goal (goal_g3_15_settled) FAILS the row checks: in the settle, C5 parts 5/6/7 twist in yaw (0.894/0.682/0.935). L1 x3 identical, stable.
  Lean/yaw scan (e77b_goal3.py BETA, official L1, f2o/c_*): b0/b5 unstable (discs fall); b10 lean fails (p6 .783, p7 .819);
  g3_15 rows fail; g3_20 p5 lean .700 > .6756, p6 row .954; g3_25 lean fails. RUNNING: b16..b19 (f2o/cand3.sh -> f2o/c3done).
  b16..b19 DONE, all fail and chaotic: b16 p5 row .388/lean .727; b17 p6 lean .747, p7 .766, p6 row .958; b18 p5/6/7 rows .49/.64/.67;
  b19 p6 lean .953, p7 row .963. Only g3_15 was stable and identical across runs.
  The cause is the open +y end of the row (row ends 14-22 mm before the +y wall of the 104 mm compartment).
  Ideas if b16-19 lack margin: a row whose lean grows toward the open end, part_7 supported, or packing from the +y side. Keep it a goal change only.
- Probes: neg_comp and neg_flat fail as intended. The new yaw probe (part_2 +25 deg) rotated toward the row (0.971) -> redo it with -40 deg or on a C5 part.
- After a passing goal: L1 x3, probes, fx.sh -> ovq.sh -> SC=1 stg.sh, VERIFY base_twin_scene_sha256 by hand, FIX.md from f2m/FIX_e77b_draft.md
  (add the row-check and goal changes), rows, tell a9a5d16.

## Item 5: the remaining unclaimed scene_defect/goal_invalid rows (26d5 film, GX011579, GX011603) are STALE and waiting on the evaluator re-score / other owners. No action.
