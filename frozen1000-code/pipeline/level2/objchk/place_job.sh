#!/bin/bash
# ROBOT PLACEMENT pool job (l2op s586; place.py over reach.py v3, unchanged): several scenes per job, CPU only (no Isaac).
# usage: place_job.sh <jobid> <sid>[,<sid>...]
# per sid: released bundle + twin + goal via mact_source (release index md5-checked) -> place.py -> place_<sid>.json + reach_<sid>_{base,c0..}.json
# out: gs://rss-frozen1000-sync/jobpool/out/l2op/<jobid>/ {RESULT.md, reach_<sid>.json, reach_<sid>.log, source_<sid>.json, job.log}
set -u
JOB=$1; SIDS=$2
B=gs://rss-frozen1000-sync; C=$B/jobpool/inputs/l2op/objchk; M=$B/jobpool/inputs/l2op/mact4; O=$B/jobpool/out/l2op/$JOB
IDX=$B/scratch/coordinator/release_scene_md5.tsv
MJCF=$HOME/rss/robosimstudio/assets/embodiments/yam/yam_bimanual_arms.xml; MJCF_MD5=ad183a81c1993e36ad014b43af8f6d83
PY=$HOME/rss/robosimstudio/.venv/bin/python
W=$HOME/rss/pool/$JOB/work; rm -rf "$W"; mkdir -p "$W/code"; LOG=$W/job.log; exec > >(tee -a "$LOG") 2>&1
fail() { echo "FAILED: $*"; printf "# %s FAILED\nhost %s  %s\nreason: %s\n" "$JOB" "$(hostname)" "$(date -u +%FT%TZ)" "$*" > $W/RESULT.md
         gsutil -q cp $W/RESULT.md $LOG $O/; exit 2; }
echo "start $(date -u +%FT%TZ) host $(hostname) load $(cut -d' ' -f1 /proc/loadavg) job $JOB"
[ -x $PY ] || fail "robosimstudio venv missing"
[ "$(md5sum < $MJCF | cut -c1-32)" = "$MJCF_MD5" ] || fail "YAM MJCF md5 differs on this VM ($MJCF)"
$PY -c "import mujoco, trimesh, pxr" || fail "venv lacks mujoco/trimesh/pxr"
[ -f $HOME/rss/isaac_doab/doab_eval.py ] || fail "no live doab_eval.py"; echo "doab_eval $(md5sum < $HOME/rss/isaac_doab/doab_eval.py | cut -c1-32) (live, name index only)"
for f in reach.py place.py; do gsutil -q cp $C/$f $W/code/ || fail "fetch $f"; done
gsutil -q cp $C/mact_source.py $W/code/ || fail "fetch mact_source.py"  # s551: objchk copy (eval_package flat layout)
( cd $W/code && gsutil -q cp $C/MD5SUMS . && md5sum -c --quiet --ignore-missing MD5SUMS ) || fail "objchk code md5 mismatch"
n=0; nok=0; : > $W/summary.tsv
for sid in ${SIDS//,/ }; do
  n=$((n+1)); D=$W/s/$sid; mkdir -p $D
  if ! (cd $W/code && $PY -P -c "
import sys, json; from pathlib import Path; sys.path.insert(0, '.')
import mact_source as m
src, why = m.resolve('$sid', Path('$D'), index='$IDX')
if src is None: print('SOURCE_PROBLEM', why); sys.exit(3)
json.dump(src, open('$D/source_pick.json', 'w'), default=str, indent=1)
s = src
print('goal_url', s.get('goal_url'))
open('$D/goal_url', 'w').write(s.get('goal_url') or '')
") > $D/source.log 2>&1; then
    echo -e "$sid\tSOURCE_FAIL\t$(tail -1 $D/source.log)" >> $W/summary.tsv; gsutil -q cp $D/source.log $O/source_$sid.log; continue; fi
  gu=$(cat $D/goal_url); gd=$D/goaldir; mkdir -p $gd
  if [ -n "$gu" ]; then
    for f in $($PY -c "import json;g=json.load(open('$D/level1_goal.json'));print(' '.join(v.get('file','') for v in (g.get('deformable_points') or {}).values()))"); do
      gsutil -q cp ${gu%/*}/$f $gd/ 2>/dev/null || echo "no deformable goal file $f"; done; fi
  TW=$D/src/twin; [ -n "$(ls -A $TW 2>/dev/null)" ] || TW=$D/src/isaac  # s551 eval_package: no twin dir
  if [ ! -s $D/level1_goal.json ]; then echo -e "$sid\tGOAL_MISSING\t$(grep -o '"goal_note": "[^"]*"' $D/source_pick.json)" >> $W/summary.tsv
    gsutil -q cp $D/source_pick.json $O/source_$sid.json; rm -rf $D/src; continue; fi
  timeout 7200 $PY -P $W/code/place.py --usda $D/src/isaac/scene.usda --twin $TW --goal $D/level1_goal.json --goal-dir $gd --out $D/place.json --sid $sid > $D/place.log 2>&1
  rc=$?; v=$(grep '^VERDICT' $D/place.log | tail -1 | cut -c1-200); [ -n "$v" ] || v="rc=$rc $(tail -1 $D/place.log)"
  echo -e "$sid\t$v" >> $W/summary.tsv; [ -f $D/place.json ] && nok=$((nok+1))
  gsutil -q cp $D/place.json $O/place_$sid.json 2>/dev/null; gsutil -q cp $D/place.log $O/place_$sid.log; gsutil -q cp $D/reach_${sid}_*.json $O/ 2>/dev/null; gsutil -q cp $D/source_pick.json $O/source_$sid.json
  rm -rf $D/src
done
{ [ $nok -gt 0 ] && echo "# $JOB DONE" || echo "# $JOB FAILED"; echo "host $(hostname) $(date -u +%FT%TZ) scenes $n with result $nok"; echo; cat $W/summary.tsv; } > $W/RESULT.md
gsutil -q cp $W/RESULT.md $W/summary.tsv $LOG $O/
cat $W/RESULT.md
