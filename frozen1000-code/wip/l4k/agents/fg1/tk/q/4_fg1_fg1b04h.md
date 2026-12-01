# Job fg1b04h (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 (39fc flat re-drape pack on fg1g)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04h/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg f350957d5ba0746ad07c2b5f2461b1f8 (md5-checked). Writes only ~/rss/pool/fg1_fg1b04h/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b04h && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b04h/fg1job.sh && cd ~/rss/pool/fg1_fg1b04h && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b04h/fg1job.sh fg1b04h egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 f350957d5ba0746ad07c2b5f2461b1f8 pack gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/t39fc_flat gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/fg1g/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/39fc_f1.json 2 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04h/: RESULT.md (first line '# fg1b04h DONE|FAILED'), out.tgz, bundle.tgz.
