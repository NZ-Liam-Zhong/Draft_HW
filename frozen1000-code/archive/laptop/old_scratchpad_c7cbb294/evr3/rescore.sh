#!/bin/bash
# rescore.sh <toolkit> <out root> <sid list file>: level1 on each twin's saved goal with the given toolkit
TK=$1; OUT=$2; W=~/rss/robosimstudio/examples/live/twins
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
mkdir -p $OUT
for s in $(cat $3); do
  [ -f $OUT/$s/l1/level1_result.json ] && continue
  d=$OUT/$s; rm -rf $d; mkdir -p $d; T=$W/${s}__level1
  [ -f $T/doability/goal.json ] || { echo "$s NOGOAL" >> $OUT/finished.txt; continue; }
  rsync -a --exclude doability $T/ $d/twin/
  timeout 900 ~/rss/isaac/bin/python $TK/level1.py --bundle $W/${s}__isaac --twin $d/twin --goal $T/doability/goal.json --out $d/l1 > $d/l1.log 2>&1
  # keep the freshly keyed twin_info cache in the twin itself (load_twin_info only trusts a matching key_sha1)
  [ -f $d/twin/twin_info.json ] && ! grep -q pose_map_error $d/twin/twin_info.json && ! cmp -s $d/twin/twin_info.json $T/twin_info.json && [ -w $T ] && cp $d/twin/twin_info.json $T/.twin_info.json.rs && mv -f $T/.twin_info.json.rs $T/twin_info.json
  new=$(python3 -c "import json;print(json.load(open('$d/l1/level1_result.json')).get('pass'))" 2>/dev/null)
  echo "$s new=$new" >> $OUT/finished.txt
done
echo ALLDONE >> $OUT/finished.txt
