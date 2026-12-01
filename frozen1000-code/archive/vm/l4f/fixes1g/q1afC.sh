#!/bin/bash
# fixer1af queue C on l4h (packer isaac_pack_new.py = 73a3fc43): bec580c8 on settled bundle 94408acd (fb_bundle) cfg1af_bA/bB/bC; 8c34603b cfg1af_e/g
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
s=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
for t in bA bB bC; do w; BDIR=fb_bundle CFGD=cfg1af_$t ./pg1af.sh g$t $s | grep PILOT; done
s=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
for t in e g; do w; CFGD=cfg1af_$t ./pg1af.sh f$t $s | grep PILOT; done
echo Q1AFC_DONE
