## FIX3 report

Label totals went from 812 to 858 passing Level 1 (READY plus READY_WITH_LIMITATIONS). Two retry jobs never ran because no runner claimed them.

| label | before | after |
|---|---|---|
| READY | 602 | 626 |
| READY_WITH_LIMITATIONS | 210 | 232 |
| NOT_READY_YET | 164 | 104 |
| NO_CORE | 24 | 38 |

NO_CORE now includes 14 scenes marked NO_DISCRIMINATING_CORE.

**Task fixes.** I edited 42 `task.json` files, with backups in `v3_pre_fix3/` and the edit log in `FIX3.tsv`.
- **Toner and relay seats (7 scenes):** the mated pose lies outside the socket box, so I replaced the box check with a region around the mate point.
- **Other check repairs:**
  - Distance thresholds below the mate offset (GX011319 ×2).
  - Wrong region frame (347354).
  - Wrong container (112768).
  - "Inverted" check pointing the wrong way (GX011509).
  - Counts over too few listed items (c5e968, 019fea1c, 019fec35).
  - "upright" meaning lying flat (b646, 7ef6).
  - Support-gap on tall tag stacks (8686, ae1b).
  - 019fe5b7: per-dome boxes.
  - 019ff50b: the board-seat distance moved to DETAIL.
  - GX011137: the wrist zones are floating volumes, so the weights-out-of-pouch distance became CORE and the zones DETAIL.
- **4 unmeasurable names:** fixed. For raw_019ff440 I removed the corner-screw check and labelled it not modelled. I did not guess names.
- **14 start-passing scenes:** none could be tightened by meaning, so I marked them NO_DISCRIMINATING_CORE and kept the checks.
- **12 TASK cases:** no task change. The instruction names all items and the goal (the clip end) falls short, so they moved to goal repair.

**Re-run** (`4_v3f_*`, 8 jobs, all on rss-pool-s8):
- 22 of 28 changed scenes pass.
- 24 of 27 goal-repaired scenes pass. 57a673dd and fb51a9f7 failed on re-settle, and the third failure was a timeout.
- The 6 GPU-crash scenes that crashed on s6 ran on s8 and timed out again at 900 s in the negative control. These look scene-specific, not host-specific.
- GX011509 timed out the same way.
- f0cf crashed in settle (exit 139).
- 112768 failed staging.
- 019fe5b7 still fails (goal side).
- 8686 passes 7 of 8 and 7ef6 is geometry-infeasible; both need a human.

**Not done.**
- **Different-host retry:** the 10 s8-crashed scenes and raw_81aa need a host other than s8, and only s8 is alive. Jobs `4_v3f_r01` (those 10 scenes) and `4_v3f_r02` (019fe5b7 re-spell, 112768, f0cf) sat unclaimed for over an hour. They are still queued, so their results are not in the labels.
- **019fe5b7:** I re-spelled the task after the first run and uploaded it. It is unrun, so the label shows the first-run result.
- **Level 2:** still pending for every row.

**Files**, in `rewrite/`:
- `LABELS_v3.tsv` (updated in place) and `LABELS_v3_pre_fix3.tsv`
- `SUMMARY_v3.md` and `SUMMARY_v3_pre_fix3.md`
- `FIX3.tsv` and `FIX3_label_changes.tsv`
- `v3_pre_fix3/`
- `fx3job/`, the job package, with results in `fx3job/res/`

I uploaded the changed tasks to `scratch/rewrite_v3/v3/` and the job package to the pool bucket. There were no NAS writes, releases, live-code edits, git operations or robot contact.
-spell, 112768 staging retry and f0cf settle-crash retry) are still queued with no runner. 019fe5b7 therefore shows its first-run result (the re-spelled task is uploaded but unrun), 112768 is a staging failure and f0cf a settle crash.

Files: rewrite/LABELS_v3.tsv (updated in place; pre-FIX3 copy LABELS_v3_pre_fix3.tsv), FIX3.tsv (task edits), FIX3_label_changes.tsv, v3_pre_fix3/ (task backups), fx3job/ (job package, results in res/).
Caveats: limitation kinds are keyword-bucketed from not_modelled strings. 12 'TASK' scenes got no task change (the instruction names all items and the goal falls short), so they moved to goal repair.

