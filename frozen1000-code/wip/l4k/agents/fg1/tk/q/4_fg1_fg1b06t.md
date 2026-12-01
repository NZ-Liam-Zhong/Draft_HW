# Job fg1b06t (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: eval_2__0ebed0ea016d4819a9b14222c9d2e3db (repack: bag_3+ring_3 +25mm x, bag_1+ring_1 -6mm x (bags overlapped at same height))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b06t/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b06t/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b06t && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_299dd4ab07ceaecf04e79a3a0385dd56.sh ~/rss/pool/fg1_fg1b06t/fg1job.sh && cd ~/rss/pool/fg1_fg1b06t && echo '299dd4ab07ceaecf04e79a3a0385dd56  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b06t/fg1job.sh fg1b06t eval_2__0ebed0ea016d4819a9b14222c9d2e3db ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/fixes_staged/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/staged_twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/fg1a/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/bec5_c1.json 2 FR_SETTLE=0
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b06t/: RESULT.md (first line '# fg1b06t DONE|FAILED'), out.tgz, bundle.tgz.
