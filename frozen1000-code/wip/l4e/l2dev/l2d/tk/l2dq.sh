#!/bin/bash
# l2d dev queue: l2dq.sh TKMD5 REPEATS PRIO TAG SID:K ...  -> queue/<PRIO>_l2d_<jid>.md (no publish, out/l2d/<jid>)
B=gs://rss-frozen1000-sync; TK=$1; REP=$2; P=$3; TAG=$4; shift 4
gsutil -q ls $B/jobpool/inputs/l2d/toolkit/l2tk_$TK.tgz >/dev/null 2>&1 || { echo "toolkit $TK not uploaded"; exit 1; }
TMP=$(mktemp -d)
for a in "$@"; do
  sid=${a%%:*}; k=${a##*:}; TO=$(( 30 + 75*REP ))
  jid="l2d_${TAG}_$(echo $sid | md5sum | cut -c1-6)_g${k}_${TK:0:6}"; name="${P}_l2d_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2d, Level 2 dev lane grasp slip / finger force)
Purpose: Level 2 dev test of $sid group $k with toolkit l2tk_$TK (repeats $REP, NO publish). Template: jobpool/templates/level2.md
Est: 1 Isaac slot, ~10-60 min.
Runner: bash
Result: self
Timeout: $TO
Needs on the VM (image): ~/rss/isaac, ~/rss/robosimstudio/.venv, ~/rss/rss_real2sim_pipeline, gcloud/gsutil auth.
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2d/toolkit/l2tk_$TK.tgz (md5 $TK; fetched+verified by the script).
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2d/toolkit/l2djob.sh ~/rss/pool/$jid/l2djob.sh
## Run (non-interactive; re-runnable from scratch after preemption)
bash ~/rss/pool/$jid/l2djob.sh $jid $sid $k $TK 0 $REP
## Output
The script uploads to gs://rss-frozen1000-sync/jobpool/out/l2d/$jid/: RESULT.md (first line DONE or FAILED), result.json, mp4, logs.tgz, job.log.
Runner: nothing else to upload; mv the job to done/ (prefix FAILED_ if RESULT.md says FAILED).
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
