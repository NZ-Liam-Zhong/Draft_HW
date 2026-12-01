# Job fg1b04q (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 (repack, standing-pouch mode)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04q/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b04q/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b04q && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_299dd4ab07ceaecf04e79a3a0385dd56.sh ~/rss/pool/fg1_fg1b04q/fg1job.sh && cd ~/rss/pool/fg1_fg1b04q && echo '299dd4ab07ceaecf04e79a3a0385dd56  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b04q/fg1job.sh fg1b04q egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/doability/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/39fc_s1.json 2 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04q/: RESULT.md (first line '# fg1b04q DONE|FAILED'), out.tgz, bundle.tgz.
