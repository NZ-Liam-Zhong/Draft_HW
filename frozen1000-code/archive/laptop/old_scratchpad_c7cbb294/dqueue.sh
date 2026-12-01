#!/bin/bash
# D: one Isaac rendering process at a time, on the GPU with the least memory used
cd /home/rss/cloth
run() { # name dir args...
  n=$1; d=$2; shift 2
  g=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | sort -t, -k2 -n | head -1 | cut -d, -f1)
  rm -rf out/$n
  OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 timeout 1500 ~/rss/isaac/bin/python pinch/pinch_test.py $d --out out/$n --gpu $g --render "$@" > out/$n.log 2>&1
  echo "$n gpu $g exit $?" >> dqueue.log
}
run A A
run B B
run C1 C1
run C2 C2
run D1 D1
run D2 D2
run F1 F1
run F2 F2
run F3 F3
run F1_foam F1 --set surfaceBendStiffness=600000
echo ALLDONE >> dqueue.log
