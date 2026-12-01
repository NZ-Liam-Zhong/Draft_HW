# Job fg1b07d (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 (6dd5 goal fg1d (b07k pack stack lowered 27.4 mm onto the kit re-draped existing stack) on kit run 182056Z bundle)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b07d/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack settle in fg1pkg 1722c252893cdc05db874a651f9a8bf5 (md5-checked). Writes only ~/rss/pool/fg1_fg1b07d/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b07d && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_78199527e927e911a43e9ef43a07ffcc.sh ~/rss/pool/fg1_fg1b07d/fg1job.sh && cd ~/rss/pool/fg1_fg1b07d && echo '78199527e927e911a43e9ef43a07ffcc  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b07d/fg1job.sh fg1b07d egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 1722c252893cdc05db874a651f9a8bf5 l1 gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/20261115T182056Z/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/fg1d/goal.json - 2 BUNDLE_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/bundles/6dd5_kit182056.tgz
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b07d/: RESULT.md (first line '# fg1b07d DONE|FAILED'), out.tgz, bundle.tgz.
