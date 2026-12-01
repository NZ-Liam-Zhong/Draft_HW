# Job fg1c14s (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- settle on pkg6 realistic film: egoinfinity__fc14daef3eec43aab0679e6dc4748bc4 (start re-drape: mailers back to rest stack + settle, tri3 verify bundle)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1c14s/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + settle + 0 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg db446071f4bd3dc02ea47a5e9a38c969 (md5-checked). Writes only ~/rss/pool/fg1_fg1c14s/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1c14s && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_c4709fc5c5a58b62accf4a9c28b21521.sh ~/rss/pool/fg1_fg1c14s/fg1job.sh && cd ~/rss/pool/fg1_fg1c14s && echo 'c4709fc5c5a58b62accf4a9c28b21521  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1c14s/fg1job.sh fg1c14s egoinfinity__fc14daef3eec43aab0679e6dc4748bc4 db446071f4bd3dc02ea47a5e9a38c969 settle gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/fc14_tri3 gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/tri3/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/fc14_rest.json 0 BUNDLE_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/bundles/fc14_tri3ms.tgz RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1c14s/: RESULT.md (first line '# fg1c14s DONE|FAILED'), out.tgz, bundle.tgz.
