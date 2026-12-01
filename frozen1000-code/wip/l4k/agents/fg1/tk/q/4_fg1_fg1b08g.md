# Job fg1b08g (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 (L1 on b08q gate-failed standing-pouch goal (containment=0 diagnosis: per-check centroid/pocket detail))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08g/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 1 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b08g/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b08g && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b08g/fg1job.sh && cd ~/rss/pool/fg1_fg1b08g && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b08g/fg1job.sh fg1b08g egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084/b08q_gf/goal.json - 1 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b08g/: RESULT.md (first line '# fg1b08g DONE|FAILED'), out.tgz, bundle.tgz.
