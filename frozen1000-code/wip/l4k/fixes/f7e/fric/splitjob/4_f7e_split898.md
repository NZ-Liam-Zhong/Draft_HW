# Job split898 (owner: fixer f7e, rss-fix-l4k) -- dev test: does a PARTIAL friction-bond release reach PhysX (vertex-list rewrite vs one attachment prim per row)? 11 short single-packet Isaac probes (~1-2 min each).
Runner: bash
Timeout: 120
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/split898/RESULT.md
Est.: 1 Isaac slot, ~20-30 min, ~2 cores. Writes only ~/rss/pool/split898/. Self-contained (scene, manifest, mech_runtime, probe in the tgz). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/split898 && cd ~/rss/pool/split898 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/split_v1/f7e_split_v1.tgz pkg.tgz && [ "$(md5sum pkg.tgz | cut -c1-32)" = 728b64d42974b9d0074e3e029169be8f ] && tar xzf pkg.tgz && rm pkg.tgz
## Run
cd ~/rss/pool/split898 && bash run_split.sh > run.out 2>&1; (grep -q SPLITDONE run.out && echo "# split898 DONE" || echo "# split898 FAILED"; hostname; grep -E 'rc=|^SUM' run.out) > RESULT.md; tar czf split_out.tgz run.out out; gsutil -q cp RESULT.md run.out split_out.tgz gs://rss-frozen1000-sync/jobpool/out/f7e/split898/
## Output
gs://rss-frozen1000-sync/jobpool/out/f7e/split898/: RESULT.md (first line '# split898 DONE|FAILED', SUM lines per arm), run.out, split_out.tgz (out/*.json, *.log).
