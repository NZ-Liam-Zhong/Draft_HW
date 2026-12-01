#!/bin/bash
# fixer1n pilots on l4h: PK=packer.py CFGD=cfgdir pg1n.sh OUTNAME SID...   (bundle = SID/acc_bundle/isaac = ACCEPTED out/ export)
cd ~/rss/fixes1g; o=$1; shift; PK=${PK:-isaac_pack_new.py}; CFGD=${CFGD:-cfg}
for s in "$@"; do
  C=""; [ -f $CFGD/$s.json ] && C="--cfg $CFGD/$s.json"
  G=${GOAL:-ref_doab/goal.json}; [ "${TW:-twin}" = twin_l2 ] && [ -z "$GOAL" ] && [ -f $s/ref_doab/goal_noseal.json ] && G=ref_doab/goal_noseal.json
  OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -v timeout 2400 ~/rss/isaac/bin/python $PK --bundle $PWD/$s/${BDIR:-acc_bundle}/isaac --twin $PWD/$s/${TW:-twin} --goal $s/$G --out $s/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails $C > $s/$o.log 2>&1
  echo "PILOT_DONE $s $PK $(md5sum $PK|cut -c1-8) cfg=$C tw=${TW:-twin} goal=$G $(grep -o "Elapsed.*" $s/$o.log) $(grep ISAAC_PACK $s/$o.log | cut -c1-600)"
done
echo ALLPILOTS
