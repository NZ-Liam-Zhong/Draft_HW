#!/bin/bash
# fixer1x queue: q1x.sh LIST  (lines: SID RUN CFGPATH|- [PACKER]); sequential, one process
cd ~/rss/fixes1x
while read s o c p; do
  [ -z "$s" ] && continue; P=${p:-isaac_pack_new.py}
  C=""; [ "$c" != "-" ] && C="--cfg $c"
  OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -v timeout 2400 ~/rss/isaac/bin/python $P --bundle $PWD/$s/acc_bundle/isaac --twin $s/twin --goal $s/ref_doab/goal.json --out $s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails $C > $s/$o.log 2>&1
  echo "PILOT_DONE $s $o $(grep ISAAC_PACK $s/$o.log | cut -c1-400)"
done < $1
echo ALLPILOTS
