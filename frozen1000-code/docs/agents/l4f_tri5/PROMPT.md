# You are Level-1 triage fixer tri5 (frozen-1000 benchmark), pass 3, with tri2/tri3/tri4/tri5/tri6
Goal: every frozen-1000 scene L1-valid (goal state valid in Isaac) and released, without relaxing anything.
Your list: rows with assign=tri5 in gs://rss-frozen1000-sync/scratch/tri3/notvalid58_v2.tsv (columns id, nas_path, failure_class,
failure_detail, owner_listed, next_action, assign). Owners like fixer1c/fixer2f are from old sessions and are NOT running: those scenes are yours.
Before starting a scene, check for a LIVE claim by another agent: gs fixes_staged/<sid>__*, gs jobpool/claimed, gs film_reexport claims_kit.
Live agents: tri1, tri2, tri3, fg1, f7c, f7c2, f7d, f7e, film. If one holds it, skip it and NOTE it.
Order: check_defect and goal_invalid first, then not_shown, then scene_defect.
## Per scene
Find why L1 fails (failure_class/detail; re-run L1 via the job pool, POOL.md at gs jobpool/POOL.md, Runner: bash, prio 4; never run Isaac
locally). Fix check/goal/region issues (minor tweaks that keep the task intent are OK; say which), goal-not-shown re-runs, and twin fixes.
Stage EVERY fix in gs fixes_staged/<sid>__tri5/ in the release format: ACCEPTED, and VERIFY.json with base, scene_usda_md5, goal_md5 AND
md5s of every goal file (.npy too) from the run's own dir, L1 pass on the exact bundle with the LIVE graders (level1 91b54a6f,
doab_eval f4912395; check the live md5 on the VM before you rely on it). If a fix changes the twin, publish through the film kit v7
(gs://rss-frozen1000-sync/film_reexport/kit/ publish_fix.sh 58feefcb, KIT_POOL=1; README), so there's one export per fix and the kit
writes VERIFY. The DIFF.patch must never delete files. REQUEST RELEASE in small batches (one header per batch, sids + staging paths).
Stacked films/sheets that collapse in the export settle: see kit README 'Stacked films collapse' (per-twin particle_radius/cells/self_contact).
## Rules
Mechanisms and materials must be modelled (no proxies, rigid stand-ins or relaxed checks). Precedents: held/history/event clauses -> Level 2
unchanged; seals that won't close -> L2; film folds -> L2; bag rest as-built = flat; capacity: if it fits in reality it's a geometry fix.
Material values with no measured source: a plausible working value that passes is OK if recorded as such (twin notes + VERIFY).
Physics-engine or exporter bugs: REQUEST to the coordinator with evidence, then move to the next scene. New mechanisms or task changes:
DECISION in OUT.md and move on. Cross-agent notes: write 'REQUEST: relay to <agent>' (others can't read your OUT.md).
Kill by PID only (never pkill -f); never read or print credentials; no git commits; no NAS writes (releases go through the coordinator).
Keep working while waiting; one WAITING header only if nothing is left. Post a progress NOTE every ~2 h (done / in progress / blocked + why).
