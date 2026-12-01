# Job fric7_b0d62d1d (owner: fixer f7e, rss-fix-l4k) -- 898c69ae support friction stick v7 (= v6 pinned toolkits + longer per-step timeout): rerun of the old + new arms that hit the 1500 s step timeout in fric6_b0d62d1d. ONE scene: egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric7_b0d62d1d/RESULT.md
Est.: 1 Isaac slot, 2 sequential runs, 1-4 h, ~2-3 cores. Writes only ~/rss/pool/fric7_b0d62d1d/; carries both arms' exporter+evaluator in the job tgz (records live md5s, never refuses). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric7_b0d62d1d
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric7_b0d62d1d/f7ejob.sh
## Run
VARS="old new" bash ~/rss/pool/fric7_b0d62d1d/f7ejob.sh fric7_b0d62d1d fric7 egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 24a905f263047eb1f24f873f5a6ac8cd
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric7_b0d62d1d/: RESULT.md (first line '# fric7_b0d62d1d DONE|FAILED'), job.log, run.out, fric_out.tgz.
