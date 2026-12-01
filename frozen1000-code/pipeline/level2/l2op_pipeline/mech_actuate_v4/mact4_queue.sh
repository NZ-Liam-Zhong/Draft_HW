#!/bin/bash
# queue mech_actuate v4 jobs (also triage rungs on v4): mact4_queue.sh [-p 4] [-R 3] [-t tk] <sid>:<mech[,mech]>:<variant>:<states> ...
# release md5 per sid from the all-scene args (sid@REL#N), as the all-scene run. jid = m4_<sid>_<mechhash6>_<variant>_<tk6>_<routine6>_R<R>
B=gs://rss-frozen1000-sync; P=4; RP=3; TK=""; args=()
ARGS=${TRI_ARGS:-$HOME/rss/doab_level2gap/dev/l2op_mact/allscene/mact_all_args_R3_posted2035.txt}
while [ $# -gt 0 ]; do case $1 in -p) P=$2; shift 2;; -R) RP=$2; shift 2;; -t) TK=$2; shift 2;; *) args+=("$1"); shift;; esac; done
[ -n "$TK" ] || TK=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST | awk '{print $2}')
RV=$(gsutil cat $B/jobpool/inputs/l2op/mact4/mech_actuate_routine.py | md5sum | cut -c1-6)
TMP=$(mktemp -d)
for a in "${args[@]}"; do
  IFS=: read sid only var sts <<< "$a"
  rel=$(grep -m1 -E "^$sid(:[^@]*)?@" $ARGS | sed 's/^[^@]*@//; s/#.*//'); [ -n "$rel" ] || { echo "no release md5 for $sid"; continue; }
  mh=$(echo -n "$only" | md5sum | cut -c1-6); ns=$(tr ',' '\n' <<< "$sts" | grep -c .)
  jid="m4_${sid}_${mh}_${var}_${TK:0:6}_${RV}_R$RP"; name="${P}_l2op_${jid}.md"; to=$((ns*RP*25+40)); case $var in clip) to=$((ns*RP*75+40));; iters_x*) to=$((ns*RP*25*${var#iters_x}+40));; esac
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: mech_actuate v4 (hand-speed screw twist + seal drag servo, f7c diag): $sid mechanisms $only, variant $var, states $sts, release $rel, pinned toolkit l2tk_$TK, routine $RV*, $RP repeats.
Est: 1 Isaac slot, ~$((ns*RP*4))-$((ns*RP*20)) min.
Runner: bash
Result: self
Timeout: $to
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/l2tk_$TK.tgz; code gs://rss-frozen1000-sync/jobpool/inputs/l2op/mact4/
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/mact4/mact4_job.sh ~/rss/pool/$jid/mact4_job.sh
## Run
bash ~/rss/pool/$jid/mact4_job.sh $jid $sid $TK $only $rel $RP $var $sts $RV
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED), source.json, mech_actuate.json, verdicts.txt, level2*.log, job.log.
J
  gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"
done
rm -rf $TMP
