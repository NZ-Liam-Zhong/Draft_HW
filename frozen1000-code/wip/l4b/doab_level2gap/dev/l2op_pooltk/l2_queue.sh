#!/bin/bash
# Turn scene ids into queued Level 2 pool jobs (one job per line).
# usage: l2_queue.sh [-p PRIO] [-t TOOLKIT_MD5] [-n] [--no-publish] SID[:K] ...   (or '-' to read SID[:K] lines from stdin)
#   SID       -> one job running every group of SID listed in gs://.../level2gap/queue.tsv
#   SID:K     -> one job for group K only
#   -g GSDIR  -> dev graphs from GSDIR/<sid>/ (forces --no-publish)
#   -f FILMGS -> staged film dir (gs) passed as run_gap --film (needs -g; forces --no-publish)
#   -t        -> toolkit md5 (default: jobpool/inputs/l2op/toolkit/LATEST);  -n dry run (print, do not upload)
B=gs://rss-frozen1000-sync; P=7; TK=""; DRY=0; PUB=1; G=""; F=""; args=()
while [ $# -gt 0 ]; do case $1 in -p) P=$2; shift 2;; -t) TK=$2; shift 2;; -g) G=${2%/}; PUB=0; shift 2;; -f) F=${2%/}; PUB=0; shift 2;; -n) DRY=1; shift;; --no-publish) PUB=0; shift;;
  -) mapfile -t L; args+=("${L[@]}"); shift;; *) args+=("$1"); shift;; esac; done
[ -n "$TK" ] || TK=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST | awk '{print $2}')
case "$G" in ""|gs://*) ;; *) G=$B/${G#/};; esac; case "$F" in ""|gs://*) ;; *) F=$B/${F#/};; esac
[ ${#TK} = 32 ] || { echo "no toolkit md5"; exit 1; }
gsutil -q ls $B/jobpool/inputs/l2op/toolkit/l2tk_$TK.tgz >/dev/null 2>&1 || { echo "toolkit $TK not uploaded"; exit 1; }
TMP=$(mktemp -d)
for a in "${args[@]}"; do
  [ -z "$a" ] && continue
  sid=${a%%:*}; k=all; [[ $a == *:* ]] && k=${a##*:}
  if [ $k = all ]; then n=$(gsutil cat $B/level2gap/queue.tsv | awk -v s=$sid '$1==s{print $2}' | sort -u | wc -l); [ $n -gt 0 ] || n=1; else n=1; fi
  TO=$(( 30 + 120*n ))
  jid="l2_${sid}_$( [ $k = all ] && echo all || echo g$k )_${TK:0:6}${G:+dg}"; name="${P}_l2op_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: Level 2 operator (graph-as-policy, fleet flags --record --repeats 2) on $sid group(s) $k, pinned toolkit l2tk_$TK.
Est: 1 Isaac slot per group, ~5-60 min per group (groups run one after another). Template: jobpool/templates/level2.md
Runner: bash
Result: self
Timeout: $TO
Needs on the VM (image): ~/rss/isaac, ~/rss/robosimstudio/.venv, ~/rss/rss_real2sim_pipeline, gcloud/gsutil auth.
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/l2tk_$TK.tgz (md5 $TK; fetched+verified by the script).
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/l2job.sh ~/rss/pool/$jid/l2job.sh
## Run (non-interactive; re-runnable from scratch after preemption: just run it again)
bash ~/rss/pool/$jid/l2job.sh $jid $sid $k $TK $PUB${G:+ $G/$sid}${F:+ $F}
## Output
The script itself uploads to gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (success marker, first line DONE or FAILED),
<sid>__g<k>.result.json, <sid>__g<k>.mp4, logs.tgz, job.log. With publish=1 it also writes level2gap/done/<sid>__g<k> and
from_gcp/doability_level2gap/ like the fleet worker (never replaces a strict result with a non-strict one).
Runner: nothing else to upload; mv the job to done/ (prefix FAILED_ if RESULT.md says FAILED).
J
  if [ $DRY = 1 ]; then echo "would queue $name"; else gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"; fi
done
rm -rf $TMP
