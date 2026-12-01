# Job fg1b01p (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2 (repack on realistic film, clear_m 3.5mm)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b01p/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b01p/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b01p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_31a70333f20b4ac990a4044a9d2562fe.sh ~/rss/pool/fg1_fg1b01p/fg1job.sh && cd ~/rss/pool/fg1_fg1b01p && echo '31a70333f20b4ac990a4044a9d2562fe  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b01p/fg1job.sh fg1b01p egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2 ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2/doability/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/bec5_c1.json 2
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b01p/: RESULT.md (first line '# fg1b01p DONE|FAILED'), out.tgz, bundle.tgz.
