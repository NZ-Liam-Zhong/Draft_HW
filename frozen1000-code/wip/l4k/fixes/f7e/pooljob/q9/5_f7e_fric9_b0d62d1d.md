# Job fric9_b0d62d1d (owner: fixer f7e, rss-fix-l4k) -- support friction stick v9: rerun of the 15-scene comparison with the per-row attachment prims fix (PhysX ignores mid-run vertex-list rewrites; split898 confirmed). Old arm = pinned live toolkit (usd_export 629ca18c, doab_eval f4912395, level1 91b54a6f, mech_runtime 43871c51). ONE scene: egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084
Runner: bash
Timeout: 900
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric9_b0d62d1d/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs (old/new/old2), 1-8 h, ~2-3 cores. Writes only ~/rss/pool/fric9_b0d62d1d/; carries both arms' toolkit in the job tgz (records live md5s, never refuses). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric9_b0d62d1d
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric9_b0d62d1d/f7ejob.sh
## Run
VARS="old new old2" bash ~/rss/pool/fric9_b0d62d1d/f7ejob.sh fric9_b0d62d1d fric9 egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 c93ea9a6d12a9e381242811d67e09f46
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric9_b0d62d1d/: RESULT.md (first line '# fric9_b0d62d1d DONE|FAILED'), job.log, run.out, fric_out.tgz.
