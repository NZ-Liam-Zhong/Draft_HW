#!/bin/bash
# rep_eval.sh <sid> <priority>: repeat-run verdict for a scene whose single-run comparison regressed.
# 1. fr_one.sh with the default film rule (full export, roundtrip, checks, L1 run 1 -> bucket out/<sid>)
# 2. two more runs each of isaac_check (rest) and Level 1 on the shipped (base) and patched bundles, plus 3 fresh
#    isaac_check runs on base (the single-run comparison used the shipped isaac_check.json from export time)
# 3. rep_verdict.py: majority/median per check -> VERIFY.repeat (spread per check), accepted or not; upload.
S=$1; P=$2; R=~/rss/film_reexport; T=$R/tools; B=gs://rss-frozen1000-sync/film_reexport; W=$R/rep/$S
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
rm -rf $W; mkdir -p $W
env RSS_SOFT_X=default bash $T/fr_one.sh $S $P > $W/fr_one.out 2>&1
[ -f $R/logs/$S/INFRA ] && { echo "{\"scene\": \"$S\", \"infra\": \"$(cat $R/logs/$S/INFRA)\"}"; exit 3; }
SRC=$R/src/$S; TOP=$R/out/$S; TWIN=$SRC/twin; [ -f $SRC/fixed_twin/scene.py ] && TWIN=$SRC/fixed_twin; G=$SRC/goal.json
cp $TOP/l1_base/level1_result.json $W/l1_base_1.json 2>/dev/null; cp $TOP/l1_patched/level1_result.json $W/l1_patched_1.json 2>/dev/null
cp $TOP/isaac/isaac_check.json $W/rest_patched_1.json 2>/dev/null
for V in base patched; do
  BB=$TOP/isaac; [ $V = base ] && BB=$SRC/isaac
  for k in 1 2 3; do
    [ $V = patched ] && [ $k = 1 ] && continue
    C=$W/b_${V}_$k; rm -rf $C; cp -r $BB $C; rm -f $C/isaac_check.json
    timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $C --gpu 0 > $W/rest_${V}_$k.log 2>&1
    cp $C/isaac_check.json $W/rest_${V}_$k.json 2>/dev/null
    if [ -f $G ] && [ $k != 1 ]; then
      timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $C --twin $TWIN --goal $G --out $W/l1_${V}_$k > $W/l1_${V}_$k.log 2>&1
      cp $W/l1_${V}_$k/level1_result.json $W/l1_${V}_$k.json 2>/dev/null
    fi
    rm -rf $C
  done
done
python3 $T/rep_verdict.py $S $W $TOP
gsutil -q cp $TOP/VERIFY.json $TOP/status.json $B/out/$S/
if [ -f $TOP/ACCEPTED ]; then gsutil -q cp $TOP/ACCEPTED $B/out/$S/ACCEPTED; else gsutil -q rm $B/out/$S/ACCEPTED 2>/dev/null; fi
gsutil -q -m cp -r $W $B/rep/ > /dev/null 2>&1
