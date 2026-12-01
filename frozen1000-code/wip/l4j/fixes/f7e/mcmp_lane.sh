#!/bin/bash
# fixer 7e: mcmp_lane.sh LIST  -- per MPM scene, live library then the private fix, mpm_cmp_probe.py, 120 steps after build
cd ~/rss/fixes/f7e/mcmp
while read s; do
  [ -z "$s" ] && continue
  for v in live fix; do
    [ -f $s/$v.json ] && continue
    if [ $v = fix ]; then P=$HOME/rss/fixes/f7e/py:; else P=; fi
    PYTHONPATH=$P$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline STEPS=120 timeout 3600 nice ~/rss/robosimstudio/.venv/bin/python ~/rss/fixes/f7e/tray/mpm_cmp_probe.py $s/twin/scene.py $PWD/$s/$v.json > $s/$v.log 2>&1
    echo "rc=$?" >> $s/$v.log; echo "$s $v $(tail -1 $s/$v.log)"
  done
done < "$1"
echo LISTDONE
