# Job fg1b05l (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__GX011507_26a25e1d2475 (GX L1 confirm goal fg1g1 (pack metal centred + fg1c cloth), kit bundle 184430Z)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b05l/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack d60145c7 in fg1pkg 1722c252893cdc05db874a651f9a8bf5 (md5-checked). Writes only ~/rss/pool/fg1_fg1b05l/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b05l && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_78199527e927e911a43e9ef43a07ffcc.sh ~/rss/pool/fg1_fg1b05l/fg1job.sh && cd ~/rss/pool/fg1_fg1b05l && echo '78199527e927e911a43e9ef43a07ffcc  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b05l/fg1job.sh fg1b05l egoinfinity__GX011507_26a25e1d2475 1722c252893cdc05db874a651f9a8bf5 l1 gs://rss-frozen1000-sync/film_reexport/kit_inputs/egoinfinity__GX011507_26a25e1d2475/20261115T184430Z/twin gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__GX011507_26a25e1d2475/fg1g1/goal.json - 2 BUNDLE_URL=gs://rss-frozen1000-sync/jobpool/inputs/fg1/bundles/gx_kit184430.tgz
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b05l/: RESULT.md (first line '# fg1b05l DONE|FAILED'), out.tgz, bundle.tgz.
