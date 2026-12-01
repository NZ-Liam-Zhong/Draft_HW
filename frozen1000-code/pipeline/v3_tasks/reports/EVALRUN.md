# EVALRUN: frozen-1000 v3 re-grade of the 137 no-bundle scenes (eval-package runner)
Date 2026-11-21. Grader v3 LIVE, each host's toolkit ~/rss/isaac_doab: level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1, negative_control 899a827a, twin_info dd087855 (md5s in each job RESULT.md; identical on rss-pool-s6/s8/s12).
Per scene: NEG, goal-settle, L1 x1 on the settled goal with the v3 task (gs://.../scratch/rewrite_v3/v3/<sid>/task.json copied over doab/task_rss.json), eval-package mode `--bundle <pkg> --task doab/task_rss.json --info doab/doab_info.json` (no twin).
Package resolved from to_gcp/doability/<sid> (else to_gcp/e_triage), scene.usda md5 checked against release_scene_md5.tsv (last row); doab_info.json from the package, else from_gcp/doability_level1/<sid>/doab; goal from goal_map_v3.tsv source, md5-checked.
Jobs (owner v3e, prefix 4_): sm1 (md5 lookup bug, fixed), sm2, x0, b00..b11, x1 (rerun of 2 Kit crashes during settle; both ran fine). Job script: gs://rss-frozen1000-sync/jobpool/inputs/v3e/tk/v3e_tk.tgz; outputs gs://rss-frozen1000-sync/jobpool/out/v3e/<job>/.

## Causes (137 scenes)
| cause | n |
|---|---|
| unmeasurable/error | 48 |
| READY-candidate | 46 |
| neg-control hit | 38 |
| core not reached | 5 |

unmeasurable/error breakdown (48): v3 task args refused by measure (note key): 30; no bundle / md5 mismatch (no run): 11; item name not in stage (tissue_1/ ...): 3; NEEDS_MEASURE:count not implemented: 3; goal deformable_points npy missing: 1

neg-control hit: 38 (L1 pass on settled goal: 29, fail: 9).
core not reached by class: {'GOAL_WRONG_FOR_CORE': 4, 'PHYSICS': 1}.
All scenes are new rows (no earlier v3 run: no bundle). Non-eval sids in the list (5 egoinfinity, 2 openaoe, 1 caryx) have no staged bundle anywhere: fetch_error, not run.
Full table: rewrite/EVALRUN.tsv (RERUN1 columns + core_fail_class/detail).
