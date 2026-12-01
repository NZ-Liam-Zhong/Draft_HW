# Job fg1b02p (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__77a9ce61eed145f58b82feb627697e8c (pack bands into bag_empty_1/2)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b02p/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b02p/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b02p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_299dd4ab07ceaecf04e79a3a0385dd56.sh ~/rss/pool/fg1_fg1b02p/fg1job.sh && cd ~/rss/pool/fg1_fg1b02p && echo '299dd4ab07ceaecf04e79a3a0385dd56  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b02p/fg1job.sh fg1b02p egoinfinity__77a9ce61eed145f58b82feb627697e8c ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__77a9ce61eed145f58b82feb627697e8c/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__77a9ce61eed145f58b82feb627697e8c/doability/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/bec5_c1.json 2 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b02p/: RESULT.md (first line '# fg1b02p DONE|FAILED'), out.tgz, bundle.tgz.
