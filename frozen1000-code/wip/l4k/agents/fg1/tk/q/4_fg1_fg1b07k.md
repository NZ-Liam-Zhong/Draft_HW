# Job fg1b07k (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 (pack cfg g3, goal fg1h: stacked mailers 06/05 +4/+8 mm (mailer_07 tent 1.8 mm from mailer_06 carton_24))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b07k/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg f350957d5ba0746ad07c2b5f2461b1f8 (md5-checked). Writes only ~/rss/pool/fg1_fg1b07k/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b07k && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b07k/fg1job.sh && cd ~/rss/pool/fg1_fg1b07k && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b07k/fg1job.sh fg1b07k egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 f350957d5ba0746ad07c2b5f2461b1f8 pack gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/fg1h/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/6dd5_g3.json 2 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b07k/: RESULT.md (first line '# fg1b07k DONE|FAILED'), out.tgz, bundle.tgz.
