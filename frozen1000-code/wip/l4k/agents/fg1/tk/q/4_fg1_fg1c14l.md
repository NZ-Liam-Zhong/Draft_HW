# Job fg1c14l (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__fc14daef3eec43aab0679e6dc4748bc4 (L1 x2 on per-pocket goal g1 (c14g settle), task.json 3e839ad5 with fold checks->L2, live doab_eval f4912395 required)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1c14l/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg 1722c252893cdc05db874a651f9a8bf5 (md5-checked). Writes only ~/rss/pool/fg1_fg1c14l/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1c14l && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_78199527e927e911a43e9ef43a07ffcc.sh ~/rss/pool/fg1_fg1c14l/fg1job.sh && cd ~/rss/pool/fg1_fg1c14l && echo '78199527e927e911a43e9ef43a07ffcc  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1c14l/fg1job.sh fg1c14l egoinfinity__fc14daef3eec43aab0679e6dc4748bc4 1722c252893cdc05db874a651f9a8bf5 l1 gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/fc14_tri3+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/fc14_task gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/g1/goal.json - 2 BUNDLE_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/bundles/fc14_tri3ms.tgz RSS_FR_REST_BEND=flat DOAB_REQ=f4912395d44ffc96ecfb5bb594ab2510
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1c14l/: RESULT.md (first line '# fg1c14l DONE|FAILED'), out.tgz, bundle.tgz.
