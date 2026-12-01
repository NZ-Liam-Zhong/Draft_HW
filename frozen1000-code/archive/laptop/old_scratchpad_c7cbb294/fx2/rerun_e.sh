#!/bin/bash
# rerun_e.sh : re-verify fixer2's accepted E-package fixes under the current evaluator and re-stage with library_md5
while ! grep -q RERUN_DONE ~/rss/fixes2/rerun_lib.log 2>/dev/null; do sleep 30; done
declare -A PK=( [GX011579_402110b7df75]="eval_1 aa3a37e102ee3868faa89b1d17ad28e8" [raw_b8f1b53fb677]="eval_4 8bd780828922235f4014b8b0f87be5c9" [raw_830e9248a4ce]="eval_4 2ec23b8ec2f4bfa16a89137526787ce5" )
for F in "${!PK[@]}"; do
  set -- ${PK[$F]}; C=$1; M=$2; D=~/rss/fixes2/$F
  mv $D/after $D/after_prelib; mv $D/pipe.log $D/pipe_prelib.log 2>/dev/null
  NOCOPY=1 bash ~/rss/fixes2/tools/epipe.sh $F ${C}__$F $D/staged/doab/goal_fixer2.json
  cp -r $D/after_prelib/requal_rest5 $D/after/ 2>/dev/null
  python3 -c "
s=open('$D/FIX_src.md').read()
if 'current evaluator' not in s: s+='\n\nRe-verified 2026-11-13 under the current evaluator (doab_eval/level1 md5s in VERIFY.library_md5).'
open('$D/FIX_src.md','w').write(s)"
  python3 ~/rss/fixes2/tools/estage.py $F ${C}__$F --nas /mnt/nas/Finished_Scenes/$C/$F --nas-md5 $M --goal $D/staged/doab/goal_fixer2.json --fix "$(cat $D/FIX_src.md)" --accept "re-verified under current evaluator (VERIFY.library_md5)" > $D/restage.out 2>&1
  echo "$F $(tail -1 $D/restage.out)" >> ~/rss/fixes2/rerun_lib.log
done
echo RERUN_E_DONE >> ~/rss/fixes2/rerun_lib.log
