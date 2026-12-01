# Frozen-1000 v3 re-grade: label draft (Level 1 only; Level 2 PENDING), after FIX3

Rule applied (coordinator): start-must-fail gate applies to the CORE checks together. FIX3 (task fixes + re-run, owner v3f) changed 42 task.json files (backups in v3_pre_fix3/, log FIX3.tsv) and re-ran 70+ scenes (negative control + goal-settle + L1 x1, live toolkit).

| label | before FIX3 | after FIX3 |
|---|---|---|
| READY | 602 | 626 |
| READY_WITH_LIMITATIONS | 210 | 232 |
| NOT_READY_YET | 164 | 104 |
| NO_CORE (incl. NO_DISCRIMINATING_CORE) | 24 | 38 |
| total | 1000 | 1000 |

READY + READY_WITH_LIMITATIONS = 858 (85.8%), subject to Level 2 (was 812).

Limitation kinds (READY rows; a scene can have several): power/sound/LED 61, other 50, wipe/clean 45, seal 43, fold/crease 42, adhesion/label 10, wrap 7, tension/tightness 5, marking/writing 2, tension 2, connector reseat 1, machining/cutting 1.

NOT_READY causes now (104):
- core not reached (goal does not meet core) (goal repair), 26
- no bundle / md5 staging (no bundle), 18
- GPU/Kit crash (GPU crash), 18
- core not reached (goal does not meet instruction count) (goal repair), 12
- tool/asset limitation (tool bug), 11
- goal physics-unstable after settle (goal repair), 11
- core not reached (physics) (goal repair), 7
- core not reached (task threshold/definition) (task fix), 1

NO_CORE (38): nothing modelled 24, no discriminating core (start passes all core) 14.

## Plain-English summary
Of the 1000 scenes, 858 now pass Level 1 on the new grader (812 before this round). 626 are clean READY. 232 are READY with limitations: something the instruction asks for can't be simulated (seals, power or LEDs, wiping, folds, adhesion), so we grade contents or end position only. 104 are not ready yet, down from 164. 38 have no gradable core (NO_CORE): 24 where nothing modelled changes start to end, and 14 where every core check already passes at the start (round trips, or a goal identical to the start), so they cannot discriminate. About 56 of the 104 still need a better goal (the goal does not meet the core or the instruction's counts, or does not hold under physics). 18 have no bundle, 18 keep timing out or crashing on the GPU, 11 hit tool limits, and 1 needs a human decision (an eval scene whose compartment cannot hold the four parts the instruction names). This round fixed 42 tasks, mostly checks that contradicted the task's own geometry: toner and relay seats whose mated pose lies outside the socket box, thresholds below the mate offset, counts over fewer items than required, wrong containers and regions, and "upright" checks that meant lying flat. Level 2 (gripper doability) is still running, so every row shows level2_status = PENDING and READY is not final until it lands.

Not re-run: 10 GPU-crash scenes (and raw_81aa) that had to go to a host other than rss-pool-s8, because only s8 is alive. The 6 scenes that crashed on s6 ran on s8 and timed out again in the negative control (900 s), so those crashes look scene-specific rather than host-specific. Two retry jobs (4_v3f_r01 for the s8 scenes, 4_v3f_r02 for the 019fe5b7 re-spell, 112768 staging retry and f0cf settle-crash retry) are still queued with no runner. 019fe5b7 therefore shows its first-run result (the re-spelled task is uploaded but unrun), 112768 is a staging failure and f0cf a settle crash.

Files: rewrite/LABELS_v3.tsv (updated in place; pre-FIX3 copy LABELS_v3_pre_fix3.tsv), FIX3.tsv (task edits), FIX3_label_changes.tsv, v3_pre_fix3/ (task backups), fx3job/ (job package, results in res/).
Caveats: limitation kinds are keyword-bucketed from not_modelled strings. 12 'TASK' scenes got no task change (the instruction names all items and the goal falls short), so they moved to goal repair.

