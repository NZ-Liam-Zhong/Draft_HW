# Job 4_l2a_l2a_sd2_6dd.md  (owner l2a)
Purpose: Level 2 dev diag (stick lay/peel design): settle egoinfinity__raw_6dd48be2ef98 3 s with the toolkit mech_runtime, log poses (no L2 run, no publish).
Est: 1 Isaac slot, ~5-10 min.
Runner: bash
Result: self
Timeout: 40
Needs on the VM (image): ~/rss/isaac, gcloud/gsutil auth.
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2a/toolkit/l2tk_bd8087f112cc8bf3ec36fcae83cd887c.tgz (md5 bd8087f112cc8bf3ec36fcae83cd887c; verified by the script).
## Setup
mkdir -p ~/rss/pool/l2a_sd2_6dd && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2a/toolkit/diag_job.sh ~/rss/pool/l2a_sd2_6dd/diag_job.sh
## Run (non-interactive; re-runnable from scratch)
bash ~/rss/pool/l2a_sd2_6dd/diag_job.sh l2a_sd2_6dd egoinfinity__raw_6dd48be2ef98 bd8087f112cc8bf3ec36fcae83cd887c /root/Objects/device /root/Deformables/label,/root/Deformables/backing_strip
## Output
gs://rss-frozen1000-sync/jobpool/out/l2a/l2a_sd2_6dd/: RESULT.md (first line DONE or FAILED), diag.json, job.log, isaac.log. Runner: mv the job to done/ (prefix FAILED_ if RESULT.md says FAILED).
