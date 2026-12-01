#!/bin/bash
# jolt_v2b.sh: host-relative screw fix (rt_v2b 15ccd5f0) on the fresh split-weld 1ddaa export: all jolt phases + screw torque controls;
# controls under v2 / b6 for the screw torque phases.
export OMNI_KIT_ACCEPT_EULA=YES; J=~/rss/fixes/f1z/jolt; D=$J/newexp; O=$J/v2b; mkdir -p $O
run() { timeout 600 nice -n 5 ~/rss/isaac/bin/python $J/jolt_test.py --bundle $D/isaac --twin $D/twin --rt $2 --phase $3 --out $O/$1_$3.json > $O/$1_$3.log 2>&1
  echo "$1 $3 $(grep -h JOLT_TEST $O/$1_$3.log | python3 -c "import sys,json;l=sys.stdin.read();j=json.loads(l.split('JOLT_TEST',1)[1]);print('pass',j['pass'],'after',j['after'],'seated_breaks',len(j['seated_breaks']))" 2>&1 | tail -1)" >> $O/summary.txt; }
for ph in none tray frame_push frame_twist screw_below screw_above; do run v2b $J/rt_v2b $ph; done
for ph in screw_below screw_above; do run v2 $J/rt_v2 $ph; run b6 $HOME/rss/isaac_doab/level2 $ph; done
echo V2BDONE >> $O/summary.txt
