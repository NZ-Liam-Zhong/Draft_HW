#!/bin/bash
# usage: pilots3.sh OUTNAME SID...
cd ~/rss/fixes1x; o=$1; shift
for s in "$@"; do
  B=$(cat $s/BUNDLE 2>/dev/null || echo ~/rss/film_reexport/out/$s/isaac)
  C=""; [ -f cfg/$s.json ] && C="--cfg cfg/$s.json"
  OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -v timeout 2400 ~/rss/isaac/bin/python isaac_pack_new.py --bundle $B --twin $s/twin --goal $s/ref_doab/goal.json --out $s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails $C > $s/$o.log 2>&1
  echo "PILOT_DONE $s $(grep -o 'Elapsed.*' $s/$o.log) $(grep ISAAC_PACK $s/$o.log | cut -c1-400)"
done
echo ALLPILOTS
