# Job fric6_b0483a1c (owner: fixer f7e, rss-fix-l4k) -- 898c69ae soft-on-support friction stick v6 (toolkits pinned in job: old = live ec82a535 copy, new = dev): Level 1 old (live) / new (dev exporter+evaluator) / old2 (repeat), ONE scene: egoinfinity__b0483a1c81ef4b5a9e5b63c4041f420a
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric6_b0483a1c/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 1-6 h, ~2-3 cores. Writes only ~/rss/pool/fric6_b0483a1c/; carries both arms' exporter+evaluator in the job tgz (uses only Isaac/robosimstudio/runner from the runner; records live md5s, never refuses). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric6_b0483a1c
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric6_b0483a1c/f7ejob.sh
## Run
bash ~/rss/pool/fric6_b0483a1c/f7ejob.sh fric6_b0483a1c fric6 egoinfinity__b0483a1c81ef4b5a9e5b63c4041f420a 5ec0c7a287a910854057ed9b9f6914d7
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric6_b0483a1c/: RESULT.md (first line '# fric6_b0483a1c DONE|FAILED'), job.log, run.out, fric_out.tgz.
