# 74fe261d173f4c3ba723090dad57a539 (RSS rebuild eval_1__74fe261d173f4c3ba723090dad57a539): fixer2o, 2026-11-13 (band-rope-cable)

Scene: unchanged. This is the released rebuild (rel 2026-11-13T06:56Z, isaac/scene.usda md5 776a505f). Only the goal state changes.

## Why it failed before
In the L1 rerun of 2026-11-13 (l4f, 19:15Z) the verdict was GOAL INVALID: pass=False, checks_pass=True, stable=False. All 5 checks passed.
The free power_adapter_cable (24 segments) had been posed by hand in the L1 agent's goal, and it kept settling after the settle
period: seg_003..seg_011 moved more than 20 mm, worst seg_007 99 mm.

## Goal used (l1_ref/goal.json = f2o/goal_fin.json)
- Start: the L1 agent's goal (out/doability/goal.json). The adapter and both mechanisms are unchanged (adapter_in_outlet plugged,
  cable_in_adapter plugged).
- The cable's 24 segment poses are replaced by the poses Isaac settles them to, using the relax.py precedent (fixer4c:
  568fcaea, 4638b554, 488fd3c1, 842483a2). Each pass runs a diagnostic copy of level1.py that only dumps poses, then copies
  the final segment poses into the goal. Worst motion per pass: it0 99 mm, it1 59 mm, it2 7.3 mm (stable, all checks pass).
- Minor goal-pose tweak that keeps the intent: the cable rests in its own settled shape, not a hand-built one. The checks, thresholds,
  scene and mechanisms are unchanged.

## Verification
- L1, official level1.py, x3 on rss-fix-l4g (~/rss/fixes2/f2o/74fe/v): pass, stable, 5/5, 0 joint breaks, worst 7.3 mm every run.
- L1 + start on rss-fix-l4m (doab_eval 55662132, level1 471fbd16, measure_start 1423756b): pass, stable, 5/5, worst 7.3 mm.
  Start: stable, and every check agrees with holds_at_start.
