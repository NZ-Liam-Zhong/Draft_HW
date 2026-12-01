#!/bin/bash
cd /opt/rss/cloth
P="env OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 timeout 1800 /root/rss/isaac/bin/python pinch/pinch_rec.py"
G=$1
for v in A F2b F1 F3b C1 C2 B D2 D1; do $P out/$v/isaac --out rec/$v --gpu $G > rec_$v.log 2>&1; done
$P out/A/isaac --out rec/A_fixmat_capped --fix-material --gpu $G > /dev/null 2>&1
$P out/F2b/isaac --out rec/F2b_foam --set surfaceBendStiffness=600000 --gpu $G > /dev/null 2>&1
for v in A F2b F1 B; do $P out/$v/isaac --out rec/${v}_scrunch --mode scrunch --gpu $G > /dev/null 2>&1; done
echo ALLDONE > queue4.done
