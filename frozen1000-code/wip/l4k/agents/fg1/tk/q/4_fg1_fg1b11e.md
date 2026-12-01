# Job fg1b11e (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__6899141aafdd41e298a1194e814aa69e (baseline with release env UNCAP=off)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b11e/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b11e/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b11e && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_299dd4ab07ceaecf04e79a3a0385dd56.sh ~/rss/pool/fg1_fg1b11e/fg1job.sh && cd ~/rss/pool/fg1_fg1b11e && echo '299dd4ab07ceaecf04e79a3a0385dd56  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b11e/fg1job.sh fg1b11e egoinfinity__6899141aafdd41e298a1194e814aa69e ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__6899141aafdd41e298a1194e814aa69e/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__6899141aafdd41e298a1194e814aa69e/doability/goal.json - 2 RSS_SOFT_UNCAP=off
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b11e/: RESULT.md (first line '# fg1b11e DONE|FAILED'), out.tgz, bundle.tgz.
