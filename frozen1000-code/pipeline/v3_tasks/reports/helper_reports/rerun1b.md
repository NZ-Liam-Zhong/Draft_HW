The re-run is in flight, and I'll finish the collection and report when the results land.

- **Goal map:** `rewrite/goal_map_v3.tsv` is complete. It has 156 scenes with a goal found and 3 with no goal anywhere. The 6 NO_BUNDLE scenes are listed as `NO_BUNDLE`.
- **Re-run set:** 570 scenes. That is 540 not-READY scenes (the 549 in triage minus the 9 with no goal or no bundle) plus 30 random READY scenes as the control.
- **Job inputs:** I added the 150 fetched goals to the existing 833 released goals (983 in total) and uploaded them. The jobs use the live toolkit already on the hosts (`level1.py`, `doab_eval.py`, `goal_settle.py`, `negative_control.py`). Each run records their md5s in `md5s.txt`.
- **Posting:** a poster on the relay VM is posting jobs `4_v3r_r00` to `r56`, 10 scenes each, keeping at most 40 in flight. 37 batches were posted by the last check and 16 jobs were claimed.
- **Waiting:** a background loop polls `out/v3r/*/RESULT.md` every 5 minutes until all 57 are back.

Once they are, I'll write `RERUN1.tsv` and `RERUN1.md` with the `change_vs_triage` column. For scenes still failing on "core not reached", I'll classify them as GOAL_WRONG_FOR_CORE, PHYSICS or TASK.

The poster survived: it's still running on the relay, with `r39` the last batch posted. The killed task was only the SSH wrapper I used to start it.

The background wait loop is still polling. It has seen no results yet, since the first jobs have only just been claimed. I'll finish the collection and write the report when the results come in.

Results are in for 55 of 57 jobs, and I've drafted the classification. Jobs r44 and r49 (20 scenes) are still running. I'll write the final files once they finish.

The re-run on the live v3 graders is finished: 570 scenes ran in 57 jobs (`4_v3r_r00` to `r56`). 234 are now READY-candidate, up from 451 − 28 control = 423… no, up from 0 of the 540 non-READY scenes in triage, with 205 of those 540 now READY (234 minus the 29 READY controls). The counts below are mine; the catch is that 137 scenes never ran because they have no bundle.

Each job used the hosts' live toolkit (level1 41aaeebb, doab_eval 679a827c, goal_settle eb25b6e1, negative_control 899a827a). Each run's `md5s.txt` records the md5s.

**Files** (in `rewrite/`):
- `RERUN1.tsv` and `RERUN1.md`
- `goal_map_v3.tsv`: 156 goals found, 3 with no goal anywhere, and the 6 NO_BUNDLE scenes.
- `rerun_sids.txt`

**Counts by cause** (570 scenes):

| cause | scenes |
|---|---|
| READY-candidate | 234 |
| unmeasurable/error | 199 |
| core not reached | 73 |
| neg-control hit | 33 |
| no core | 22 |
| physics unstable | 9 |

**Change vs triage:**
- 163 neg-control hit → READY.
- 38 unmeasurable/error → READY.
- 4 core not reached → READY.
- 1 physics unstable → READY.
- 271 unchanged.
- The rest moved between failing causes. The largest are 22 unmeasurable/error → neg-control hit and 12 neg-control hit → core not reached.

**Control:** 28 of the 30 READY controls stayed READY. The other two died with a `FileNotFoundError` on the settled goal or `twin/scene.py` (`openaoe__raw_019ff59e…t0160` in `r54`, `egoinfinity__Video_9eba786d8f42` in `r56`). I haven't looked into why.

**The 199 errors:**
- 137 scenes have no staged `isaac/` plus `twin/` bundle in `to_gcp/doability`. They are mostly eval_1 to eval_4 scenes that exist only as eval-package scenes with a `scene.usda` in `to_gcp/e_triage`. Their goals are fetched, but they can't run until someone converts them. This is the same failure as in triage.
- The other 62 are real task or tool errors: unmeasurable names (including `NEEDS_NAME`), a few `twin_info.py` failures, and grain-points copied unchanged.

**Core not reached (73), classified by a heuristic:** it uses whether the core held during goal-settle, how far the goal moved, and the task thresholds. Treat it as a guide, not a verdict.
- GOAL_WRONG_FOR_CORE: 38. The goal doesn't satisfy the core and barely moves, for example count 7 where 8 is needed, or containment 0.0.
- PHYSICS: 12. The goal moves more than 2 cm when it settles.
- TASK: 14. The core held in settle but the L1 value is below the threshold, for example count 28 against ≥ 29.
- L1_FLAG_NOT_CORE: 9. All core checks pass but the L1 pass flag is still false.

**Settle errors:** the 27 goal-settle failures have their settle error recorded in `RERUN1.tsv`.

**Not run:** the 6 NO_BUNDLE scenes and 3 scenes with no goal anywhere.

No robot contact, VM changes, git operations or NAS writes. Bucket access went through the relay VM, with staging in `/tmp/v3r_stage/` on it.
