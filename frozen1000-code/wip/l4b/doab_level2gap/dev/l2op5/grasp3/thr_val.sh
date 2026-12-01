#!/bin/bash
# thr_val.sh: threaded before/after set on the FLEET level2gap code (mech_runtime 632a0cfc), 2 at a time, no upload.
R=~/rss/doab_level2gap/dev/thr632; mkdir -p $R/logs
B=gs://rss-frozen1000-sync/level2gap
run1() {
  sid=$1; k=$2; g=$R/graphs/$sid; mkdir -p $g
  [ -f $g/workflow.json ] || gcloud storage rsync -q $B/graphs/$sid $g >/dev/null 2>&1
  LEVEL2GAP_ROOT=$R/root ~/rss/robosimstudio/.venv/bin/python ~/rss/isaac_doab/level2gap/run_gap.py $sid $k --graph $g --repeats 1 > $R/logs/${sid}__g$k.log 2>&1
  echo "THR ${sid}__g$k"
}
export -f run1; export R B
xargs -P 2 -L 1 bash -c 'run1 $0 $1' < $R/set.txt
echo THRDONE
