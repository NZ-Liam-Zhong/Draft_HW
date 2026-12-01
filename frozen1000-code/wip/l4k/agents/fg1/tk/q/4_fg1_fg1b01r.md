# Job fg1b01r (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2 (sourced-seal overlay; standing)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b01r/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b01r/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b01r && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b01r/fg1job.sh && cd ~/rss/pool/fg1_fg1b01r && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b01r/fg1job.sh fg1b01r egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2 ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_b9f2 gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2/doability/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/b9f2_s1.json 2 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b01r/: RESULT.md (first line '# fg1b01r DONE|FAILED'), out.tgz, bundle.tgz.
