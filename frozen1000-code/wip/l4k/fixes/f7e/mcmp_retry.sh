#!/bin/bash
# fixer 7e: MPM compare lane with retry on GPU OOM (shared GPU). Skips scenes with json. Up to 12 tries per run, 3 min apart.
cd ~/rss/fixes/f7e/mcmp
while read s; do
  [ -z "$s" ] && continue
  for v in live fix; do
    [ -f $s/$v.json ] && continue
    if [ $v = fix ]; then P=$HOME/rss/fixes/f7e/py:; else P=; fi
    for try in $(seq 1 12); do
      PYTHONPATH=$P$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline STEPS=120 timeout 3600 nice ~/rss/robosimstudio/.venv/bin/python ~/rss/fixes/f7e/tray/mpm_cmp_probe.py $s/twin/scene.py $PWD/$s/$v.json > $s/$v.log 2>&1
      rc=$?; echo "rc=$rc try=$try" >> $s/$v.log
      grep -q "Failed to allocate\|Failed to create volume\|out of memory" $s/$v.log || break
      sleep 180
    done
    echo "$s $v rc=$rc try=$try"
  done
done < "$1"
echo LISTDONE
