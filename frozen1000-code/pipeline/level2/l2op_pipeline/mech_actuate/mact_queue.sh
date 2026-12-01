#!/bin/bash
# queue mech_actuate pool jobs: mact_queue.sh [-p 4] [-R repeats, default 3] [-W mech_wall_s, default 1200] [-T timeout_min] [-t tkmd5] [-r REL] [-n] <sid>[:only1,only2][@REL][#N] ...
# budget is per MECHANISM (driver --mech-wall); job Timeout = backstop = 2 states x R x (10 min + N x mech_wall), N = #N
# (actuated mechanisms in the job, as written by allscene build.py; else the :only count; else 60*R+30 min). -T overrides.
# REL = NAS released scene.usda md5 (32 hex) | release index tsv (gs/path) | U (unverified); default: index in mact_source.py / env
B=gs://rss-frozen1000-sync; P=4; TK=""; DRY=0; TO=""; RP=3; MW=1200; REL0=""; args=()
while [ $# -gt 0 ]; do case $1 in -p) P=$2; shift 2;; -T) TO=$2; shift 2;; -R) RP=$2; shift 2;; -W) MW=$2; shift 2;; -t) TK=$2; shift 2;; -r) REL0=$2; shift 2;; -n) DRY=1; shift;; *) args+=("$1"); shift;; esac; done
[ -n "$TK" ] || TK=$(gsutil cat $B/jobpool/inputs/l2op/toolkit/LATEST | awk '{print $2}')
MV=$(gsutil cat $B/jobpool/inputs/l2op/mact/mech_actuate_routine.py | md5sum | cut -c1-6)
TMP=$(mktemp -d)
for a in "${args[@]}"; do
  nm=""; [[ $a == *#* ]] && { nm=${a##*#}; a=${a%#*}; }
  rel=$REL0; [[ $a == *@* ]] && { rel=${a#*@}; a=${a%%@*}; }
  sid=${a%%:*}; only=""; [[ $a == *:* ]] && only=${a#*:}
  [ -z "$nm" ] && [ -n "$only" ] && nm=$(echo "$only" | tr ',' '\n' | grep -c .)
  to=$TO; if [ -z "$to" ]; then if [ -n "$nm" ]; then to=$(( 2*RP*(10 + (nm*MW+59)/60) )); else to=$((60*RP+30)); fi; fi
  jid="mact_${sid}_${TK:0:6}_${MV}_R$RP"; [ -n "$only" ] && jid="${jid}_o$(echo -n "$only" | md5sum | cut -c1-4)"; name="${P}_l2op_${jid}.md"
  cat > $TMP/$name <<J
# Job $name  (owner l2op @ l4b)
Purpose: L2 layer-1 mechanism actuation test (mech_actuate, direct-wrench column) on the RELEASED $sid (release ${rel:-index}), pinned toolkit l2tk_$TK, routine md5 $MV*, $RP repeats per state (majority verdict + MARGINAL flag), budget per mechanism ${MW} s wall (${nm:-?} mechanisms).
Est: 1 Isaac slot, ~$((15*RP))-$((40*RP)) min.
Runner: bash
Result: self
Timeout: $to
Toolkit: gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/l2tk_$TK.tgz; code gs://rss-frozen1000-sync/jobpool/inputs/l2op/mact/
## Setup
mkdir -p ~/rss/pool/$jid && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/mact/mact_job.sh ~/rss/pool/$jid/mact_job.sh
## Run
bash ~/rss/pool/$jid/mact_job.sh $jid $sid $TK "$only" "$rel" $RP $MW
## Output
gs://rss-frozen1000-sync/jobpool/out/l2op/$jid/: RESULT.md (first line DONE/FAILED), source.json, mech_actuate.json, verdicts.txt, level2.log, job.log.
J
  if [ $DRY = 1 ]; then echo "would queue $name"; else gsutil -q cp $TMP/$name $B/jobpool/queue/$name && echo "queued $name"; fi
done
rm -rf $TMP
