# Job t6ms_d5d7L3 (owner tri6, rss-fix-l4f) -- start-state test of a label twin fix: openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 (label centred, start flap lifted 60 deg, resting on a static plate prop: label_prop)
Runner: bash
Timeout: 120
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/tri6/t6ms_d5d7L3/RESULT.md
Est.: 1 Isaac slot (GPU), export + isaac_check + measure_start, 15-45 min, ~3 cores. Toolkit pinned: fg1pkg f350957d5ba0746ad07c2b5f2461b1f8 (pkg6 usd_export faeb6dd5), md5-checked. Writes only ~/rss/pool/tri6_t6ms_d5d7L3/. Re-runnable.
## Setup
mkdir -p ~/rss/pool/tri6_t6ms_d5d7L3 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri6/t6job_c02f9fe3ce1a34dd485d1c6cd9fe4068.sh ~/rss/pool/tri6_t6ms_d5d7L3/fg1job.sh && cd ~/rss/pool/tri6_t6ms_d5d7L3 && echo 'c02f9fe3ce1a34dd485d1c6cd9fe4068  fg1job.sh' | md5sum -c
## Run
bash ~/rss/pool/tri6_t6ms_d5d7L3/fg1job.sh t6ms_d5d7L3 openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 f350957d5ba0746ad07c2b5f2461b1f8 ms gs://rss-frozen1000-sync/film_reexport/src/openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2/twin+gs://rss-frozen1000-sync/jobpool/inputs/tri6/twins/d5d7_label3 gs://rss-frozen1000-sync/from_gcp/doability_level1/openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2/doability/goal_run2.json - 1 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/tri6/t6ms_d5d7L3/: RESULT.md (first line '# t6ms_d5d7L3 DONE|FAILED'), out.tgz, bundle.tgz, start.tgz.
