# Job fric8_898c69ae (owner: fixer f7e, rss-fix-l4k) -- 898c69ae support friction stick v8 (= v7 + export timeout 7200 s): backup for fric6_898c69ae (claimed 07:01Z on v6, whose 2400 s export cap and 1500 s step cap are below this scene's ~68 min export; if fric6 lands complete, delete this). ONE scene: egoinfinity__898c69aef4b543dd83b519b8462f6d53
Runner: bash
Timeout: 900
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric8_898c69ae/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 4-8 h, ~2-3 cores. Writes only ~/rss/pool/fric8_898c69ae/; carries both arms' exporter+evaluator in the job tgz (records live md5s, never refuses). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric8_898c69ae
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric8_898c69ae/f7ejob.sh
## Run
VARS="old new old2" bash ~/rss/pool/fric8_898c69ae/f7ejob.sh fric8_898c69ae fric8 egoinfinity__898c69aef4b543dd83b519b8462f6d53 88252858da195fd46bc25a2ccf3bcb31
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric8_898c69ae/: RESULT.md (first line '# fric8_898c69ae DONE|FAILED'), job.log, run.out, fric_out.tgz.
