#!/bin/bash
# reg.sh: no-regression check of staged mech_prims a13cf3fe + gap_connector 9f19ad81 on strict-passing ops, 2 at a time, no upload.
R=~/rss/doab_level2gap/dev/stage4; B=gs://rss-frozen1000-sync/level2gap
run1() {
  sid=$1; k=$2; g=$R/graphs/$sid; mkdir -p $g
  [ -f $g/workflow.json ] || gcloud storage rsync -q $B/graphs/$sid $g >/dev/null 2>&1
  LEVEL2GAP_ROOT=$R/root ~/rss/robosimstudio/.venv/bin/python $R/code/run_gap.py $sid $k --graph $g --repeats 1 > $R/logs/${sid}__g$k.log 2>&1
  echo "REG ${sid}__g$k $(tail -1 $R/logs/${sid}__g$k.log | cut -c1-300)"
}
export -f run1; export R B
xargs -P 2 -L 1 bash -c "run1 \$0 \$1" < $R/set.txt
echo REGDONE
