# Job livefull_ecf14286a1bf9a792aa0dfd8_67b29e (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Runner: bash
Result: self
Purpose: livefull re-export of ONE scene egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8 through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/livefull_ecf14286a1bf9a792aa0dfd8_67b29e/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Expects: shared usd_export = toolkit MANIFEST_67b29ec78ef17af1ecedc3b9d456ab70.txt shared_usd_export (else RESULT FAILED without running).
## Setup
mkdir -p ~/rss/pool/livefull_ecf14286a1bf9a792aa0dfd8_67b29e
gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_93c2f136cae87df3cc86a43b44596413.sh ~/rss/pool/livefull_ecf14286a1bf9a792aa0dfd8_67b29e/filmjob.sh
cd ~/rss/pool/livefull_ecf14286a1bf9a792aa0dfd8_67b29e && echo "93c2f136cae87df3cc86a43b44596413  filmjob.sh" | md5sum -c -
## Run
bash ~/rss/pool/livefull_ecf14286a1bf9a792aa0dfd8_67b29e/filmjob.sh livefull_ecf14286a1bf9a792aa0dfd8_67b29e egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8 livefull 67b29ec78ef17af1ecedc3b9d456ab70
## Output
Written by the script itself: jobpool/out/film/livefull_ecf14286a1bf9a792aa0dfd8_67b29e/RESULT.md (first line '# livefull_ecf14286a1bf9a792aa0dfd8_67b29e DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + LIVEFULL_NONE marker go to film_reexport/out/egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8/. SKIPPED (claimed elsewhere / held / already done / no src) is a success. Exit code is always 0.
