# Job fg1b05p (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__GX011507_26a25e1d2475 (pack pouch_1+metal_part_1 UNCAP=off (start ok with it))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b05p/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b05p/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b05p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b05p/fg1job.sh && cd ~/rss/pool/fg1_fg1b05p && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b05p/fg1job.sh fg1b05p egoinfinity__GX011507_26a25e1d2475 ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__GX011507_26a25e1d2475/twin+gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011507_26a25e1d2475/staged_twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__GX011507_26a25e1d2475/doability/goal.json - 2 RSS_SOFT_UNCAP=off
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b05p/: RESULT.md (first line '# fg1b05p DONE|FAILED'), out.tgz, bundle.tgz.
