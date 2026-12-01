# Job fg1b15p (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 (fetch-retry rerun / repack)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b15p/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b15p/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b15p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_299dd4ab07ceaecf04e79a3a0385dd56.sh ~/rss/pool/fg1_fg1b15p/fg1job.sh && cd ~/rss/pool/fg1_fg1b15p && echo '299dd4ab07ceaecf04e79a3a0385dd56  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b15p/fg1job.sh fg1b15p openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2/doability/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/bec5_c1.json 2 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b15p/: RESULT.md (first line '# fg1b15p DONE|FAILED'), out.tgz, bundle.tgz.
