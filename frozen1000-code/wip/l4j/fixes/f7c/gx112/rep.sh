#!/bin/bash
# rep.sh LANE "V:G:TAG ..." -> resq/V_G_TAG.out
cd ~/rss/fixes/f7c/gx112; mkdir -p resq
for x in $2; do IFS=: read V G T <<< "$x"; bash runp3.sh $V $G $T > resq/${V}_${G}_$T.out 2>&1; done
