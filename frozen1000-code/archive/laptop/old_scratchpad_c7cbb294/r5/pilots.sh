#!/bin/bash
cd ~/rss/fixes1c
for s in egoinfinity__85eb86699d1a41fcb73668e001aa5e26 egoinfinity__GX011440_ca0ba802db9d egoinfinity__d678405760db4f82855fd276fce34f86; do
  B=~/rss/film_reexport/out/$s/isaac
  OMNI_KIT_ACCEPT_EULA=YES /usr/bin/time -v timeout 2400 ~/rss/isaac/bin/python isaac_pack.py --bundle $B --twin $s/twin --goal $s/ref_doab/goal.json --out $s/pack2 --doab ~/rss/isaac_doab --l1-even-if-gate-fails > $s/pack2.log 2>&1
  echo "PILOT_DONE $s $(grep ISAAC_PACK $s/pack2.log | cut -c1-300)"
done
echo ALLPILOTS
