#!/bin/bash
# q.sh <tk_md5> <tag> <repeats> SID:K ...   -> queue l2c pool jobs (prio 5, never publish)
B=gs://rss-frozen1000-sync; TK=$1; TAG=$2; REP=$3; shift 3; TMP=$(mktemp -d)
for a in "$@"; do sid=${a%%:*}; k=${a##*:}
  h=$(echo -n $sid | md5sum | cut -c1-6); jid="l2c_${TAG}_${h}_g${k}_${TK:0:6}"; name="${PRIO:-4}_l2c_${jid}.md"; TO=$((30+60*REP))
  cat > $TMP/$name <<J
# Job $name  (owner l2c, Level 2 dev lane: no collision-free grasp / approach)
Purpose: Level 2 dev test of $sid group $k with toolkit l2tk_$TK (repeats $REP, NO publish). Template: jobpool/templates/level2.md
Est: 1 Isaac slot, ~10-60 min.
Runner: bash
Result: self
Timeout: $TO
Needs on the VM (image): ~/rss/isaac, ~/rss/robosimstudio/.venv, ~/rss/rss_real2sim_pipeline, gcloud/gsutil auth.
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2c/toolkit/l2tk_$TK.tgz (md5 $TK; fetched+verified by the script).
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2c/toolkit/l2cjob_dfda9f8f.sh ~/rss/pool/$jid/l2cjob.sh && [ "\$(md5sum < ~/rss/pool/$jid/l2cjob.sh | cut -c1-8)" = dfda9f8f ]
## Run (non-interactive; re-runnable from scratch after preemption)
bash ~/rss/pool/$jid/l2cjob.sh $jid $sid $k $TK 0 $REP
## Output
The script uploads to gs://rss-frozen1000-sync/jobpool/out/l2c/$jid/: RESULT.md (first line DONE or FAILED), result.json, mp4, logs.tgz, job.log.
Runner: nothing else to upload; mv the job to done/ (prefix FAILED_ if RESULT.md says FAILED).
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "$jid $sid $k" | tee -a ~/rss/l2dev/l2c/jobs.txt
done; rm -rf $TMP
