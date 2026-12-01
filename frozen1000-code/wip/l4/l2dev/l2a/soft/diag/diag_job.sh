#!/bin/bash
# l2a stick diag: settle a film_reexport bundle with the toolkit's mech_runtime; usage: diag_job.sh <jobid> <sid> <tk_md5> <rigid,csv> <sheets,csv>
set -u
JOB=$1; SID=$2; TKM=$3; RIG=$4; SH=$5
B=gs://rss-frozen1000-sync; T=$B/jobpool/inputs/l2a/toolkit; O=$B/jobpool/out/l2a/$JOB
W=$HOME/rss/pool/$JOB/work; rm -rf $W; mkdir -p $W/tk $W/bundle; LOG=$W/job.log; exec > >(tee -a $LOG) 2>&1
fail() { printf "# %s FAILED\nreason: %s\n" "$JOB" "$*" > $W/RESULT.md; gsutil -q cp $W/RESULT.md $LOG $O/; exit 2; }
gsutil -q cp $T/l2tk_$TKM.tgz $W/tk/ || fail "no toolkit"
[ "$(md5sum < $W/tk/l2tk_$TKM.tgz | cut -c1-32)" = "$TKM" ] || fail "toolkit md5"
tar xzf $W/tk/l2tk_$TKM.tgz -C $W/tk || fail untar
RT=$(dirname $(find $W/tk -path "*isaac_doab/level2/mech_runtime.py" | head -1)); [ -n "$RT" ] || fail "no mech_runtime"
gsutil -q -m cp -r "$B/film_reexport/out/$SID/isaac/*" $W/bundle/ || fail "bundle fetch"
gsutil -q cp $T/stick_diag.py $W/ || fail "no diag script"
OMNI_KIT_ACCEPT_EULA=YES timeout 1500 $HOME/rss/isaac/bin/python $W/stick_diag.py --bundle $W/bundle --rt $RT --out $W/diag.json --rigid "$RIG" --sheets "$SH" > $W/isaac.log 2>&1
rc=$?; tail -5 $W/isaac.log
[ -s $W/diag.json ] && printf "# %s DONE rc %s\n" "$JOB" $rc > $W/RESULT.md || printf "# %s FAILED rc %s\n" "$JOB" $rc > $W/RESULT.md
gsutil -q cp $W/RESULT.md $LOG $W/isaac.log $O/; [ -s $W/diag.json ] && gsutil -q cp $W/diag.json $O/
rm -rf $W/bundle $W/tk
