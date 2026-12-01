# Job fg1b05c (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__GX011507_26a25e1d2475 (pack goal b05q + flat cleaning_cloth over crate wall, UNCAP=off)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b05c/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b05c/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b05c && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b05c/fg1job.sh && cd ~/rss/pool/fg1_fg1b05c && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b05c/fg1job.sh fg1b05c egoinfinity__GX011507_26a25e1d2475 ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__GX011507_26a25e1d2475/twin+gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011507_26a25e1d2475/staged_twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__GX011507_26a25e1d2475/fg1c/goal.json - 2 RSS_SOFT_UNCAP=off
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b05c/: RESULT.md (first line '# fg1b05c DONE|FAILED'), out.tgz, bundle.tgz.
