#!/bin/bash
# pack1128.sh TAG DOABDIR : deployed packer 31400aa0 on GX011128 tw09/e09 with cfg1al_g, level1 from DOABDIR
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
cd ~/rss/fx7d/w
SID=egoinfinity__GX011128_c1649ebaf7a7
/usr/bin/time -v timeout 2400 ~/rss/isaac/bin/python isaac_pack_new.py --bundle $SID/f1al/e09/isaac --twin $SID/f1al/tw09 \
  --goal $SID/ref_doab/goal.json --out $SID/$1 --doab $2 --l1-even-if-gate-fails --cfg cfg1al_g/$SID.json > $SID/$1.log 2>&1
echo "rc=$?" >> $SID/$1.log
