#!/bin/bash
cd /opt/rss/cloth
until [ -f queue1.done ] && [ $(grep -c "export exit" exports3.txt) -ge 2 ]; do sleep 15; done
P="env OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 timeout 1800 /root/rss/isaac/bin/python pinch/pinch_test.py"
for v in F2b F3b; do SKIP_EXPORT=1 ./run.sh $v 2 > gates_$v.txt 2>&1; done
for v in F2b F3b; do $P out/$v/isaac --out out/$v/pinch --gpu 2 > out/$v/pinch.log 2>&1; done
$P out/F2b/isaac --out out/F2b/pinch_foam --set surfaceBendStiffness=600000 --gpu 2 > out/F2b/pinch_foam.log 2>&1
# repeatability: baseline and F1 twice more
for r in 2 3; do for v in A F1 F2b; do $P out/$v/isaac --out out/$v/pinch_r$r --gpu 2 > /dev/null 2>&1; done; done
echo ALLDONE > queue2.done
