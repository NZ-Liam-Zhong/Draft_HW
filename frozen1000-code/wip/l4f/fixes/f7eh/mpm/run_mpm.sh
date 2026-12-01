#!/bin/bash
# f7e helper: MPM compare live vs fix (mpm.py 9382deb7). Run from this dir: nohup ./run_mpm.sh > run_mpm.out 2>&1 &
# Needs ~/rss/robosimstudio (+ .venv) and ~/rss/rss_real2sim_pipeline as on the fixer VMs. GPU >= ~6 GB free per run.
D=$(cd $(dirname $0); pwd); cd $D/mcmp
export OMNI_KIT_ACCEPT_EULA=YES
# gsutil drops symlinks (py/assets) and empty dirs (twin/run): point assets at the live tree, recreate run/
export ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets
for t in */twin; do mkdir -p $t/run; done
while read s; do
  [ -z "$s" ] && continue
  for v in live fix; do
    [ -f $s/$v.json ] && continue
    if [ $v = fix ]; then P=$D/py:; else P=; fi
    for try in $(seq 1 12); do
      PYTHONPATH=$P$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline STEPS=120 timeout 3600 nice ~/rss/robosimstudio/.venv/bin/python $D/tools/mpm_cmp_probe.py $s/twin/scene.py $PWD/$s/$v.json > $s/$v.log 2>&1
      rc=$?; echo "rc=$rc try=$try" >> $s/$v.log
      grep -q "Failed to allocate\|Failed to create volume\|out of memory" $s/$v.log || break
      sleep 180
    done
    echo "$s $v rc=$rc try=$try"
  done
done < $D/pending6.txt
python3 $D/tools/mcmp_table.py $D/mcmp > $D/table.txt 2>&1
echo LISTDONE
