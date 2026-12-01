#!/bin/bash
# pe_l2.sh: replay the saved L2/L2a routines of the bagging scenes on both exports (no recording). One result per
# run carries both palm rules (valid_strict / valid_relaxed).
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
run() { S=$1; LV=$2; R=$3; NG=$4
  for V in base patched; do
    O=$E/l2run/$V/${S}_$LV; mkdir -p $O
    timeout 3000 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle exp/$V/$S --twin twins/$S \
      --routine l2/$S/$LV/doability/$R --grippers $NG --out $O --max-seconds 300 --max-wall 2700 > $O/run.log 2>&1
    python3 -c "import json;r=json.load(open('$O/level2_result.json'));print('$V $S $LV', 'checks',sum(c['pass'] for c in r['checks']),'/',len(r['checks']),'valid_strict',r.get('valid_strict'),'valid_relaxed',r.get('valid_relaxed'),'routine_ok',r.get('routine_ok'))" 2>/dev/null || echo "$V $S $LV ERROR"
  done; }
run egoinfinity__26d5f0149cbb4564b69b189133dd4c96 level2 routine.py 1 >> l2_summary.txt 2>&1 &
run egoinfinity__d678405760db4f82855fd276fce34f86 level2a routine_run5.py 1 >> l2_summary.txt 2>&1 &
run egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 level2a routine_run5.py 1 >> l2_summary.txt 2>&1 &
wait; echo L2DONE >> l2_summary.txt
