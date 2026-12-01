# Job fric_61bf74b6 (owner: fixer f7e, rss-fix-l4k) -- 898c69ae soft-on-support friction stick: Level 1 old (live) / new (dev exporter+evaluator) / old2 (repeat), ONE scene: egoinfinity__61bf74b6dc4243efbb294e09c580ce5f
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric_61bf74b6/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 1-6 h, ~2-3 cores. Writes only ~/rss/pool/fric_61bf74b6/; reads the live toolkit (expects shared usd_export md5 c3dacc18, else FAILED without running). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric_61bf74b6
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric_61bf74b6/f7ejob.sh
## Run
bash ~/rss/pool/fric_61bf74b6/f7ejob.sh fric_61bf74b6 fric egoinfinity__61bf74b6dc4243efbb294e09c580ce5f ec9aeb4e2ee9783c89be270c7795cbb0
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric_61bf74b6/: RESULT.md (first line '# fric_61bf74b6 DONE|FAILED'), job.log, run.out, fric_out.tgz.
