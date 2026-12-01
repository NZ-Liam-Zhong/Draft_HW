# Job fg1b06z (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: eval_2__0ebed0ea016d4819a9b14222c9d2e3db (sourced-rule seal 13.7 N + packed goal b06t)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b06z/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b06z/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b06z && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b06z/fg1job.sh && cd ~/rss/pool/fg1_fg1b06z && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b06z/fg1job.sh fg1b06z eval_2__0ebed0ea016d4819a9b14222c9d2e3db ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/fixes_staged/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/staged_twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/seal_0ebed gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/b06t_gf/goal.json - 2 FR_SETTLE=0
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b06z/: RESULT.md (first line '# fg1b06z DONE|FAILED'), out.tgz, bundle.tgz.
