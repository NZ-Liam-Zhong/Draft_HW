# TRIAGE v3 (grader v3 CANDIDATE, L1 x1 on settled goal)

Scenes: 1000 (pending 0)

| cause | n |
|---|---|
| READY-candidate | 451 |
| unmeasurable/error | 262 |
| neg-control hit | 195 |
| core not reached | 63 |
| no core | 22 |
| physics unstable | 7 |

## Top failing check patterns (measure, count of non-READY scenes with a failing core check of that measure)

- count: 86
- containment: 25
- distance: 20
- joint_position: 14
- side_of: 12
- encircles: 6
- upright: 6
- mechanism_state: 6
- fill_fraction: 5
- NEEDS_MEASURE:count: 4
- NEEDS_MEASURE:mated_pose: 3
- fraction: 2
- apart: 2
- NEEDS_MEASURE:threaded: 2
- on: 1

## unmeasurable/error breakdown (262)
- no released goal (NAS level1/doability/goal.json absent, none staged): 153 (a 14-scene fixes_staged goal rerun, job g01, was still running at write time)
- unmeasurable core check / other (side_of "b is required", args refused, NEEDS_MEASURE:*, count prefix without twin body): 76
- goal-settle failed (no L1 run): 27
- no bundle anywhere (898c69ae..., 4x eval_1__, "eval (removed from NAS)", raw_7543ceeac700): 6
Note: "no core" = n_core 0 in v3 task. Neg-control hit = a CORE check already passes at start (or conjunction passes).
