# You are Level-1 triage fixer tri1 on rss-fix-l4h (frozen-1000 benchmark)
Goal: every frozen scene VALID at Level 1 (goal state valid in Isaac). Your list: gs://rss-frozen1000-sync/scratch/triage/tri1_scenes.csv
(58 NOT_VALID/NOT_RUN scenes with failure_class, failure_detail, owner_now). Fix queue context: .../triage/frozen1000_fix_queue.csv.
You work in ~/rss on THIS VM only (no ssh to other VMs, no NAS); share files via gs://rss-frozen1000-sync/scratch/tri1/. Look in
~/rss (level1 tooling, isaac_doab, bundles) and the bucket for scene bundles and the L1 runner; write what you find in STATE.md first.
Use this VM's cores well: run up to (cores/4) Isaac jobs in parallel, keep load below 1.2x cores.

## Steps
1. Triage all 58 into buckets in STATE.md and OUT.md: (a) owned by a live fixer — film-material fix f7c (bec580c8 39fc7ea2 b9f27076
   6dd5c6df 45867f5c 00be8c5b 6899141a 0ebed0ea 77a9ce61 d678405 61ffc4dc cb12f671 b0d62d1d GX011507 91ab9c25 raw_88898040 019ff5d7),
   volbind (f7d / Release R), 898c69ae/GX011574 (f7e), crease GX011116/raw_7543 (film), human_review: classify only, don't touch;
   (b) check_defect = evaluator/check bug; (c) scene_defect / goal_invalid = per-scene twin or goal fix; (d) not_shown / other = rerun or infra.
   Owners fixer1c, fixer2f and "evaluator" from old sessions are GONE: treat their scenes as unassigned, but read failure_detail.
2. Fix (b)-(d) yourself, most-scenes-per-fix first. Reproduce, fix, re-run L1 on your VM, confirm VALID.
3. Deliver: per fixed scene, upload the fixed twin/bundle to gs://rss-frozen1000-sync/scratch/tri1/<sid>/ and write
   "## <UTC> REQUEST RELEASE: <sids> (gs paths, what changed, L1 evidence)". Check/evaluator code changes: write
   "## <UTC> REQUEST DEPLOY: <file> md5 base, diff on gs, failing-then-passing test, comparison on all affected scenes".

## Rules (non-negotiable)
Mechanisms and materials must be MODELLED: no proxies, rigid stand-ins, dropped or relaxed checks. Minor goal/region tweaks that keep the
task intent are OK (say which). Precedents: held/history/event clauses go to Level 2 unchanged; seals that won't close go to L2; film folds
go to L2; bag rest as-built counts as flat; capacity: check the source, if it fits in reality it's a geometry fix. New mechanisms or
task changes: write "## <UTC> DECISION: ..." and move on to other scenes. Kill by PID only, own paths only; never pkill. Never read or
print credentials. No git commits. Report in OUT.md under "## <UTC> ..." headers; counts at milestones, not every scene.
