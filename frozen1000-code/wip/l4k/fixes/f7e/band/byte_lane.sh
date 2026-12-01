#!/bin/bash
# fixer 7e: band pre-strain byte check. Per scene: live exporter vs band prototype (963b097b), --settle 0 (as built,
# deterministic), then diff scene.usda + manifest counts. Output byte/<sid>/{old,new}/, byte_lane.out (BYTEDONE at end)
cd ~/rss/fixes/f7e/band; B=gs://rss-frozen1000-sync/to_gcp/doability
R=$HOME/rss; PY=$R/robosimstudio/.venv/bin/python
while read s; do
  [ -z "$s" ] && continue
  D=byte/$s; mkdir -p $D
  [ -d $D/twin ] || { gsutil -q -m cp -r $B/$s/twin $D/ > $D/pull.log 2>&1; mkdir -p $D/twin/run; }
  for v in old new; do
    [ -f $D/$v.rc ] && continue
    rm -rf $D/$v
    if [ $v = new ]; then P=$PWD/bandproto; C=$PWD/bandproto; else P=$R/rss_real2sim_pipeline; C=$R/robosimstudio; fi
    (cd $C && PYTHONPATH=$P:$R/rss_real2sim_pipeline:$R/robosimstudio ROBOSIMSTUDIO_ASSETS=$R/robosimstudio/assets \
      timeout 2400 nice $PY -m rss_isaac_export $OLDPWD/$D/twin --out $OLDPWD/$D/$v --settle 0) > $D/$v.log 2>&1
    echo $? > $D/$v.rc
  done
  pj=$(python3 -c "import json;print(json.load(open('$D/new/manifest.json')).get('counts',{}).get('rod_prestrained_joints',0))" 2>/dev/null)
  if cmp -s $D/old/scene.usda $D/new/scene.usda; then same=IDENTICAL; else same="DIFF $(diff $D/old/scene.usda $D/new/scene.usda | grep -c '^[<>]')"; fi
  echo "$s old=$(cat $D/old.rc) new=$(cat $D/new.rc) usda=$same prestrained_joints=$pj"
done < "$1"
echo BYTEDONE
