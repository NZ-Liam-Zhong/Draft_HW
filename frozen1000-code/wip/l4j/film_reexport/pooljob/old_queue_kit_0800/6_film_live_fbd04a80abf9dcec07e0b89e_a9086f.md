# Job live_fbd04a80abf9dcec07e0b89e_a9086f (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Runner: bash
Result: self
Purpose: live re-export of ONE scene egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/live_fbd04a80abf9dcec07e0b89e_a9086f/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Expects: shared usd_export = toolkit MANIFEST_a9086f3265a2b8d9e1ae6e9d7ed45d1e.txt shared_usd_export (else RESULT FAILED without running).
## Setup
mkdir -p ~/rss/pool/live_fbd04a80abf9dcec07e0b89e_a9086f
gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_93c2f136cae87df3cc86a43b44596413.sh ~/rss/pool/live_fbd04a80abf9dcec07e0b89e_a9086f/filmjob.sh
cd ~/rss/pool/live_fbd04a80abf9dcec07e0b89e_a9086f && echo "93c2f136cae87df3cc86a43b44596413  filmjob.sh" | md5sum -c -
## Run
bash ~/rss/pool/live_fbd04a80abf9dcec07e0b89e_a9086f/filmjob.sh live_fbd04a80abf9dcec07e0b89e_a9086f egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e live a9086f3265a2b8d9e1ae6e9d7ed45d1e
## Output
Written by the script itself: jobpool/out/film/live_fbd04a80abf9dcec07e0b89e_a9086f/RESULT.md (first line '# live_fbd04a80abf9dcec07e0b89e_a9086f DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + LIVE marker go to film_reexport/out/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/. SKIPPED (claimed elsewhere / held / already done / no src) is a success. Exit code is always 0.
