# Job selfcoll_fbd04a80abf9dcec07e0b89e_4678af (owner: film agent @ rss-fix-l4j). Template: jobpool/templates/film_reexport.md
Runner: bash
Result: self
Purpose: selfcoll re-export of ONE scene egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e through the film pipe (fr_scene ladder + all gates), publishes to film_reexport/out/<sid>/.
Est.: 1 Isaac slot (>= 6 GB GPU free), 30-90 min, ~2 cores, ~3 GB disk. Re-runnable from scratch after preemption.
Paths: writes only under ~/rss/pool/selfcoll_fbd04a80abf9dcec07e0b89e_4678af/; reads the live runtime (~/rss/isaac, ~/rss/robosimstudio, ~/rss/rss_real2sim_pipeline, ~/rss/isaac_doab) read-only.
Expects: shared usd_export = toolkit MANIFEST_4678af07972dfb8d1b1b999b190d9dfc.txt shared_usd_export (else RESULT FAILED without running).
## Setup
mkdir -p ~/rss/pool/selfcoll_fbd04a80abf9dcec07e0b89e_4678af
gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_769dd390f001e6a5ab6a21364eb1537c.sh ~/rss/pool/selfcoll_fbd04a80abf9dcec07e0b89e_4678af/filmjob.sh
cd ~/rss/pool/selfcoll_fbd04a80abf9dcec07e0b89e_4678af && echo "769dd390f001e6a5ab6a21364eb1537c  filmjob.sh" | md5sum -c -
## Run
bash ~/rss/pool/selfcoll_fbd04a80abf9dcec07e0b89e_4678af/filmjob.sh selfcoll_fbd04a80abf9dcec07e0b89e_4678af egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e selfcoll 4678af07972dfb8d1b1b999b190d9dfc
## Output
Written by the script itself: jobpool/out/film/selfcoll_fbd04a80abf9dcec07e0b89e_4678af/RESULT.md (first line '# selfcoll_fbd04a80abf9dcec07e0b89e_4678af DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + SELFCOLL marker go to film_reexport/out/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/. SKIPPED (claimed elsewhere / held / already done / no src) is a success. Exit code is always 0.
