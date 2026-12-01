# Job fg1b08f (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 (b0d6 decision A: flat pouches on stock bags, upright->L2)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08f/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg f350957d5ba0746ad07c2b5f2461b1f8 (md5-checked). Writes only ~/rss/pool/fg1_fg1b08f/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b08f && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b08f/fg1job.sh && cd ~/rss/pool/fg1_fg1b08f && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b08f/fg1job.sh fg1b08f egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 f350957d5ba0746ad07c2b5f2461b1f8 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_b0d6t gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/fg1L2/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/b0d6_f1.json 2 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08f/: RESULT.md (first line '# fg1b08f DONE|FAILED'), out.tgz, bundle.tgz.
