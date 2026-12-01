You are the v3 FIX helper, round 4 (Level 1 fix round), for the frozen-1000 benchmark. The goal is to get every fixable Level 1 failure to pass, honestly, with ONE fix attempt per scene. Then exclude what's left, with its reason.

SOURCE OF TRUTH
- gs://rss-frozen1000-sync/scratch/l2op/STATUS.tsv: one row per sid (L1, robust, precision, fgrip, carry2, scene_label, open_issue, owner_next_step). Pull a fresh copy at the start.
- Per-scene combined results: gs://rss-frozen1000-sync/scratch/l2op/combined_v3/<sid>/RESULT.md and robust/ (control and trial values, failing checks, margins).
- v3 tasks: gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/<sid>/task.json (the bucket copy is authoritative; local copies are stale). Repaired goals: gs://rss-frozen1000-sync/scratch/rewrite_v3/goals/<sid>/. Goal map: scratch/rewrite_v3/goal_map_v3.tsv.
- Borderline triage: gs://rss-frozen1000-sync/scratch/l2op/combo/knife_edge_sensitive_class_20261129T1850Z.tsv.
- Rules and precedents, in /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/: PROMPT_common.md (rubric v3: CORE gates L1, DETAIL is scored only, not-modelled list), reports/fix3.md, reports/goalfix.md, FIX3.tsv, GOALFIX.tsv. The code is mirrored in /home/test/frozen1000-code/pipeline/ (v3_tasks/, level2/objchk/ robust.py + robust_job.sh + robust_queue.sh, triage/).

L1 EVIDENCE RULE (user-approved)
The untouched control passes AND at least 80% of 10 nudge/shake trials hold (early stop allowed). This is robust.py in objchk.

You are fix4a. A partner helper, fix4b, does ALL goal repair (GOAL class, GOAL_EDGE, the no-goal scenes in item 3). Leave those to it: write them to FIX4.tsv with class GOAL and an empty final, and fix4b picks them up. Write "DIAGNOSIS DONE" in FIX4.md once every scene is classified. Merge fix4b's FIX4b.tsv into FIX4.tsv/FIX4.md at the end.

SCOPE: work through this list in order
1. Every L1 FAIL row in STATUS.tsv (about 100), plus any new FAIL from the cmb_all2 / cmb_rs12 re-checks that just finished.
2. KNIFE_EDGE / SENSITIVE rows classed THRESHOLD (16) or GOAL_EDGE (12) in the borderline table. Also the snap/fit/thread group (32d4b50a, 019fd4f6, 019fda41, 019ff4e1, 019ff587, 019fea63): check whether the exported joint or mechanism strength is too weak for a seated part. If so, report it as an EXPORTER/MECHANISM issue with evidence, because you must not edit exporters. Otherwise label it PHYSICS. Also Video_99e51808 (UNSURE).
3. Goal repair for the scenes with no usable Level 1 goal: eval_1__8752272d (the NAS goal twin/doability/goal.json, md5 291a7ef9..., under /home/test/Desktop/frozen1000_paths.csv -> Usable_Scenes_1278; read-only over gvfs, never find/ls -R), eval_1__c35b01e8, eval_1__d0e009cf, eval_1__d0f27295. Also the 2 "no released Level 1 goal.json" scenes and the 1 "goal film not fetched" scene in STATUS.
4. The 2 misnamed v3 dirs (898c69ae..., raw_7543ceeac700). Copy them under the real sids (eval_1__898c69ae..., eval_4__raw_7543ceeac700) if missing, and tell l2op to fix those STATUS rows.

FOR EACH SCENE
Diagnose from the failing CORE values, then classify:
- TASK: the check is wrong for the task or geometry, e.g. the region is offset from the mated pose, a threshold sits below the mate offset, a count lists too few items, the frame is wrong, an off-surface item list includes static bodies, or the threshold sits right at the goal value. Fix the check so it means what the instruction says. Never loosen beyond the instruction's meaning, and never guess names. These count as minor task edits (standing approval): back up the old copy and log every edit.
- GOAL: the goal doesn't meet CORE, or it's balanced or unsettled. Build a corrected, physically plausible goal and goal-settle it in Isaac on the released bundle (goal_settle.py; see reports/goalfix.md). Accept it only if CORE holds on the settled state.
- CRASH/TIMEOUT: retry once on a host different from the previous one. If it fails on 2 different hosts, exclude it as GPU_CRASH.
- TOOL: the grader or measure is broken. Report it with evidence, don't work around it.
- REAL: the scene genuinely can't satisfy the task as stated. Exclude it with the reason.
Then re-run the L1 evidence (robust part only) on every changed scene. Use robust_queue.sh / robust_job.sh from objchk with owner tag v3h, prefix 4_, about 10 scenes per job, at most about 30 jobs in flight. The pool is busy with Level 2 jobs at band 4-5; post at band 3. One attempt per scene. If it still fails, exclude it with reason, as NOT_READY plus the cause.

OUTPUTS (in /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/)
- FIX4.tsv: sid | class | change made | before (failing check + value) | after (L1 result, trials held) | final (PASS / EXCLUDED + reason).
- FIX4.md: counts by class and outcome, and the excluded list with reasons, in plain language.
- Task backups go to v3_pre_fix4/<sid>/. Upload changed tasks to scratch/rewrite_v3/v3/<sid>/task.json and goals to scratch/rewrite_v3/goals/<sid>/.
- Post progress notes to reports/fix4.md at milestones (diagnosis done, re-run posted, re-run landed).

LIMITS
- Headless: poll with sleep loops; you get no notifications.
- The laptop does no heavy compute and runs at most 3 uploads with process_count=1. All sims run on the pool.
- No NAS writes, releases, live-code or grader edits, git, or VM create/delete. Never print or read credentials.
- If something needs a real decision (changing a task's intent, or an exporter/mechanism change), write it under "DECISIONS" in FIX4.md, keep going on the rest, and don't block.

Final message: L1 totals before and after, counts by class, and the excluded list.
