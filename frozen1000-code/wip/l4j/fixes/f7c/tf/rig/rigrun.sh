#!/bin/bash
# rig tests (fixed name parse) on finished f7ctf job dirs: rigrun.sh JOBID...
PY=$HOME/rss/isaac/bin/python
for id in "$@"; do J=$HOME/rss/pool/$id
 while [ ! -f $J/RESULT.md ]; do sleep 60; done
 for v in old new; do [ -f $J/$v/isaac/manifest.json ] || continue; mkdir -p $J/$v/rig
  names=$(python3 -c "
import json;m=json.load(open('$J/$v/isaac/manifest.json'));print(' '.join([d['name'] for d in m.get('mechanisms',[]) if d.get('type')=='stick'][:2]))")
  for n in $names; do
   run() { t=$1; shift; (cd $J && timeout 1500 $PY $J/stick_test.py --rt $J/rt --bundle $J/$v/isaac --stick $n --hold-body "$@" --out $J/$v/rig/${t}_$n.json > $J/$v/rig/${t}_$n.log 2>&1); echo "$id $v $n $t rc=$?"; }
   run peel12 --edge-mm 12; run far --edge-mm 12 --peel-up 0.1 --peel-back 0.1; run tshear --peel-up 0 --peel-back=-0.005
  done; done; echo "$id RIGDONE"; done
