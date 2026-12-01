# Grader v3 features (rubric v3, 2026-11-21) -- deploy package for the coordinator

DEV copies only; nothing has been installed anywhere. The coordinator deploys.

## Files (md5 in MD5SUMS)
| file | base (live) | new | what |
|---|---|---|---|
| isaac_doab/doab_eval.py | aae64bd7 | 679a827c | psbug hardening (b81f739f) + v3 measures |
| isaac_doab/level1.py | e065b31a | 41aaeebb | v3 task keys, negative control, goal-settle |
| isaac_doab/goal_settle.py | new | eb25b6e1 | CLI wrapper (level1 --settle-out) |
| isaac_doab/negative_control.py | new | 899a827a | CLI wrapper (level1 --negative-control) |
| respell_v3.py (tool, not toolkit) | new | b187f2c2 | NEEDS_MEASURE:* -> v3 measures (rewrite team) |

Diffs: `doab_eval_aae64bd7_to_v3.diff`, `level1_e065b31a_to_v3.diff` (`patch -p0` on the live files reproduces the md5s,
checked), and `doab_eval_psbugfix_b81f739f_to_v3.diff` (the v3 part alone, on top of the psbug fix).

## Deploy order (one window)
1. doab_eval.py first (or both together), then level1.py, then the two wrappers. level1 41aaeebb also runs with the
   OLD doab_eval (it looks up `V3_MEASURES` with getattr), but a v3 task then gets unmeasurable new measures.
2. Warm workers restart on the toolkit's mtime change (warm_worker.py SRC); v3 CLI modes always run cold.
3. Gate: suite + the identity jobs below. measure_start.py and twin_info.py are unchanged.
4. Do NOT release v3 tasks before this deploy: the LIVE grader refuses count / fraction / side_of / apart / outside /
   on (unmeasurable -> no pass), but reads containment `mode: "whole"` as its origin test (unknown modes are
   ignored there today), so a v3 task on the old grader can pass a "whole" check it would fail.

## What is new (all OPT-IN; a task without these keys runs exactly as before)
doab_eval measures (definitions in the module docstring, "GRADER v3 MEASURES"):
- `count` / `fraction`: group = `items` | `prefix` | `match` (glob), minus `exclude`, dynamic bodies unless
  `include_static`, optional `n_items` (size guard); `check` = a sub-check without `a` (containment / outside /
  side_of / apart / on / upright / height / distance / joint_position / mechanism_state), measured per item with the
  normal arg guards; value = passing count, or the share (`statistic: "fraction"` or measure `fraction`). An
  unjudgeable item -> unmeasurable. Order/permutation independent. Counted names are covered by Level 1's
  name-map guard (NOT VERIFIED on fallback names).
- `side_of`: signed metres past the half-plane through b (thing centre or region box centre); `side` left / right /
  front / behind, `frame` world (viewer right = `view_right_world`, default +x, or `view_frame` +x; behind = up x
  right) or reference (b's axes); `axis` explicit; `mode` centroid | whole; `from` centre | edge.
- `apart`: least surface gap, a LOWER bound (exact LP per convex-piece pair; deformables by points); <= 0 = touching.
- `outside`: 1/0, a's centre outside containment's box / cavity / bag pocket for b (`margin_m` grows the box).
- `on`: a supported by b (lowest point within [-3 mm, support_gap_m 5 mm] of b's top under it) x footprint overlap
  share; 0 if not supported. Rubric "on X" = on >= 0.5.
- containment `mode: "whole"` (rigid a): volume share inside; 1.0 only when every collision vertex / box corner is
  inside (1 mm slack). A deformable is refused.
level1 (task keys / CLI):
- task `settle_s`: motion measured from settle_s; the run lasts >= settle_s + max(1.5 s, every hold_s).
- task `detail_checks`: measured with the same hold windows, `result.detail_checks` + `detail_score`; never gates.
- task `level2_checks_v3`: `result.level2_checks_v3 = {n, status: pending}`; not measured.
- `--negative-control` / negative_control.py: start state, same settle; `negative_control.json` with
  core_already_passing, core_failing_without_clear_margin (rubric #5: > 25% of threshold or > 2 cm),
  core_conjunction_passes_at_start; pass = no CORE check passes.
- `--settle-out DIR` / goal_settle.py: apply goal, simulate (default 6 s), write DIR/goal.json (same format: final
  PhysX poses of each goal pose's body, joints re-measured, deformables as DIR/<name>_goal_points.npy, world frame),
  DIR/goal_settle_report.json (moved_m / turned_deg per pose, core_hold_on_rested). Verify with a normal L1 x3.

## Evidence
- Unit tests (laptop, stub scene, no Isaac): `tests/test_v3_units.py` -> 75/75 pass (tests/unit_run.txt), incl.
  live-grader refusal of every new measure.
- Static: all 1166 released task.json (NAS scan, scan/scan_v3.json): no settle_s / detail_checks /
  level2_checks_v3 key, no count/fraction/side_of/apart/outside/on measure, no containment mode "whole" -> the new
  branches are unreachable for released tasks.
- Identity on released scenes (pool jobs gv3 id1-id4, 12 scenes, released md5 checked; IDENTITY.md): verdicts and
  per-check pass live = dev = live-again on 12/12 (all PASS); dual run (dev doab_eval measuring the live sim's state
  at every sample) 41 x 217 = 8897 check evaluations, 0 mismatches, 0 errors. Result file live vs dev byte-identical
  on 8/12; the other 4 differ only by Isaac run-to-run noise that is as large live vs live.
- Smoke on v3 tasks (gv3 sm1 + sm2, 4 scenes; SMOKE.md): dev L1 PASS x2 with identical values 4/4; live L1 refuses
  the new measures (no pass) 4/4; goal-settle keeps CORE 4/4 (max move 0.5 mm), L1 on the settled goal PASS 4/4;
  negative control clean 3/4, flags EM1-1358.

## Re-gate after the W5 rollback (2026-11-21): L1 suite 124/124
- W5 failed `unit_pointargs` (13 of 14 lines). The cause was not an arg refusal. The test's stub scene `S3` had no
  `_distance_refuse`/`_axes_norm`, the Scene staticmethods added by psbug b81f739f, so the test crashed (AttributeError).
  The code is right and **unchanged: doab_eval 679a827c, level1 41aaeebb, goal_settle eb25b6e1, negative_control 899a827a**.
- Suite update (apply in the window, BEFORE the post-deploy check): `suite_update/test_pointargs.py` 258d62c9 replaces
  `regress/unit/test_pointargs.py` 530d5b15 (also regress_T). It has the same 14 assertions, passes on live aae64bd7 too, and
  cases.json is unchanged. See `suite_update/RATIONALE.md` and the diff.
- Full suite, rss-fix-l4i, isolated `~/gv3_cand/` (run_suite d81df285, cases f36bf3b1, candidate toolkit + updated
  test, --jobs 2): **SUITE PASS 679a827c n_cases=124 failed=[]**, 1667 s (`suite_update/suite_l4i_124.log`).
- Identity was not re-run because doab_eval did not change (12/12 + W5 3/3 stand).
- Gate records gs://rss-frozen1000-sync/deploy/tests/679a827c.json + 41aaeebb.json were rewritten pass=true with the W5
  history kept in the notes. The pass=false versions are in `suite_update/gate_w5_before/`.

## Notes for the rewrite team (found while building)
- `prefix` groups can catch the container of the items (53b75: "pink_" also matches pink_stock_bag): use exclude
  (+ n_items). The 12 pink_stock_bag_wallet_* are valid interchangeable wallets.
- EM1-1358 count sub-check args contain `">": "0.8 vertices+centroid"` (refused by the guard).
- Existing grader gap (unchanged here for identity): containment modes "central_cross_section" and
  "mesh_volume_with_virtual_mouth_cap" (1 released check each) are silently read as the origin test.
- Negative-control findings from the smoke: EM1-1358 CORE `on(dustpan, marble_table)` already holds at the start
  (1.0; FLAG-N unless accepted as a qualifier). EM1-1129 `height(middle_adapter) <= 0.018` fails at the start by
  only 3.2 mm (0.0212), which is not a clear margin.
- Results: IDENTITY.md (12/12 scenes, 0 mismatches in the same-state dual runs) and SMOKE.md (4 scenes, every arm OK).
