# EVALRUN report

All 137 scenes have a row. 126 scenes ran negative control, goal-settle and L1 x1 with the v3 task on the live grader v3, and 11 got no run. The 11 are the 8 non-eval scenes (no bundle anywhere) and 3 eval scenes whose staged scene.usda md5 differs from the release index.

I ran only pool jobs in dry/offline sim, and all bucket access went through the relay VM. The relay rejected one `gcloud storage cp` of `.` once; I re-copied file by file. Nothing was committed or released, and nothing was written to the NAS.

## Counts by cause (137 scenes)

| cause | n |
|---|---|
| READY-candidate | 46 |
| neg-control hit | 38 |
| unmeasurable/error | 48 |
| core not reached | 5 |
| no core | 0 |
| physics unstable | 0 |

- **neg-control hit (38):** 29 pass L1 on the settled goal and 9 fail.
- **core not reached (5):** 4 are GOAL_WRONG_FOR_CORE and 1 is PHYSICS. None are TASK.
- **unmeasurable/error (48):**
  - 30: the v3 task has a `note` key that the measure refuses (`upright`/`containment`).
  - 11: no run (8 non-eval scenes plus 3 md5 mismatches, one each in eval_1, eval_2 and eval_3).
  - 3: item name not in the stage (`tissue_1`).
  - 3: `NEEDS_MEASURE:count` is not implemented.
  - 1: the goal's `deformable_points` npy file is missing.
- **Task rewrite needed:** the 30 refused-`note` scenes need a task rewrite, not a re-run, as do the 3 name-resolution and 3 `NEEDS_MEASURE` scenes.

## Method

- **Toolkit:** each host's live `~/rss/isaac_doab`: level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1, negative_control 899a827a, twin_info dd087855. The md5s are recorded in each job's RESULT.md and are identical on rss-pool-s6, s8 and s12.
- **Package resolution:** from `to_gcp/doability/<sid>`, falling back to `to_gcp/e_triage`.
- **Files:** scene.usda md5 is checked against the release index. `doab_info.json` comes from the package, else from `from_gcp/doability_level1/<sid>/doab`. The v3 `task.json` replaces `doab/task_rss.json`. The goal comes from `goal_map_v3.tsv` and is md5-checked.
- **Eval-package mode:** `--bundle <pkg> --task doab/task_rss.json --info doab/doab_info.json`, with no twin.
- **Jobs (owner v3e, prefix 4_):**
  - sm1: failed on a tab-matching bug in the md5 lookup.
  - sm2: passed.
  - x0 (the 10 scenes that would not run) and b00–b11 (about 10 scenes each).
  - x1: reran the two scenes that hit a transient Kit crash during settle. Both ran fine.
- **Peak load:** at most 13 jobs were in flight, under the ~30 limit.
- **Job script:** `gs://rss-frozen1000-sync/jobpool/inputs/v3e/tk/v3e_tk.tgz`, md5 a5344b65.

## Files
- `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/EVALRUN.tsv` (RERUN1 columns plus `core_fail_class` and `core_fail_detail`)
- `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/EVALRUN.md`
- Job outputs: `gs://rss-frozen1000-sync/jobpool/out/v3e/<job>/`
- Local work dir: `/tmp/v3e_work/` (collector `collect_eval.py`, job generator `mkjob.sh`, the job script in `tk/`)
- Relay staging: `/tmp/v3e_stage/`
