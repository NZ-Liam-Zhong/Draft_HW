# Job fric4_7ea35b0d (owner: fixer f7e, rss-fix-l4k) -- 898c69ae soft-on-support friction stick v4 (final code): Level 1 old (live) / new (dev exporter+evaluator) / old2 (repeat), ONE scene: egoinfinity__7ea35b0d99a940c7837851d9715e0339
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric4_7ea35b0d/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 1-6 h, ~2-3 cores. Writes only ~/rss/pool/fric4_7ea35b0d/; reads the live toolkit (expects live usd_export 77febf09, doab_eval 6cb7a08e, level1 a4b32b18, mech_runtime 10991b7b, else FAILED with STOP without running). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric4_7ea35b0d
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric4_7ea35b0d/f7ejob.sh
## Run
bash ~/rss/pool/fric4_7ea35b0d/f7ejob.sh fric4_7ea35b0d fric4 egoinfinity__7ea35b0d99a940c7837851d9715e0339 dad1fa7a3737422f52c037db6dfa6c9b
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric4_7ea35b0d/: RESULT.md (first line '# fric4_7ea35b0d DONE|FAILED'), job.log, run.out, fric_out.tgz.
