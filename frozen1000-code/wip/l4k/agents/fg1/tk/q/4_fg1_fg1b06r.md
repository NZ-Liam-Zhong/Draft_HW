# Job fg1b06r (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pkg6 (realistic film) export + isaac_check + Level 1 with the current goal: eval_2__0ebed0ea016d4819a9b14222c9d2e3db
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b06r/RESULT.md
Est.: 1 Isaac slot (GPU), 1 robosimstudio export + isaac_check + 2 level1, 30-90 min, ~3 cores. Toolkit pinned: kit 67b29ec7 pipe with pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 carried in fg1pkg (md5-checked); level1/isaac/robosimstudio = live, md5s recorded. Writes only ~/rss/pool/fg1_fg1b06r/. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b06r && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_ba7a9595e2146e2cf39b57dfdb156787.sh ~/rss/pool/fg1_fg1b06r/fg1job.sh && cd ~/rss/pool/fg1_fg1b06r && echo '00e95c6113077172950de3510d8fb476  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b06r/fg1job.sh fg1b06r eval_2__0ebed0ea016d4819a9b14222c9d2e3db ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/fixes_staged/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/staged_twin gs://rss-frozen1000-sync/fixes_staged/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/a1/goal_a1.json - 2
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b06r/: RESULT.md (first line '# fg1b06r DONE|FAILED'), out.tgz, bundle.tgz.
