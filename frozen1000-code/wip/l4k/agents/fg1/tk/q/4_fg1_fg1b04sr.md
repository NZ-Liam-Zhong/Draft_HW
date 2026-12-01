# Job fg1b04sr (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 (39fc goal fg1sr on kit fr_filmres bundle 173229Z (b112bde6))
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04sr/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg 1722c252893cdc05db874a651f9a8bf5 (md5-checked). Writes only ~/rss/pool/fg1_fg1b04sr/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b04sr && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_78199527e927e911a43e9ef43a07ffcc.sh ~/rss/pool/fg1_fg1b04sr/fg1job.sh && cd ~/rss/pool/fg1_fg1b04sr && echo '78199527e927e911a43e9ef43a07ffcc  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b04sr/fg1job.sh fg1b04sr egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 1722c252893cdc05db874a651f9a8bf5 l1 gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/20261115T173229Z/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/fg1sr/goal.json - 2 BUNDLE_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/bundles/39fc_fr173229.tgz
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04sr/: RESULT.md (first line '# fg1b04sr DONE|FAILED'), out.tgz, bundle.tgz.
