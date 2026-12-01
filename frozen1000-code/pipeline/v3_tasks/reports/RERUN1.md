# RERUN1 (grader v3 LIVE: level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1, negative_control 899a827a)

Scenes re-run: 570 (540 not-READY in triage + 30 READY controls). 9 more (6 NO_BUNDLE, 3 no goal anywhere) not run: see goal_map_v3.tsv.

| cause | n |
|---|---|
| READY-candidate | 234 |
| unmeasurable/error | 199 |
| core not reached | 73 |
| neg-control hit | 33 |
| no core | 22 |
| physics unstable | 9 |

Fetch failures (no staged isaac/twin bundle in to_gcp/doability; mostly eval_1..4 eval-package scenes): 137

## change vs triage

- 271 unchanged
- 163 neg-control hit -> READY-candidate
- 38 unmeasurable/error -> READY-candidate
- 28 CONTROL ok
- 22 unmeasurable/error -> neg-control hit
- 12 neg-control hit -> core not reached
- 8 unmeasurable/error -> core not reached
- 7 neg-control hit -> unmeasurable/error
- 5 core not reached -> unmeasurable/error
- 4 core not reached -> READY-candidate
- 2 physics unstable -> unmeasurable/error
- 2 neg-control hit -> physics unstable
- 2 unmeasurable/error -> physics unstable
- 2 CONTROL READY-candidate -> unmeasurable/error
- 1 no core -> unmeasurable/error
- 1 core not reached -> physics unstable
- 1 unmeasurable/error -> no core
- 1 physics unstable -> READY-candidate

## core not reached classification (heuristic from settle_hold, settle moved_m, task thresholds)

- GOAL_WRONG_FOR_CORE: 38
- TASK: 14
- PHYSICS: 12
- L1_FLAG_NOT_CORE: 9
