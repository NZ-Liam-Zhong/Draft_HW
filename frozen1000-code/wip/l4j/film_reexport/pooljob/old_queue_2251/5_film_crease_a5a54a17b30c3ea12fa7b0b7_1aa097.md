# Job crease_a5a54a17b30c3ea12fa7b0b7_1aa097 (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Runner: bash
Result: self
Purpose: crease re-export of ONE scene egoinfinity__e1461cffa5a54a17b30c3ea12fa7b0b7 through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/crease_a5a54a17b30c3ea12fa7b0b7_1aa097/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Expects: shared usd_export = toolkit MANIFEST_1aa0970634a95bce4fce2223a674f9ea.txt shared_usd_export (else RESULT FAILED without running).
## Setup
mkdir -p ~/rss/pool/crease_a5a54a17b30c3ea12fa7b0b7_1aa097
gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_2d300bfde29c8aa6967912b7c69145e8.sh ~/rss/pool/crease_a5a54a17b30c3ea12fa7b0b7_1aa097/filmjob.sh
cd ~/rss/pool/crease_a5a54a17b30c3ea12fa7b0b7_1aa097 && echo "2d300bfde29c8aa6967912b7c69145e8  filmjob.sh" | md5sum -c -
## Run
bash ~/rss/pool/crease_a5a54a17b30c3ea12fa7b0b7_1aa097/filmjob.sh crease_a5a54a17b30c3ea12fa7b0b7_1aa097 egoinfinity__e1461cffa5a54a17b30c3ea12fa7b0b7 crease 1aa0970634a95bce4fce2223a674f9ea
## Output
Written by the script itself: jobpool/out/film/crease_a5a54a17b30c3ea12fa7b0b7_1aa097/RESULT.md (first line '# crease_a5a54a17b30c3ea12fa7b0b7_1aa097 DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + CREASE marker go to film_reexport/out/egoinfinity__e1461cffa5a54a17b30c3ea12fa7b0b7/. SKIPPED (claimed elsewhere / held / already done / no src) is a success. Exit code is always 0.
