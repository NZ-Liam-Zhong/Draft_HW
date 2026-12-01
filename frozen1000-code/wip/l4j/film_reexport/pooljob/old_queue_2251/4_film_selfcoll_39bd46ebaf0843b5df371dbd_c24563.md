# Job selfcoll_39bd46ebaf0843b5df371dbd_c24563 (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Runner: bash
Result: self
Purpose: selfcoll re-export of ONE scene egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/selfcoll_39bd46ebaf0843b5df371dbd_c24563/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Expects: shared usd_export = toolkit MANIFEST_c24563fdd072318e03a655de4bd1f006.txt shared_usd_export (else RESULT FAILED without running).
## Setup
mkdir -p ~/rss/pool/selfcoll_39bd46ebaf0843b5df371dbd_c24563
gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_769dd390f001e6a5ab6a21364eb1537c.sh ~/rss/pool/selfcoll_39bd46ebaf0843b5df371dbd_c24563/filmjob.sh
cd ~/rss/pool/selfcoll_39bd46ebaf0843b5df371dbd_c24563 && echo "769dd390f001e6a5ab6a21364eb1537c  filmjob.sh" | md5sum -c -
## Run
bash ~/rss/pool/selfcoll_39bd46ebaf0843b5df371dbd_c24563/filmjob.sh selfcoll_39bd46ebaf0843b5df371dbd_c24563 egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd selfcoll c24563fdd072318e03a655de4bd1f006
## Output
Written by the script itself: jobpool/out/film/selfcoll_39bd46ebaf0843b5df371dbd_c24563/RESULT.md (first line '# selfcoll_39bd46ebaf0843b5df371dbd_c24563 DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + SELFCOLL marker go to film_reexport/out/egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd/. SKIPPED (claimed elsewhere / held / already done / no src) is a success. Exit code is always 0.
