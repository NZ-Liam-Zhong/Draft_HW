# Job fric5_7ea35b0d (owner: fixer f7e, rss-fix-l4k) -- 898c69ae soft-on-support friction stick v5 (final code, live ec82a535): Level 1 old (live) / new (dev exporter+evaluator) / old2 (repeat), ONE scene: egoinfinity__7ea35b0d99a940c7837851d9715e0339
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric5_7ea35b0d/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 1-6 h, ~2-3 cores. Writes only ~/rss/pool/fric5_7ea35b0d/; reads the live toolkit (expects live usd_export ec82a535, doab_eval 6cb7a08e, level1 a4b32b18, mech_runtime 10991b7b, else FAILED with STOP without running). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric5_7ea35b0d
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric5_7ea35b0d/f7ejob.sh
## Run
bash ~/rss/pool/fric5_7ea35b0d/f7ejob.sh fric5_7ea35b0d fric5 egoinfinity__7ea35b0d99a940c7837851d9715e0339 b677fe0d8dd8ca69d7cd6b509fd834dd
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric5_7ea35b0d/: RESULT.md (first line '# fric5_7ea35b0d DONE|FAILED'), job.log, run.out, fric_out.tgz.
