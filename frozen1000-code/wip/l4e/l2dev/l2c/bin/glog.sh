#!/bin/bash
# glog.sh SID K : fetch published level2_log.json of a group and print planner messages
D=~/rss/l2dev/l2c/ex/logs; mkdir -p $D; f=$D/$1__g$2.json
[ -s $f ] || gsutil -q cp gs://rss-frozen1000-sync/from_gcp/doability_level2gap/$1__g$2/doability/level2gap_run1/level2_log.json $f
python3 -c "
import json,sys;d=json.load(open(sys.argv[1]))
for m in d['messages']:
    if any(k in m for k in ('planner','PLANNER','GAPNODE','clear_')): print(m[:int(sys.argv[2])])
" $f ${3:-400}
