#!/bin/bash
# fixer1ab queue: q1ab.sh LIST  (lines: SID RUN CFG|- [PACKER] [GOAL]); sequential, one process
cd ~/rss/fixes1x
while read s o c p g t; do
  [ -z "$s" ] && continue; P=${p:-isaac_pack_new.py}; [ "$P" = "-" ] && P=isaac_pack_new.py; G=${g:-$s/ref_doab/goal.json}
  C=""; [ "$c" != "-" ] && C="--cfg $c"
  OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -v timeout 2400 ~/rss/isaac/bin/python $P --bundle $PWD/$s/acc_bundle/isaac --twin $s/${t:-twin} --goal $G --out $s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails $C > $s/$o.log 2>&1
  echo "PILOT_DONE $s $o $(grep ISAAC_PACK $s/$o.log | cut -c1-600)"
done < $1
echo ALLPILOTS
