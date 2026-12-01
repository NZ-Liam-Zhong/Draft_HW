#!/bin/bash
# pe_tests.sh <sid>: per-scene tests on both exports (after pe_export.sh): L1 goal replay (b) and, for scenes whose
# task puts a rigid item into film, the bagging test (c) in modes start / drop / goal. Results under patch_eval/.
S=$1; E=~/rss/filmtest/patch_eval; cd $E
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
G=$E/goals/$S/doability/goal.json
PAIRS=$(python3 bag_pairs.py twins/$S exp/base/$S/manifest.json 2>/dev/null)
for V in base patched; do
  B=$E/exp/$V/$S; [ -f $B/scene.usda ] || { echo "$S $V no export"; continue; }
  if [ -f $G ]; then
    mkdir -p l1/$V/$S
    timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $B --twin twins/$S --goal $G --out l1/$V/$S > l1/$V/$S/run.log 2>&1
  fi
  if [ -n "$PAIRS" ]; then
    mkdir -p bag/$V
    for M in start goal; do
      [ $M = goal ] && [ ! -f $G ] && continue
      timeout 900 ~/rss/isaac/bin/python bag_test.py --bundle $B --twin twins/$S --pairs "$PAIRS" --mode $M --goal $G \
        --out bag/$V/${S}_$M.json > bag/$V/${S}_$M.log 2>&1
    done
    # drop: one item per run (items dropped together over stacked bags start inside each other), first 3 pairs
    i=0; for P in $(echo $PAIRS | tr "," " " | head -c 100000); do i=$((i+1)); [ $i -gt 3 ] && break
      timeout 900 ~/rss/isaac/bin/python bag_test.py --bundle $B --twin twins/$S --pairs "$P" --mode drop \
        --out bag/$V/${S}_drop-$i.json > bag/$V/${S}_drop-$i.log 2>&1
    done
  fi
done
echo "$S tests done pairs=$PAIRS"
