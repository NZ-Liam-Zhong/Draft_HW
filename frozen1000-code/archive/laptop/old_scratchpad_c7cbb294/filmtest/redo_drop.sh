#!/bin/bash
# redo the drop test one item per run for scenes tested before pe_tests.sh changed
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1
for S in "$@"; do PAIRS=$(python3 bag_pairs.py twins/$S exp/base/$S/manifest.json); [ -z "$PAIRS" ] && continue
  for V in base patched; do i=0; for P in $(echo $PAIRS | tr "," " "); do i=$((i+1)); [ $i -gt 3 ] && break
    timeout 900 ~/rss/isaac/bin/python bag_test.py --bundle exp/$V/$S --twin twins/$S --pairs "$P" --mode drop \
      --out bag/$V/${S}_drop-$i.json > bag/$V/${S}_drop-$i.log 2>&1; done; done
  echo "$S drop redone"; done
