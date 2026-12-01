#!/bin/bash
# fixer1af queue D on l4h (packer 73a3fc43): bec580c8 on corrected settled bundle 790d5b43 (fc_bundle) cfg1af_bA(+33)/bB(+23)/bC(+40)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
for t in bA bB bC; do w; BDIR=fc_bundle CFGD=cfg1af_$t ./pg1af.sh h$t $s | grep -o "ISAAC_PACK.\{0,300\}" | sed "s/^/$t /"; done
echo Q1AFD_DONE
