#!/bin/bash
# fixer1m pilots on l4h: pg1l.sh PACKER OUTNAME SID...   (bundle = SID/acc_bundle/isaac; cfg = cfg/SID.json if present)
cd ~/rss/fixes1g; pk=$1; o=$2; shift 2
for s in "$@"; do
  C=""; [ -f cfg1m/$s.json ] && C="--cfg cfg1m/$s.json"
  OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -v timeout 2400 ~/rss/isaac/bin/python $pk --bundle $PWD/$s/acc_bundle/isaac --twin $PWD/$s/twin --goal $s/ref_doab/goal.json --out $s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails $C > $s/$o.log 2>&1
  echo "PILOT_DONE $s $(grep -o "Elapsed.*" $s/$o.log) $(grep ISAAC_PACK $s/$o.log | cut -c1-500)"
done
echo ALLPILOTS
