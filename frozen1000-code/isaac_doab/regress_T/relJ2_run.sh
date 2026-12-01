#!/bin/bash
# one queue on l4i: wait for fixer1h's suite, 3 repeats of 162253 (J), then the full J suite
R=~/rss/isaac_doab/regress; cd $R
while pgrep -f "run_suite.py --toolkit /home/test/rss/isaac_doab_1c" >/dev/null; do sleep 30; done
C=$R/cases/jointscope_162253
for k in 1 2 3; do
  W=/tmp/rep162253_$k; rm -rf $W; mkdir -p $W; cp -a $C/jointscope_162253__level1 $W/twin
  OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab_relJ/level1.py --bundle $C/jointscope_162253__isaac --twin $W/twin --goal $C/goal.json --out $W/l1 > $W/l1.log 2>&1
  python3 -c "
import json; r=json.load(open('$W/l1/level1_result.json'))
print('REP $k', [(i, c['check']['args'].get('joint'), c.get('value'), c.get('pass')) for i,c in enumerate(r['checks']) if c['check'].get('measure')=='joint_position'])"
done
echo REPS_DONE
EOF_MARK=1
