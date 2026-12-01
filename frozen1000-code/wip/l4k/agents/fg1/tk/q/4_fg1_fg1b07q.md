# Job fg1b07q (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 (pack mailer_07 on film-agent test twin (parcel film fixed))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b07q/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b07q/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b07q && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b07q/fg1job.sh && cd ~/rss/pool/fg1_fg1b07q && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b07q/fg1job.sh fg1b07q egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 ba7a9595e2146e2cf39b57dfdb156787 pack gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/twin gs://rss-frozen1000-sync/from_gcp/doability_level1/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/doability/goal.json - 2 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b07q/: RESULT.md (first line '# fg1b07q DONE|FAILED'), out.tgz, bundle.tgz.
