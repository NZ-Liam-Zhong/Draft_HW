#!/bin/bash
# rejudge.sh: L1 goal replays with the CURRENT doab_eval (pocket test) on every variant export of the soft scenes
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
for S in $(cat priority.txt); do G=goals/$S/doability/goal.json; [ -f $G ] || continue
  for V in base patched cap0.5 cap0.2; do [ -f exp/$V/$S/scene.usda ] || continue; O=l1v2/$V/$S
    [ -f $O/level1_result.json ] && continue; mkdir -p $O
    timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle exp/$V/$S --twin twins/$S --goal $G --out $O > $O/run.log 2>&1
    python3 -c "import json;r=json.load(open('$O/level1_result.json'));print('$V $S', 'PASS' if r['pass'] else 'fail', sum(c['pass'] for c in r['checks']),'/',len(r['checks']), 'stable', r.get('stable'))" 2>/dev/null || echo "$V $S ERROR"
  done; done; echo REJUDGEDONE
