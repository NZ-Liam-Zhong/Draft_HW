# Job fric9_019fe5b7 (owner: fixer f7e, rss-fix-l4k) -- support friction stick v9: rerun of the 15-scene comparison with the per-row attachment prims fix (PhysX ignores mid-run vertex-list rewrites; split898 confirmed). Old arm = pinned live toolkit (usd_export 629ca18c, doab_eval f4912395, level1 91b54a6f, mech_runtime 43871c51). ONE scene: openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251
Runner: bash
Timeout: 900
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric9_019fe5b7/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs (old/new/old2), 1-8 h, ~2-3 cores. Writes only ~/rss/pool/fric9_019fe5b7/; carries both arms' toolkit in the job tgz (records live md5s, never refuses). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric9_019fe5b7
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric9_019fe5b7/f7ejob.sh
## Run
VARS="old new old2" bash ~/rss/pool/fric9_019fe5b7/f7ejob.sh fric9_019fe5b7 fric9 openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251 c93ea9a6d12a9e381242811d67e09f46
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric9_019fe5b7/: RESULT.md (first line '# fric9_019fe5b7 DONE|FAILED'), job.log, run.out, fric_out.tgz.
