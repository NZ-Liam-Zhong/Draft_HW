# Job fg1b17q (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__0953fb97671041ea9812240ea6561265 (repack from accepted goal + its npy + cfg_used)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b17q/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b17q/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b17q && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_299dd4ab07ceaecf04e79a3a0385dd56.sh ~/rss/pool/fg1_fg1b17q/fg1job.sh && cd ~/rss/pool/fg1_fg1b17q && echo '299dd4ab07ceaecf04e79a3a0385dd56  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b17q/fg1job.sh fg1b17q egoinfinity__0953fb97671041ea9812240ea6561265 ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__0953fb97671041ea9812240ea6561265/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__0953fb97671041ea9812240ea6561265/fg1a/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/0953_c1.json 2 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b17q/: RESULT.md (first line '# fg1b17q DONE|FAILED'), out.tgz, bundle.tgz.
