#!/bin/bash
# val_hinge.sh: hinge_arc validation on l4j (dev code + dev root; template graphs). Usage: val_hinge.sh new|old SID K ...
MODE=$1; shift
export LEVEL2GAP_ROOT=~/rss/l2gap_dev/root_$MODE LEVEL2GAP_HINGE=$MODE LEVEL2GAP_LIVE=~/rss/l2gap_dev/twins_$MODE
mkdir -p $LEVEL2GAP_LIVE
C=~/rss/l2gap_dev/code
while [ $# -ge 2 ]; do
  SID=$1; K=$2; shift 2
  G=$LEVEL2GAP_ROOT/$SID/graph; mkdir -p $G
  [ -f $G/facts.json ] || cp ~/rss/doab_level2gap/$SID/graph/facts.json $G/ 2>/dev/null || gcloud storage cp -q gs://rss-frozen1000-sync/level2gap/graphs/$SID/facts.json $G/
  [ -f $G/workflow.json ] || ~/rss/isaac/bin/python.real $C/author.py $G/facts.json $G --template-only > /dev/null
  ( ~/rss/robosimstudio/.venv/bin/python $C/run_gap.py $SID $K --graph $G --record --repeats 1 > $LEVEL2GAP_ROOT/${SID}__g$K.out 2>&1 & )
  sleep 20
done
