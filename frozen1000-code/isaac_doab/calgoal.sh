#!/bin/bash
# calgoal.sh <toolkit> <out root> <scene>...: measure_start (+ the twin's saved doability/goal.json through level1)
TK=$1; OUT=$2; shift 2; W=~/rss/robosimstudio/examples/live/twins
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
for s in "$@"; do
  d=$OUT/$s; rm -rf $d; mkdir -p $d; T=$W/${s}__level1
  cp -r $T $d/twin; rm -rf $d/twin/doability
  ~/rss/isaac/bin/python $TK/measure_start.py --bundle $W/${s}__isaac --twin $d/twin --out $d/doab > $d/ms.log 2>&1
  [ -f $T/doability/goal.json ] && ~/rss/isaac/bin/python $TK/level1.py --bundle $W/${s}__isaac --twin $d/twin --goal $T/doability/goal.json --out $d/l1 > $d/l1.log 2>&1
  old=$(python3 -c "import json;print(json.load(open('$T/doability/level1/level1_result.json')).get('pass'))" 2>/dev/null)
  new=$(python3 -c "import json;print(json.load(open('$d/l1/level1_result.json')).get('pass'))" 2>/dev/null)
  echo "$s old=$old new=$new" >> $OUT/finished.txt
done
echo ALLDONE >> $OUT/finished.txt
