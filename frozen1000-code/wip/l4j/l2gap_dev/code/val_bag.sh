#!/bin/bash
# val_bag.sh MODE SID K [SID K ...]: dev validation with template graphs; facts from bagfacts/ (full targets) or the
# fleet graph; film bundle auto (ACCEPTED only). Dev root + dev twins (not counted by rescore).
MODE=$1; shift
export LEVEL2GAP_ROOT=~/rss/l2gap_dev/root_$MODE LEVEL2GAP_LIVE=~/rss/l2gap_dev/twins_$MODE
mkdir -p $LEVEL2GAP_LIVE
C=~/rss/l2gap_dev/code
while [ $# -ge 2 ]; do
  SID=$1; K=$2; shift 2
  G=$LEVEL2GAP_ROOT/$SID/graph_g$K; mkdir -p $G
  F=~/rss/l2gap_dev/bagfacts/$SID.json
  [ -f $F ] || F=~/rss/doab_level2gap/$SID/graph/facts.json
  python3 -c "import json;f=json.load(open('$F'));f['targets']=[t for t in f['targets'] if t['group']==$K];f['target_groups']=[$K];json.dump(f,open('$G/facts.json','w'))"
  ~/rss/isaac/bin/python.real $C/author.py $G/facts.json $G --template-only > /dev/null
  ( ~/rss/robosimstudio/.venv/bin/python $C/run_gap.py $SID $K --graph $G --record --repeats 1 > $LEVEL2GAP_ROOT/${SID}__g$K.out 2>&1 & )
  sleep 20
done
