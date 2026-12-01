# Job fg1b04pr (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- pack on pkg6 realistic film: egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 (39fc pack re-drape on fine film (fr_filmres bundle 173229Z) to remove film-in-tie pen of remeshed goal)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04pr/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + pack + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg 1722c252893cdc05db874a651f9a8bf5 (md5-checked). Writes only ~/rss/pool/fg1_fg1b04pr/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b04pr && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_78199527e927e911a43e9ef43a07ffcc.sh ~/rss/pool/fg1_fg1b04pr/fg1job.sh && cd ~/rss/pool/fg1_fg1b04pr && echo '78199527e927e911a43e9ef43a07ffcc  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b04pr/fg1job.sh fg1b04pr egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 1722c252893cdc05db874a651f9a8bf5 pack gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/20261115T173229Z/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/fg1sr/goal.json gs://rss-frozen1000-sync/jobpool/inputs/fg1/cfg/39fc_f1.json 2 BUNDLE_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/bundles/39fc_fr173229.tgz RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04pr/: RESULT.md (first line '# fg1b04pr DONE|FAILED'), out.tgz, bundle.tgz.
