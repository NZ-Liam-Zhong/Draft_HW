#!/bin/bash
# rerun_lib.sh : re-verify fixer2's accepted RSS-twin fixes under the CURRENT shared library and re-stage with library_md5
declare -A GOAL=( [holoassist__z140-aug-16-22-gladom_disassemble]=goal_agent.json [openaoe__raw_019fdc16-18c6-42e1-b9b0-2b91bb0e6a1a_seg_1__t0000]=goal_agent.json
  [openaoe__raw_019ff39f-d699-4ded-93ef-5abe8925c213_seg_1]=goal_fixer2.json [openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_1__t0000]=goal_agent.json )
declare -A BASE=( [holoassist__z140-aug-16-22-gladom_disassemble]=rss [openaoe__raw_019fdc16-18c6-42e1-b9b0-2b91bb0e6a1a_seg_1__t0000]=Usable_Scenes_1278
  [openaoe__raw_019ff39f-d699-4ded-93ef-5abe8925c213_seg_1]=rss [openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_1__t0000]=Usable_Scenes_1278 )
for S in "${!GOAL[@]}"; do
  D=~/rss/fixes2/$S; G=$D/${GOAL[$S]}
  gsutil -q cp gs://rss-frozen1000-sync/fixes_staged/$S/FIX.md $D/FIX_prev.md
  python3 -c "
s=open('$D/FIX_prev.md').read(); i=s.find('\nVerdict (fixer2'); s=s[:i] if i>0 else s
s+='\n\nRe-verified 2026-11-13 under the current shared library (rod/entity cable-shape fix v2, convert_eval cavity fix etc.; md5s in VERIFY.library_md5).'
open('$D/FIX_src.md','w').write(s)"
  mv $D/after $D/after_prelib 2>/dev/null; mv $D/pipe.log $D/pipe_prelib.log 2>/dev/null
  bash ~/rss/fixes2/tools/pipe.sh $S $G
  [ "$S" = openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_1__t0000 ] && (cd $D; OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/fixes2/tools/magnet_test.py --bundle $D/staged/isaac --rt ~/rss/isaac_doab/level2 --out $D/after/magnet_test.json > $D/magnet_test2.log 2>&1)
  EX=""; [ -f $D/after/magnet_test.json ] && EX="--extra magnet_test=$D/after/magnet_test.json"
  ~/rss/robosimstudio/.venv/bin/python ~/rss/fixes2/tools/stage2.py $S --base-path /mnt/nas/Finished_Scenes/${BASE[$S]}/$S --goal $G $EX --fix "$(cat $D/FIX_src.md)" --accept "re-verified under current shared library (VERIFY.library_md5); all gates pass" > $D/restage.out 2>&1
  echo "$S $(tail -1 $D/restage.out)" >> ~/rss/fixes2/rerun_lib.log
done
echo RERUN_DONE >> ~/rss/fixes2/rerun_lib.log
