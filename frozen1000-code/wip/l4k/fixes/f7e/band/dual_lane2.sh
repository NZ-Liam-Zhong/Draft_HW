#!/bin/bash
# fixer 7e: band pre-strain inertness lane: one build, live/new/live exports (dual_export2.py, --settle 0).
# dual_lane.out: '<sid> rc prestrained=[..] new_vs_old=IDENTICAL|<cmp> old2_vs_old=...', DUAL2DONE at the end
cd ~/rss/fixes/f7e/band; B=gs://rss-frozen1000-sync/to_gcp/doability; R=$HOME/rss
while read s; do
  [ -z "$s" ] && continue
  T=byte/$s/twin; D=$PWD/dual2/$s
  [ -f $D.done ] && continue
  [ -d $T ] || { mkdir -p byte/$s; gsutil -q -m cp -r $B/$s/twin byte/$s/ > byte/$s/pull.log 2>&1; mkdir -p $T/run; }
  rm -rf $D; mkdir -p $D
  (cd $R/robosimstudio && PYTHONPATH=$R/rss_real2sim_pipeline:$R/robosimstudio ROBOSIMSTUDIO_ASSETS=$R/robosimstudio/assets \
    timeout 2400 nice .venv/bin/python $R/fixes/f7e/band/dual_export2.py $R/fixes/f7e/band/$T $D --settle 0) > $D.log 2>&1
  rc=$?
  c() { cmp -s $D/old/scene.usda $D/$1/scene.usda && echo IDENTICAL || python3 $R/fixes/f7e/tools/usda_cmp.py $D/old/scene.usda $D/$1/scene.usda | tr ' ' ','; }
  echo "$s rc=$rc $(grep -o 'DUAL .*\]\]' $D.log | tr -d ' ') new_vs_old=$(c new) old2_vs_old=$(c old2)"
  touch $D.done
done < "$1"
echo DUAL2DONE
