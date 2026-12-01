# Job fg1b17v (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__0953fb97671041ea9812240ea6561265 (test twin + goal fg1b (fg1a bags1-3 + b17u bag_4 re-drape))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b17v/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 3 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b17v/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b17v && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b17v/fg1job.sh && cd ~/rss/pool/fg1_fg1b17v && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b17v/fg1job.sh fg1b17v egoinfinity__0953fb97671041ea9812240ea6561265 ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__0953fb97671041ea9812240ea6561265/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__0953fb97671041ea9812240ea6561265/fg1b/goal.json - 3 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b17v/: RESULT.md (first line '# fg1b17v DONE|FAILED'), out.tgz, bundle.tgz.
