# Job live_5c2aef2833d_24ce0cda4977_a0472f (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Runner: bash
Result: self
Purpose: live re-export of ONE scene egoinfinity__2761a340-5c58-40e1-998e-85c2aef2833d_24ce0cda4977 through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/live_5c2aef2833d_24ce0cda4977_a0472f/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Expects: shared usd_export = toolkit MANIFEST_a0472fc73fce20affc080d276e49d042.txt shared_usd_export (else RESULT FAILED without running).
## Setup
mkdir -p ~/rss/pool/live_5c2aef2833d_24ce0cda4977_a0472f
gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_9c435f521ee86b55bfd7a333023b64c7.sh ~/rss/pool/live_5c2aef2833d_24ce0cda4977_a0472f/filmjob.sh
cd ~/rss/pool/live_5c2aef2833d_24ce0cda4977_a0472f && echo "9c435f521ee86b55bfd7a333023b64c7  filmjob.sh" | md5sum -c -
## Run
bash ~/rss/pool/live_5c2aef2833d_24ce0cda4977_a0472f/filmjob.sh live_5c2aef2833d_24ce0cda4977_a0472f egoinfinity__2761a340-5c58-40e1-998e-85c2aef2833d_24ce0cda4977 live a0472fc73fce20affc080d276e49d042
## Output
Written by the script itself: jobpool/out/film/live_5c2aef2833d_24ce0cda4977_a0472f/RESULT.md (first line '# live_5c2aef2833d_24ce0cda4977_a0472f DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + LIVE marker go to film_reexport/out/egoinfinity__2761a340-5c58-40e1-998e-85c2aef2833d_24ce0cda4977/. SKIPPED (claimed elsewhere / held / already done / no src) is a success. Exit code is always 0.
