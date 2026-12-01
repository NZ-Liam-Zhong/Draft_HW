#!/bin/bash
# run_pushin.sh <scene> <routine> <start_state> : push-in on base / patched / cap0.5 exports, recorded, ONE AT A TIME
# (three recorded runs at once ran the L4 out of memory: RTX allocation failures, PhysX scene corrupted)
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
S=$1; RT=$2; ST=$3
for V in ${PI_VARIANTS:-patched base cap0.5}; do O=$E/pushin/$V/$S; mkdir -p $O
  timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle exp/$V/$S --twin twins/$S --routine $RT \
    --grippers ${PI_GRIPPERS:-2} --start-state $ST --out $O --record --max-seconds 200 --max-wall 2200 > $O/run.log 2>&1
  echo "== $V"; grep "\[routine\]" $O/run.log | grep -E "RESULT|inserted|lifted|mouth held|g1 strip" | cut -c1-400
  python3 -c "import json;r=json.load(open('$O/level2_result.json'));print('valid_strict',r.get('valid_strict'),'valid_relaxed',r.get('valid_relaxed'),'checks',sum(c['pass'] for c in r['checks']),'/',len(r['checks']), str(r.get('invalid_reasons'))[:300])" 2>/dev/null
done
