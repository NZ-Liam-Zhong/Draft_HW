#!/bin/bash
# one Isaac job at a time; starts after the B probe chain (its last output) exists
cd /opt/rss/cloth
until [ -f out/B/pinch_rssbend_it32/pinch.json ]; do sleep 10; done
P="env OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 timeout 1800 /root/rss/isaac/bin/python pinch/pinch_test.py"
for v in C1 D1; do SKIP_EXPORT=1 ./run.sh $v 2 > gates_$v.txt 2>&1; done
for v in F1 F2 F3; do SKIP_EXPORT=1 ./run.sh $v 2 > gates_$v.txt 2>&1; done
for v in C1 C2 D1 D2 F1 F2 F3; do $P out/$v/isaac --out out/$v/pinch --gpu 2 > out/$v/pinch.log 2>&1; done
for v in F1 F2; do $P out/$v/isaac --out out/$v/pinch_foam --set surfaceBendStiffness=600000 --gpu 2 > out/$v/pinch_foam.log 2>&1; done
echo ALLDONE > queue1.done
