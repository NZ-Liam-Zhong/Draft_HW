# Job fg1c14g (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- settle on pkg6 realistic film: egoinfinity__fc14daef3eec43aab0679e6dc4748bc4 (GOAL settle: pockets 1-10 laid in bin around crafts (fc14layout lay1) + Isaac settle)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1c14g/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + settle + 0 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg 1722c252893cdc05db874a651f9a8bf5 (md5-checked). Writes only ~/rss/pool/fg1_fg1c14g/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1c14g && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_e4988ebbc00b3032bb2243b217d98f27.sh ~/rss/pool/fg1_fg1c14g/fg1job.sh && cd ~/rss/pool/fg1_fg1c14g && echo 'e4988ebbc00b3032bb2243b217d98f27  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1c14g/fg1job.sh fg1c14g egoinfinity__fc14daef3eec43aab0679e6dc4748bc4 1722c252893cdc05db874a651f9a8bf5 settle gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/fc14_tri3 gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/tri3/goal.json - 0 BUNDLE_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/bundles/fc14_tri3ms.tgz PRE_GOAL_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/lay1 RSS_FR_REST_BEND=flat SETTLE_MAX_S=15
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1c14g/: RESULT.md (first line '# fg1c14g DONE|FAILED'), out.tgz, bundle.tgz.
