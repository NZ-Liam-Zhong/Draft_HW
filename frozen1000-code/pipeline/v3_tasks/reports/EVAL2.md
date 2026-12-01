# EVAL2: round-2 follow-up of the frozen-1000 v3 re-grade (137 no-bundle scenes)
Date 2026-11-21. Grader v3 LIVE (same toolkit md5s as round 1: level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1, negative_control 899a827a, twin_info dd087855). Dry/offline sims only; no robot, no NAS writes, no git.
Files: rewrite/EVALRUN.tsv (updated in place; new columns source_round, neg_conj; round-1 copy: EVALRUN_round1.tsv), EVAL2.tsv (change log, 48 rows), backups v3_pre_eval2/ (8 tasks). Jobs 4_v3e_e2a..e2e (job script gs://rss-frozen1000-sync/jobpool/inputs/v3e/tk2/v3e_tk2.tgz, local /tmp/e2/tk; patched run_eval.sh adds the restage overlay). Re-run: 46 scene-runs on 44 scenes (e2e = 2 goal-download failures re-run).

## Counts (137)
| cause | round 1 | now |
|---|---|---|
| READY-candidate | 46 | 56 |
| neg-control hit | 38 | 64 (61 qualifier-only, conjunction fails at start; 3 real) |
| core not reached | 5 | 8 |
| no core | 0 | 1 |
| unmeasurable/error | 48 | 8 |
source_round: eval2 44 scenes (re-run), eval1 93 (earlier data kept).
Transitions of the 44: unmeasurable -> neg-hit 30 (the refused-note scenes now run; all qualifier-only), -> READY 7, -> core-not-reached 3; neg-hit -> READY 3, -> no-core 1.
The 8 unmeasurable left are the non-eval sids with no staged bundle anywhere (caryx EM1-1343, egoinfinity x5, openaoe x2): fetch_error, not a task problem.

## 1. Neg-control hits (38)
- 31 scenes (bottle/plate/bowl "place it upright" scenes, 6 count scenes 7b2a/c5a5/c65d/c780/e77b/raw_343c, a5586, raw_830e): the passing-at-start check is the upright (or jar-on-table) clause the instruction names, and another CORE check on the same object changes (containment/on/count). Kept CORE as qualifier per the round-2 rule; neg conjunction is False at start. No edit (class i-kept).
- Tightened (1): eval_4 1e6e342c: region was table-sized (camera in it at start and goal); now a 16 cm box around the goal pose (start outside).
- Demoted to DETAIL (1): eval_4 59e0c36b towel "left resting" true at start; scene is now NO_CORE (wipe not modelled).
- Stale (2): eval_2 2cb7f38d, eval_3 8008014b (neg run used an old 4-check task; current task has 1 CORE): re-run, now READY, no hit.
- Not fixable by checks (3, human attention; neg conjunction True): fe0df598 (bottle already in bowl, goal == start), 4fa83479 (chips outside table at start and goal, goal == start), a176627b (chips 6 outside at start, 0 at goal: settled goal rests the chips on the table, not in the hand).
Round trip class: none in this set.

## 2. Name / measure errors (9 scenes)
- tissue_1.. not in stage (0620b475, 535f7809, 6a56e9ab): tissues are deformable_subjects in doab_info.json, not objects; items now the real prims (softbody_mesh for 0620/6a56, base_link for 535f). 6a56 also had distance NEEDS_VALUE: moved to DETAIL 0.35 (goal broom == start, cannot discriminate).
- NEEDS_MEASURE:count (3): d7a10590 -> count 12 parts in yellow_tray + count 12 upright (per-compartment split not modelled, no compartment boxes in the package); b786b02b -> count plastic_part_2,3 in yellow_bin_2 >= 2; ae1ba991 -> yaw "hang slot to top" has no measure: label in not_modelled, tilt count as DETAIL.
- Missing deformable_points npy (535f7809 and 9eb78310): TOOL bug, not stale data. goal_settle writes <pose key>_goal_points.npy and the goal keyed the tissue by full prim path (slashes -> absolute path -> FileNotFoundError). Run with a private override goal (scratch/v3e_restage/<sid>/goal.json, keys asset_NNNN, values unchanged). Tool owner: sanitize the filename.

## 3. md5 mismatches
- eval_1 9e7e56f9 and eval_3 GX011070: STAGED copy stale (to_gcp scene.usda predates the NAS release of Nov 13 16:xx; release index == NAS md5). Restaged scene.usda + doab_info.json from NAS to scratch/v3e_restage/. Caveat: goal_map says bundle_matched=N (goals found for the older bundle). Results: GX011070 neg-hit (qualifier), 9e7e core-not-reached (counts 0: goal does not fit the new scene; needs a new goal).
- eval_2 e0e17ff3: not stale (staged md5 == index == NAS); run infra (rsync gave no scene.usda). Restaged, now READY.
- 2 transient goal-download failures (b786b02b, 24deb4ff) re-run OK (b786b02b: core not reached, goal has plastic_part_1 outside the bin).

## Needs a human / next
core-not-reached 8: GOAL_WRONG_FOR_CORE (incl. new 9e7e56f9, ae1ba991, b786b02b) + 1 PHYSICS; 3 real neg hits above; 1 NO_CORE (59e0c36b).
