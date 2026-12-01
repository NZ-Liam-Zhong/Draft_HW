# FIX4: Level 1 fix round 4 (fix4a, merged with fix4b)

DIAGNOSIS DONE (19:47Z). Merge of fix4b's FIX4b.tsv done (23:40Z). Rows from a parallel helper ("fix4a-r4" / user-approved
task changes) are kept and marked PENDING. One row per scene is in FIX4.tsv (128 rows).

## L1 totals (STATUS.tsv, 1000 scenes)
- Before: 824 PASS, 100 FAIL, 76 NOT_RUN.
- After: 857 PASS (+33), 68 EXCLUDED, 12 PENDING, 63 NOT_RUN.
- Of the 100 FAIL rows: 26 now pass, 62 are excluded, 12 are pending. The other 7 new passes come from fix4b's no-goal scenes and the new FAILs.
- No scene that passed before was excluded.

## By class (final outcome)
| class | PASS | EXCLUDED | PENDING |
|---|---|---|---|
| GOAL (fix4b goal repair) | 18 | 44 | - |
| TASK (check fixed by fix4a; incl. 12 parallel-helper rows) | 17 | 4 | 12 |
| TOOL (grader/measure broken, reported) | - | 15 | - |
| EXPORTER/MECHANISM | 3 (still pass) | 4 | - |
| THRESHOLD rows checked, no change needed | 6 | - | - |
| PHYSICS | 1 | 1 | - |
| CRASH retry on another host | 1 (3d41b9b4) | - | - |
The other two crash retries turned out to be TOOL, and a third crash is now a TOOL row too. The 2 MISNAMED dirs were copied and handed to l2op.

fix4a edited 24 tasks (41 check changes; c5a56 edited twice). Backups are in v3_pre_fix4/ and the log is fx4/edits.tsv. All are uploaded to scratch/rewrite_v3/v3/.
Evidence came from robust-only jobs 3_v3h_r01..r06 (band 3, rgoal jids rob_v3h_4_*, toolkit l2tk_9fe42e1d).
17 changed scenes pass L1 (most 8/8 held): 063f1648, 2e22c742, 77a9ce61, GX011112, GX011123, GX011141, GX011418, 019fd4de, 019feb95, the three gum/bowl scenes, and eval 7b2a, c65d, d7a1, 7ef6, c5a56. 3d41b9b4 (crash retry) passes too.

## Excluded (68), plain reasons
- TOOL (17):
  - b0/level1 mismatch (13). The robust b0 trial starts from a different goal state than the level1 control (level2's goal load differs), so trials can't pass. Scenes: GX011344, GX011514, raw_81aa, Video_2ae6, eval_1 08de/0e4b/535f/b786/c780, 019fea0b, 019ff576, 019ff582, 019ff5a6.
  - level2 can't parse twin coordinates written as expressions (EM1-0340, 019fe5e8), or twin_info crashes (GX011317, 019fe5b7: all CORE checks pass, but it is "not verified").
- TOOL from fix4b (6): granular rice is only scored with the Newton grain flag (01a8, 08db, 11ce, 14be, 6e9c), and an eval_3 path bug (GX011574).
- Snaps / switch too weak (MECHANISM, 4): the part lets go under forces below its own break rating, or the switch has no hold (019fd4f6, 019ff4e1, 1728162, 019feb3f).
- Goal can't be made to rest or pack in a static goal (fix4b, ~38): PHYSICS or PACKING (e.g. soft bundles, film bags, clips that tumble). See FIX4b rows.
- REAL (3): 8c34603b, GX011422, d6784057 (see FIX4b).
- 019ff587: the nudge force can exceed the 45 N fit (PHYSICS).
- 6dd5c6df: the task is now right, but the goal has no cartons in the mailers.
- 07720ed1: the task is fixed, but the NAS release isn't synced to the bucket, so the run is refused (re-run once synced).

## PENDING (12)
- 58962f95: its one evidence job (r05) is still running.
- 11 scenes with task changes from the parallel helper. 6 are marked user-approved: b9f27, 39fc7, GX011091, GX011136, 019fec67, a176627b. 5 are fix4a-r4 edits: 61ffc4dc, raw_88898040, e77b, raw_343c, 019fe473. That helper runs their evidence.

## DECISIONS
1. TOOL, b0/level1 mismatch: 13 scenes (incl. c780) would likely pass if level2 loaded the goal the way level1 does. This is a grader fix, which I did not make.
2. EXPORTER/MECHANISM: snap break forces of 8-18 N let go under nudges of at most 6-9 N, and under a 0.5 m/s^2 shake. Exporter thresholds need a review (019fd4f6, 019ff4e1, 1728162, and also the passing 32d4b50a, 019fda41, 019fea63).
3. fix4a-r4 edits that change a named CORE outcome need your OK:
   - 61ffc4dc: comb hanging moved to DETAIL.
   - e77b: hub orientation moved to DETAIL. This overwrote fix4a's on-edge edit.
   - 019fe473: "beside" now holds at start.
   - raw_343c: still needs a goal.
   - raw_88898040: tie-near-card instead of encircles.
4. eval_1 family: "upright" now means "on edge within 25 deg" (the rubric's tolerance; FIX3 used 15 deg for 7ef6).
5. reka 71471c9a: C1 holds at start (NO_DISCRIMINATING_CORE label). The PASS rests on C0.
