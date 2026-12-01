# Job fg1b16e (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e (baseline with release env RSS_FR_REST_BEND=auto)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b16e/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b16e/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b16e && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_299dd4ab07ceaecf04e79a3a0385dd56.sh ~/rss/pool/fg1_fg1b16e/fg1job.sh && cd ~/rss/pool/fg1_fg1b16e && echo '299dd4ab07ceaecf04e79a3a0385dd56  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b16e/fg1job.sh fg1b16e egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/scratch/f7c/test_twins/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/doability/goal.json - 2 RSS_FR_REST_BEND=auto
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b16e/: RESULT.md (first line '# fg1b16e DONE|FAILED'), out.tgz, bundle.tgz.
