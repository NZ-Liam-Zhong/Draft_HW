# Job fric_b0483a1c (owner: fixer f7e, rss-fix-l4k) -- 898c69ae soft-on-support friction stick: Level 1 old (live) / new (dev exporter+evaluator) / old2 (repeat), ONE scene: egoinfinity__b0483a1c81ef4b5a9e5b63c4041f420a
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric_b0483a1c/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 1-6 h, ~2-3 cores. Writes only ~/rss/pool/fric_b0483a1c/; reads the live toolkit (expects shared usd_export md5 c3dacc18, else FAILED without running). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric_b0483a1c
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric_b0483a1c/f7ejob.sh
## Run
bash ~/rss/pool/fric_b0483a1c/f7ejob.sh fric_b0483a1c fric egoinfinity__b0483a1c81ef4b5a9e5b63c4041f420a ec9aeb4e2ee9783c89be270c7795cbb0
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric_b0483a1c/: RESULT.md (first line '# fric_b0483a1c DONE|FAILED'), job.log, run.out, fric_out.tgz.
