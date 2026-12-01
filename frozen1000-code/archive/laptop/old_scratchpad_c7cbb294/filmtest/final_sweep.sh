#!/bin/bash
# final_sweep.sh: after the export queue, fill in whatever is missing per scene and variant: L1 replay, bag tests
# (start, goal, drop-1..3 one item per run, inside), then aggregate. Safe to re-run (skips results that exist).
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
until grep -q ALLDONE export_summary.txt; do sleep 60; done
while pgrep -f "pe_tests_all.sh" >/dev/null; do sleep 60; done
bt() { timeout 900 ~/rss/isaac/bin/python bag_test.py "$@"; }
for S in $(cat priority.txt); do
  G=$E/goals/$S/doability/goal.json
  PAIRS=$(python3 bag_pairs.py twins/$S exp/base/$S/manifest.json 2>/dev/null)
  for V in base patched; do
    B=$E/exp/$V/$S; [ -f $B/scene.usda ] || continue
    if [ -f $G ] && [ ! -f l1/$V/$S/level1_result.json ]; then mkdir -p l1/$V/$S
      timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $B --twin twins/$S --goal $G --out l1/$V/$S > l1/$V/$S/run.log 2>&1; fi
    [ -z "$PAIRS" ] && continue; mkdir -p bag/$V
    for M in start goal inside; do
      [ $M = goal ] && [ ! -f $G ] && continue
      [ -f bag/$V/${S}_$M.json ] && continue
      bt --bundle $B --twin twins/$S --pairs "$PAIRS" --mode $M --goal $G --out bag/$V/${S}_$M.json > bag/$V/${S}_$M.log 2>&1
    done
    i=0; for P in $(echo $PAIRS | tr "," " "); do i=$((i+1)); [ $i -gt 3 ] && break
      [ -f bag/$V/${S}_drop-$i.json ] && continue
      bt --bundle $B --twin twins/$S --pairs "$P" --mode drop --out bag/$V/${S}_drop-$i.json > bag/$V/${S}_drop-$i.log 2>&1
    done
  done
  echo "$S swept"
done
python3 compare.py > /dev/null 2>&1
echo SWEEPDONE
