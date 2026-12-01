#!/bin/bash
# rescore1800.sh <toolkit> <out> <list>: twin_info built alone first (timed, 1800 s pose-map limit), then level1 on that map
TK=$1; OUT=$2; W=${W:-~/rss/robosimstudio/examples/live/twins}
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 DOAB_POSE_MAP_TIMEOUT_S=3600 DOAB_POSE_MAP_RETRY_TIMEOUT_S=3600
mkdir -p $OUT
for s in $(cat $3); do
  d=$OUT/$s; rm -rf $d; mkdir -p $d; T=$W/${s}__level1
  [ -f $T/doability/goal.json ] || { echo "$s NOGOAL" >> $OUT/finished.txt; continue; }
  rsync -a --exclude doability --exclude twin_info.json $T/ $d/twin/
  t0=$(date +%s)
  ( cd $TK && ~/rss/isaac/bin/python -c "import sys; sys.path.insert(0,'.'); import doab_eval as de; from pathlib import Path; i=de.load_twin_info(Path('$d/twin'), bundle=Path('$W/${s}__isaac')); print('PM', len(i.get('pose_map') or {}), str(i.get('pose_map_error'))[:80])" ) > $d/twin_info_build.log 2>&1
  t1=$(date +%s)
  timeout 6000 ~/rss/isaac/bin/python $TK/level1.py --bundle $W/${s}__isaac --twin $d/twin --goal $T/doability/goal.json --out $d/l1 > $d/l1.log 2>&1
  [ -f $d/twin/twin_info.json ] && ! grep -q pose_map_error $d/twin/twin_info.json && [ -w $T ] && cp $d/twin/twin_info.json $T/.twin_info.json.rs && mv -f $T/.twin_info.json.rs $T/twin_info.json
  new=$(python3 -c "import json;print(json.load(open('$d/l1/level1_result.json')).get('pass'))" 2>/dev/null)
  echo "$s new=$new build_s=$((t1-t0)) $(grep -a '^PM' $d/twin_info_build.log | tail -1)" >> $OUT/finished.txt
done
echo ALLDONE >> $OUT/finished.txt
