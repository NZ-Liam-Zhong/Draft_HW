# Job fg1b20t (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__8c34603b0a7b428e915b277e776fe2e4 (felt test twin + goal_used, release env UNCAP=off)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b20t/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b20t/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b20t && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b20t/fg1job.sh && cd ~/rss/pool/fg1_fg1b20t && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b20t/fg1job.sh fg1b20t egoinfinity__8c34603b0a7b428e915b277e776fe2e4 ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__8c34603b0a7b428e915b277e776fe2e4/twin gs://rss-frozen1000-sync/fixes_staged/egoinfinity__8c34603b0a7b428e915b277e776fe2e4/goal_used.json - 2 RSS_SOFT_UNCAP=off
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b20t/: RESULT.md (first line '# fg1b20t DONE|FAILED'), out.tgz, bundle.tgz.
