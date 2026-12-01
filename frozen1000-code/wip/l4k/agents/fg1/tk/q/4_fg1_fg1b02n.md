# Job fg1b02n (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__77a9ce61eed145f58b82feb627697e8c (77a9 L1 on b02m gate-failed goal (1 single film pt))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b02n/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg f350957d5ba0746ad07c2b5f2461b1f8 (md5-checked). Writes only ~/rss/pool/fg1_fg1b02n/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b02n && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b02n/fg1job.sh && cd ~/rss/pool/fg1_fg1b02n && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b02n/fg1job.sh fg1b02n egoinfinity__77a9ce61eed145f58b82feb627697e8c f350957d5ba0746ad07c2b5f2461b1f8 l1 gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__77a9ce61eed145f58b82feb627697e8c/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_77a9 gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__77a9ce61eed145f58b82feb627697e8c/b02m_gf/goal.json - 2 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b02n/: RESULT.md (first line '# fg1b02n DONE|FAILED'), out.tgz, bundle.tgz.
