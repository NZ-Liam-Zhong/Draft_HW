#!/bin/bash
# val.sh: run the grasp validation set with the dev level2gap copy (dev/gapgrasp), 2 at a time, no upload.
D=~/rss/doab_level2gap/dev/gapgrasp; R=~/rss/doab_level2gap/dev/gval; mkdir -p $R/logs
B=gs://rss-frozen1000-sync/level2gap
run1() {
  sid=$1; k=$2; g=$R/graphs/$sid; mkdir -p $g
  [ -f $g/workflow.json ] || gcloud storage rsync -q $B/graphs/$sid $g >/dev/null 2>&1
  LEVEL2GAP_ROOT=$R/root ~/rss/robosimstudio/.venv/bin/python $D/run_gap.py $sid $k --graph $g --repeats 1 > $R/logs/${sid}__g$k.log 2>&1
  echo "VAL ${sid}__g$k $(tail -1 $R/logs/${sid}__g$k.log | cut -c1-400)"
}
export -f run1; export D R B
xargs -P 2 -L 1 bash -c 'run1 $0 $1' < $R/set.txt
echo VALDONE
