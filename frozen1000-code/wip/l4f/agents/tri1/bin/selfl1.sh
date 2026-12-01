#!/bin/bash
# selfl1 <stagedir>: L1 straight from the staged files
D=/tmp/tri1/stage/$1; O=/tmp/tri1/stage_l1/$1; mkdir -p $O; export OMNI_KIT_ACCEPT_EULA=YES
timeout 1800 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $D/staged_isaac --twin $D/staged_twin --goal $D/goal_used.json --out $O > $O/run.log 2>&1
python3 -c "
import json;r=json.load(open('$O/level1_result.json'));f=[c for c in r['checks'] if not c.get('pass')]
print('$1|'+('PASS' if r.get('pass') else 'FAIL')+'|stable=%s|%d/%d|err=%s'%(r.get('stable'),len(r['checks'])-len(f),len(r['checks']),str(r.get('error'))[:80]))" 2>/dev/null || echo "$1|ERROR $(tail -2 $O/run.log|tr '\n' ' '|cut -c1-200)"
