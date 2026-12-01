#!/bin/bash
# jolt_new.sh: re-export 1ddaa with the LIVE exporter (split screw weld) and re-run jolt_test under v2 (+b6) on it.
export OMNI_KIT_ACCEPT_EULA=YES; J=~/rss/fixes/f1z/jolt; D=$J/newexp; rm -rf $D; mkdir -p $D; cp -a $J/twin $D/twin
cd ~/rss/rss_real2sim_pipeline
ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets PYTHONPATH=$HOME/rss/rss_real2sim_pipeline:$HOME/rss/robosimstudio timeout 2400 nice -n 5 ~/rss/robosimstudio/.venv/bin/python -m rss_isaac_export $D/twin --out $D/isaac > $D/export.log 2>&1
echo "export exit $? usda $(md5sum < $D/isaac/scene.usda | cut -c1-8) seated_1 $(grep -c 'def PhysicsJoint "seated_1"' $D/isaac/scene.usda)" >> $J/summary_new.txt
for rt in v2:$J/rt_v2 b6:$HOME/rss/isaac_doab/level2; do n=${rt%%:*}; R=${rt#*:}
  for ph in none tray frame_push frame_twist; do
    timeout 600 nice -n 5 ~/rss/isaac/bin/python $J/jolt_test.py --bundle $D/isaac --twin $D/twin --rt $R --phase $ph --out $D/${n}_${ph}.json > $D/${n}_${ph}.log 2>&1
    echo "NEW $n $ph $(grep -h JOLT_TEST $D/${n}_${ph}.log | python3 -c "import sys,json;l=sys.stdin.read();j=json.loads(l.split('JOLT_TEST',1)[1]);print('pass',j['pass'],'after',sorted(set(j['after'].values())),'seated_breaks',len(j['seated_breaks']))" 2>&1 | tail -1)" >> $J/summary_new.txt
  done
done; echo JOLTNEWDONE >> $J/summary_new.txt
