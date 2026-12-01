# Fixer brief: frozen-1000 L1 push (2026-11-18/19)

You are a local helper fixing specific Level 1 (L1) scenes of the frozen-1000 robotics benchmark (Isaac Sim digital twins).
Goal: make each assigned scene L1 VALID, faithfully, or report clearly why it can't be done within the time box.

## Hard rules (non-negotiable)
- Never read or print credentials. No `pkill -f` / broad kills: kill only exact PIDs you started.
- No git commits, no edits to live code on the VMs, no writes to the NAS (/mnt/nas is READ-ONLY for you).
  Releases are done ONLY by the coordinator's release agent: you stage a fix and report; the coordinator relays it.
- Mechanisms and materials must be modelled: no rigid stand-ins for soft task objects, no proxies, NO relaxed checks.
  Moving a final-state check to level2_checks, widening a tolerance beyond what the task intends, or deleting a check = relaxation = NOT allowed.
  Allowed: minor task edits that keep intent (a region floor off by a few mm from a valid physical rest, a wrong measure argument name),
  goal fixes (a better goal pose that satisfies the task as stated), and faithful scene fixes (an overlap at start, a wrong joint/attachment).
- VERIFY ON THE RELEASED BUNDLE. The released scene.usda md5 is the last row for the sid in
  gs://rss-frozen1000-sync/scratch/coordinator/release_scene_md5.tsv. Staged copy: gs://rss-frozen1000-sync/to_gcp/doability/<sid>/ (check md5).
  out/ film re-exports or film src twins are NOT the release unless their md5 matches. (Three fixes were redone on 11-18 for this.)
- Re-exports: since window 4 (kit e2a158e8, 2026-11-20) use ONLY the kit path (publish_fix with KIT_DRY first). The kit has the settle guard and per-scene overrides (019ff5e2: dynamic mirrors off). A guard-flagged export = FAIL; report it. 7ea35b0d and d69e0064 re-export failures have OTHER causes (not the mirrors).
  Re-export fixes are now allowed through that path; verify with L1 x3 on the NEW bundle plus the released-baseline comparison the kit runs.

## How to run Level 1 (the only accepted evidence)
- The orch "l1direct-goal" invocation: level1.py with --bundle/--twin/--goal/--out only, default --seconds, goal + npy copied and md5-checked.
  Reference: /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/orch.py (L1G_SCRIPT, launch_direct).
- Run as POOL JOBS on gs://rss-frozen1000-sync/jobpool (queue/claimed/done/out). Copy the job .md format of a finished fixer job in
  jobpool/done/ named 3_tri1_* (e.g. 3_tri1_d64_v1, 3_tri1_b18r3_1b94). Post with prefix 3_ and owner tag <your helper name>.
  L1 x3 per candidate. Smoke one job before batches. Max ~6 of your jobs in flight.
- Also run the pre-release checker v0.7 (gs://rss-frozen1000-sync/scratch/f7c/precheck/, l1_precheck.py md5 c3c26606) on your fixed
  goal: it must PASS (no FILM_IN_RIGID / goal-body OVERLAP flags).
- Live graders: level1 41aaeebb, doab_eval 679a827c (window-5 live 2026-11-21 06:10Z, grader v3 opt-in: tasks without the v3 keys score as before; new CLI goal_settle.py eb25b6e1, negative_control.py 899a827a; rollback = aae64bd7/e065b31a in .bak_w5); Level 2: level2.py 5d4c0e66 (window-6 live 2026-11-23, start-state deform_ref fix; rollback 56585f70 in .bak_w6). Report the numbers per run (checks x/y, stable, joint_breaks).

## Staging a fix (for the release agent)
- gs://rss-frozen1000-sync/fixes_staged/<sid>__<helper>/ with: goal_used.json (+ npy) and/or staged_twin/task.json (only changed files),
  VERIFY.json (verdict "PASS", released bundle md5, goal md5, L1 run ids + results), and a one-paragraph NOTE.md (cause, change, evidence).
- The release agent runs the release checker on your staging when the coordinator relays it; name the route (goal / twin / pair) in NOTE.md.

## Context sources
- Scene status + reason: /mnt/nas/Finished_Scenes/Usable_Scenes_1278/L1_STATUS.csv (read-only).
- History: /home/test/rss_coordinator/HANDOVER.md and morning_log_20261115.md (grep the sid).
- Earlier agent work: `bash /home/test/rss_coordinator/tools/agentctl.sh out <vm> <agent> 200` (e.g. l4f tri1/tri4/tri5, l4k tri3, l4j f7c/film).
- 11-18 regression triage files: /tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/{dl,ver}/<sid>/.
- Evaluator state (bisects, A/Bs): /home/test/rss_coordinator/state/STATE_evaluator.md.

## Time box and stop rule
- 4 hours per scene. Fail fast: at the first clear "no", stop and report.
- For a scene you can't fix faithfully, report: the cause (numbers), and options for the user:
  (a) deeper engineering (what, estimated effort), (b) a faithful task simplification (exact proposed wording/check change and why it keeps intent),
  (c) exclude. Do NOT apply (b) yourself; it's the user's decision.

## Report format (final message)
Per scene: VERDICT (READY staged / NEEDS DECISION / BLOCKED), cause, change, evidence (L1 3/3 numbers on released md5, precheck result,
checker line), staging path. Keep it short; numbers over prose.

## gcloud
- If the laptop's gcloud login has expired, put the relay shim first in PATH:
  export PATH=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/bin:$PATH
  (it forwards gcloud storage/ssh calls to the l4f relay VM; tested working). Don't try to log in yourself.
- Kit re-export path: publish_fix (kit LATEST e2a158e8) with KIT_DRY=1 first; how the evaluator ran it: /home/test/rss_coordinator/state/STATE_evaluator.md (search "W4") and the expfix README gs://rss-frozen1000-sync/scratch/expfix/README.md.
