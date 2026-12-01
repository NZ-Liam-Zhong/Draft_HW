#!/bin/bash
# queue l2a dev jobs: queue.sh TAG TOOLKIT_MD5 SID:K ...   (publish always off; out -> jobpool/out/l2a/<jobid>/)
B=gs://rss-frozen1000-sync; TAG=$1; TK=$2; shift 2; P=${PRIO:-4}; TMP=$(mktemp -d)
for a in "$@"; do sid=${a%%:*}; k=${a##*:}
  h=$(echo -n "$sid" | md5sum | cut -c1-6); jid="l2a_${TAG}_${h}_g${k}_${TK:0:6}"; name="${P}_l2a_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2a)
Purpose: Level 2 dev test (palm guard lane), $sid group $k, toolkit l2tk_$TK (no publish).
Est: 1 Isaac slot, ~5-60 min. Template: jobpool/templates/level2.md (same script as l2op's l2job.sh; own toolkit/out paths, publish off)
Runner: bash
Result: self
Timeout: 150
Needs on the VM (image): ~/rss/isaac, ~/rss/robosimstudio/.venv, ~/rss/rss_real2sim_pipeline, gcloud/gsutil auth.
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2a/toolkit/l2tk_$TK.tgz (md5 $TK; fetched+verified by the script).
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2a/toolkit/l2a_job.sh ~/rss/pool/$jid/l2job.sh
## Run (non-interactive; re-runnable from scratch after preemption: just run it again)
bash ~/rss/pool/$jid/l2job.sh $jid $sid $k $TK 0 ${GM:-shared}
## Output
The script uploads to gs://rss-frozen1000-sync/jobpool/out/l2a/$jid/: RESULT.md (first line DONE or FAILED), result.json, mp4, logs.tgz, job.log.
Nothing is published. Runner: mv the job to done/ (prefix FAILED_ if RESULT.md says FAILED).
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name $sid:$k"
done; rm -rf $TMP
