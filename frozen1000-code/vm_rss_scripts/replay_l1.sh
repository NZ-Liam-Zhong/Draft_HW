#!/bin/bash
# Replay every GOAL VALID Level 1 goal on this VM through the CURRENT evaluator (no agent): 2 at a time.
export OMNI_KIT_ACCEPT_EULA=YES
T=~/rss/robosimstudio/examples/live/twins; O=~/rss/doab_replay; mkdir -p $O
one() {
  s=$1; d=$T/${s}__level1; b=$T/${s}__isaac
  [ -f $d/doability/goal.json ] || { echo "$s|NO GOAL"; return; }
  mkdir -p $O/$s
  timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $b --twin $d --goal $d/doability/goal.json --out $O/$s > $O/$s/run.log 2>&1
  python3 -c "import json;r=json.load(open('$O/$s/level1_result.json'));print('$s|'+('PASS' if r.get('pass') else 'FAIL')+'|'+str(sum(1 for c in r['checks'] if c.get('pass')))+'/'+str(len(r['checks']))+'|unmeasurable='+str(len(r.get('unmeasurable') or [])))" 2>/dev/null || echo "$s|ERROR"
}
export -f one; export T O
for d in $T/*__level1; do s=$(basename $d __level1); head -1 $d/doability/DOABILITY_L1.md 2>/dev/null | grep -q "GOAL VALID" && echo $s; done | xargs -P 2 -I{} bash -c 'one {}' > $O/summary.txt
echo DONE >> $O/summary.txt
