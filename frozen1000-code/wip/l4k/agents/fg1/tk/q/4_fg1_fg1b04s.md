# Job fg1b04s (owner: fg1 film-goal rework fixer, rss-fix-l4k) -- l1 on pkg6 realistic film: egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 (39fc fg1g + tie clusters shifted onto film vertices (pocket r12), flat)
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04s/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + l1 + 2 level1, 20-90 min, ~3 cores. Toolkit pinned: pkg6 usd_export faeb6dd5 + isaac_pack 31400aa0 in fg1pkg ba7a9595e2146e2cf39b57dfdb156787 (md5-checked). Writes only ~/rss/pool/fg1_fg1b04s/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/fg1_fg1b04s && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/fg1/fg1job_531d0de48cccf692d9966c8b3860fa1a.sh ~/rss/pool/fg1_fg1b04s/fg1job.sh && cd ~/rss/pool/fg1_fg1b04s && echo '531d0de48cccf692d9966c8b3860fa1a  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/fg1_fg1b04s/fg1job.sh fg1b04s egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 ba7a9595e2146e2cf39b57dfdb156787 l1 gs://rss-frozen1000-sync/film_reexport/test_twins/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/twin+gs://rss-frozen1000-sync/jobpool/inputs/fg1/twins/t39fc_flat gs://rss-frozen1000-sync/jobpool/inputs/fg1/goals/egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8/fg1s/goal.json - 2 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/fg1/fg1b04s/: RESULT.md (first line '# fg1b04s DONE|FAILED'), out.tgz, bundle.tgz.
