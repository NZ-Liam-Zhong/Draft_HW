#!/bin/bash
cd /opt/rss/cloth
until [ -f att1.done ]; do sleep 10; done
P="env OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 timeout 1800 /root/rss/isaac/bin/python pinch/pinch_att.py"
for v in C1 C2 D1 D2 F2 F3 F3b; do $P out/$v/isaac --out out/$v/att --gpu 1 > out/$v/att.log 2>&1; done
$P out/A/isaac --out out/A/att_fixmat_capped --fix-material --gpu 1 > /dev/null 2>&1
$P out/F1/isaac --out out/F1/att_foam --set surfaceBendStiffness=600000 --gpu 1 > /dev/null 2>&1
$P out/F2b/isaac --out out/F2b/att_foam --set surfaceBendStiffness=600000 --gpu 1 > /dev/null 2>&1
for r in 2 3; do for v in A F1 F2b; do $P out/$v/isaac --out out/$v/att_r$r --gpu 1 > /dev/null 2>&1; done; done
echo ALLDONE > queue3.done
