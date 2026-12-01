# Job crease_e9654d75bf5cd93cfe68357f_9f070a (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Purpose: crease re-export of ONE scene egoinfinity__df94ce7fe9654d75bf5cd93cfe68357f through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
## Setup
mkdir -p ~/rss/pool/film && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob.sh ~/rss/pool/film/filmjob.sh
## Run (foreground; exit 0 always, outcome in RESULT.md)
bash ~/rss/pool/film/filmjob.sh crease_e9654d75bf5cd93cfe68357f_9f070a egoinfinity__df94ce7fe9654d75bf5cd93cfe68357f crease 9f070a9ea2e041103dc373a5e0b3fc2f
Expects: shared usd_export = toolkit MANIFEST_9f070a9ea2e041103dc373a5e0b3fc2f.txt shared_usd_export (else FAILED without running). Do not edit the toolkit or the checks.
## Output (uploaded by the script): jobpool/out/film/crease_e9654d75bf5cd93cfe68357f_9f070a/ RESULT.md (first line '# crease_e9654d75bf5cd93cfe68357f_9f070a DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + CREASE marker go to film_reexport/out/egoinfinity__df94ce7fe9654d75bf5cd93cfe68357f/ as on the l4j fleet. SKIPPED (claimed elsewhere / held / already done) is a success.
