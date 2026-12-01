# Job fg1b03p (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pkg6 (realistic film) export + isaac_check + isaac_pack repack of the current goal (realistic film) + Level 1 x2: egoinfinity__bec580c84f284541a2bdf99997ce1c5b
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b03p/RESULT.md
Est.: 1 Isaac slot (GPU), 1 robosimstudio export + isaac_check + isaac_pack (with its level1) + 2 level1, 45-120 min, ~3 cores. Toolkit pinned: kit 67b29ec7 pipe with pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 carried in fg1pkg (md5-checked); level1/isaac/robosimstudio = live, md5s recorded. Writes only ~/rss/pool/fg1_fg1b03p/. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b03p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_31a70333f20b4ac990a4044a9d2562fe.sh ~/rss/pool/fg1_fg1b03p/fg1job.sh && cd ~/rss/pool/fg1_fg1b03p && echo '31a70333f20b4ac990a4044a9d2562fe  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b03p/fg1job.sh fg1b03p egoinfinity__bec580c84f284541a2bdf99997ce1c5b ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__bec580c84f284541a2bdf99997ce1c5b/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__bec580c84f284541a2bdf99997ce1c5b/doability/goal.json - 2
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b03p/: RESULT.md (first line '# fg1b03p DONE|FAILED'), out.tgz, bundle.tgz.
