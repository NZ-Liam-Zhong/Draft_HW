# Job fric6_019fe5b7 (owner: fixer f7e, rss-fix-l4k) -- 898c69ae soft-on-support friction stick v6 (toolkits pinned in job: old = live ec82a535 copy, new = dev): Level 1 old (live) / new (dev exporter+evaluator) / old2 (repeat), ONE scene: openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric6_019fe5b7/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 1-6 h, ~2-3 cores. Writes only ~/rss/pool/fric6_019fe5b7/; carries both arms' exporter+evaluator in the job tgz (uses only Isaac/robosimstudio/runner from the runner; records live md5s, never refuses). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric6_019fe5b7
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric6_019fe5b7/f7ejob.sh
## Run
bash ~/rss/pool/fric6_019fe5b7/f7ejob.sh fric6_019fe5b7 fric6 openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251 5ec0c7a287a910854057ed9b9f6914d7
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric6_019fe5b7/: RESULT.md (first line '# fric6_019fe5b7 DONE|FAILED'), job.log, run.out, fric_out.tgz.
