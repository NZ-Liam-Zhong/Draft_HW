# Grader v3 smoke on v3 tasks (pool jobs gv3 sm1 + sm2, 2026-11-21)

4 released scenes, released goal, task.json replaced by a v3 rewrite task (rewrite/out drafts of 2026-11-20 ~21:00,
respelled with respell_v3.py; copies in smoke/tasks/ -- the rewrite has since edited some of them, this tests the
grader features, not the final task content). Per scene: dev L1 x2, negative control, goal-settle (6 s) -> dev L1
on the settled goal, and LIVE L1 on the v3 task.

| scene | features | dev L1 x2 | live L1 | negative control | goal-settle | L1 on settled goal |
|---|---|---|---|---|---|---|
| egoinfinity__53b75 (sm1) | count x2 (prefix), detail 9, level2_v3 1, settle_s 4 | PASS, PASS (6, 3; detail 9/9) | no pass: count unmeasurable | OK: 0 core pass at start (0, 0; detail 0/9) | core holds, 0 m moved | PASS |
| caryx__EM1-1129 (sm2) | side_of (reference), mechanism_state, height, detail 3 | PASS, PASS (side_of +0.094 m) | no pass: side_of unmeasurable | OK: 0 core pass; height (core 1) fails WITHOUT clear margin | core holds, max 0.5 mm | PASS |
| caryx__EM1-1358 (sm2) | count (tissue_), on, detail 3 | PASS, PASS (3; on 1.0) | no pass: count, on unmeasurable | FLAG: core 1 on(dustpan) already passes at start | core holds, 0 m | PASS |
| egoinfinity__5f8a2 (sm2) | containment x2, apart, detail 1 | PASS, PASS (apart 0.102 m) | no pass: apart unmeasurable | OK: 0 core pass at start | core holds, max 0.5 mm | PASS |

- Dev L1 repeats identical (value-level) on all 4; run length 5.5 s = settle_s 4 + 1.5 s hold; detail_score and
  level2_checks_v3 {n, status: pending} reported, never gating.
- Live grader: never passes a v3 task with new measures (refuses as unmeasurable) -> deploy before releasing v3 tasks.
- Negative control did its job: EM1-1358 core 'on(dustpan)' is true in the start state (task problem for the rewrite
  team, rubric #5); EM1-1129 core 1 (height) fails at start only by < 25% / 2 cm.
- sm1 also had EM1-1129, which failed in twin_info (pack missed twin/ref/camera.json; grader not involved). Repacked,
  rerun in sm2 (above).
Raw: results/sm1, results/sm2 (summary.txt, out.tgz incl. settled goal.json/npy).
