#!/bin/bash
# l2b dev jobs: q.sh TKMD5 TAG SID:K ...   (one job per scene-group, out/l2b/<jid>/)
B=gs://rss-frozen1000-sync; TK=$1; TAG=$2; shift 2
for a in "$@"; do sid=${a%%:*}; k=${a##*:}
  jid="l2b_${TAG}_$(echo $sid | md5sum | cut -c1-6)_g${k}_${TK:0:6}"; name="${PRI:-4}_l2b_${jid}.md"
  cat > /tmp/$name <<J
# Job $name  (owner l2b)
Purpose: Level 2 dev test (l2b, lane no-free-goal-spot) on $sid group $k with dev toolkit l2tk_$TK (never publishes).
Est: 1 Isaac slot, ~5-60 min. Template: jobpool/templates/level2.md (same script as l2op's l2job.sh, l2b paths, publish off)
Runner: bash
Result: self
Timeout: 150
Needs on the VM (image): ~/rss/isaac, ~/rss/robosimstudio/.venv, ~/rss/rss_real2sim_pipeline, gcloud/gsutil auth.
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2b/toolkit/l2tk_$TK.tgz (md5 $TK; fetched+verified by the script).
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2b/toolkit/l2bjob.sh ~/rss/pool/$jid/l2bjob.sh
## Run (non-interactive; re-runnable from scratch after preemption: just run it again)
bash ~/rss/pool/$jid/l2bjob.sh $jid $sid $k $TK 0
## Output
The script uploads to gs://rss-frozen1000-sync/jobpool/out/l2b/$jid/: RESULT.md (first line DONE or FAILED), result.json, mp4, logs.tgz, job.log.
Runner: nothing else to upload; mv the job to done/ (prefix FAILED_ if RESULT.md says FAILED).
J
  gsutil -q cp /tmp/$name $B/jobpool/queue/$name && echo "$jid" ; rm -f /tmp/$name
done
