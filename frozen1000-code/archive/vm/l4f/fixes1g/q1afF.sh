#!/bin/bash
cd ~/rss/fixes1g; s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
for t in bF bG; do BDIR=fc_bundle CFGD=cfg1af_$t ./pg1af.sh h$t $s | grep -o "ISAAC_PACK.\{0,400\}" | sed "s/^/$t /"; done
echo Q1AFF_DONE
