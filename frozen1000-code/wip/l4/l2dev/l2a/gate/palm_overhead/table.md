# palm_overhead (l2a) — planner_lib.py a5ad9105 (v2), base live 23ca8515 (toolkit 340c8a78)
Change: empty-gripper approach (free_gripper_to/_free_plan) and post-release / failed-grasp rise (_escape_up) only along
swept collision-checked moves (straight clear height, else RRT-Connect, else alternative grasp, else no_path) instead of
blind moves through the scene's recorded robot arms. v1 had a 3rd branch (rrt_low carry transit) that caused 1 control
regression (8f13a9 g0); v2 drops it (it fired in no cluster run, checked in all logs), so v1 cluster results carry over.
Jobs: gs://rss-frozen1000-sync/jobpool/out/l2a/<job>/ (08d6e3 = v1 toolkit, d2a742 = v2 toolkit, 340c8a = live baseline)

## Cluster (palm hit /root/Robots/{left,right}_arm; census verdict guard fail/relaxed) — 14 groups
| group (job) | live 340c8a | v1 | v2 |
| 04293b g1 | guard | strict | strict |
| 2770f5 g0 | guard | strict | |
| 2d0b67 g12 | guard | strict | |
| 371bd3 g0 | guard | strict | |
| 4452a8 g3 | guard | strict | |
| 595c1f g4 | guard | strict | |
| 690f84 g18 | guard | strict | |
| 8a3fd8 g0 | relaxed palm-on-arm (base1 rerun) | strict | strict |
| cd304c g0 | guard | strict | |
| cd9cc2 g1 | guard | strict | |
| d8e65c g1 | guard | strict | |
| f817d1 g0 | fail palm-on-arm (base1 rerun) | strict | strict |
| 236590 g0 (EM1-0366) | guard | start_refused (infra), rerun strict | |
| b55038 g0 | guard (arm) | relaxed: palm brushes deformable newspaper 4 mm (different cause) | |
=> 13/14 strict (was 0), 1 relaxed.

## Strict controls (random strict-passing groups)
| 16877b g0 | strict | strict | |
| 1e8670 g1 | strict | strict | |
| 4486ab g1 | strict | strict | |
| 4f9243 g0 | strict | strict | |
| 4f9243 g2 | strict | strict | |
| 595c1f g10 | strict | strict | strict |
| 595c1f g13 | strict | strict | |
| 8f13a9 g0 | strict | FAIL (rrt_low branch, removed in v2) | rerun pending (claim lost, requeued 04:3x) |
| 477d2a g0 (833f6d) | strict x2 | fail slip x2 (6 g tag_socket_1) | see note |
| 4f3aa9 g7 | strict | budget timeout (no result json; long scene) | |
Note 477d2a g0: base and patched send IDENTICAL gripper commands (level2_log.json, every move_to/close) up to t=24.63 s;
only the resting pose of the 6 g part after the 2nd failed lift differs (chaotic contact; next grasp yaw 206.4 vs 201.4).
Base also fails t1 there (3 slips) and passes only on t2. Marginal group, not a motion change by this diff.

## Extra controls on v4 toolkit 987cdfe0 (= v2 + an escape-check variant that never triggered in these runs; same code paths as v2 here)
595c1f g10, 1e8670 g1, 4f9243 g0, 16877b g0, 4486ab g1 (controls) and f817d1 g0, 04293b g1, 690f84 g18 (cluster): 8/8 strict.
