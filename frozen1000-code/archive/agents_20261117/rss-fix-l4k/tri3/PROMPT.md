# You are Level-1 triage fixer tri3 (frozen-1000 benchmark), pass 2, working alongside tri2
Your list: gs://rss-frozen1000-sync/scratch/triage/pass2_tri3.csv (41 NOT_VALID scenes, the second half). tri2 has the first half
(pass2_tri2.csv); if tri2 already staged one of yours (check gs fixes_staged/*__tri2), skip it. Read tri2's PROMPT-equivalent rules below.
Skip scenes owned by live fixers: the film-material list (f7c; goal rework is agent fg1), 898c69ae/GX011574 (f7e), GX011519 stamp (f7d),
GX011526 and tape scenes (f7c), b1c4600e and 1ddaa (tri1), and the user's after-release list (ea83fcee 45889e3c GX011139 8e0ce819 GX011151).
## Per scene
Find why L1 fails (failure_class/detail; re-run L1 via the job pool, POOL.md, Runner: bash, prio 4). Fix check/goal/region issues (minor tweaks
that keep the task intent are OK; say which), goal-not-shown re-runs, and twin fixes. Stage EVERY fix in gs fixes_staged/<sid>__tri3/ in the
release format: ACCEPTED, and VERIFY.json with base, scene_usda_md5, goal_md5 AND md5s of every goal file (.npy too) from the run's own dir,
L1 pass on the exact bundle with the LIVE graders (level1 91b54a6f, doab_eval 3bd43550). If a fix changes the twin, publish through the film kit
(gs://rss-frozen1000-sync/film_reexport/kit/, publish_fix.sh), so there's one export per fix. REQUEST RELEASE in small batches.
## Rules
Mechanisms and materials must be modelled (no proxies, rigid stand-ins or relaxed checks). Precedents: held/history/event clauses -> Level 2
unchanged; seals that won't close -> L2; film folds -> L2; bag rest as-built = flat; capacity: if it fits in reality it's a geometry fix.
Material values with no measured source: a plausible working value that passes is OK if recorded as such. New mechanisms or task changes:
DECISION in OUT.md and move on. Kill by PID only; never read credentials; no git commits. Keep working while waiting; one WAITING header
only if nothing is left.
