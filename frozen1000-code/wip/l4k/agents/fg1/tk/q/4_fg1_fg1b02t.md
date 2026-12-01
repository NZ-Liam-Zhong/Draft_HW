# Job fg1b02t (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__77a9ce61eed145f58b82feb627697e8c (sourced-seal twin; pack bands into bag_empty (clear 3.5mm))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b02t/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b02t/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b02t && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b02t/fg1job.sh && cd ~/rss/pool/fg1_fg1b02t && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b02t/fg1job.sh fg1b02t egoinfinity__77a9ce61eed145f58b82feb627697e8c ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__77a9ce61eed145f58b82feb627697e8c/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_77a9 gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__77a9ce61eed145f58b82feb627697e8c/doability/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/bec5_c1.json 2 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b02t/: RESULT.md (first line '# fg1b02t DONE|FAILED'), out.tgz, bundle.tgz.
