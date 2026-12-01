#!/bin/bash
# D: one Isaac rendering process at a time, on the GPU with the least memory used; attach-mode pinch
cd /home/rss/cloth
run() { # name dir args...
  n=$1; d=$2; shift 2
  g=$(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits | sort -t, -k2 -n | head -1 | cut -d, -f1)
  rm -rf out/$n
  OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 timeout 1500 ~/rss/isaac/bin/python pinch/pinch_test.py $d --out out/$n --gpu $g --render "$@" > out/$n.log 2>&1
  echo "$n gpu $g exit $?" >> dqueue2.log
}
run A A
run F1 F1
run F2b F2b
run F3b F3b
run C1 C1
run C2 C2
run B B
run D2 D2
run D1 D1
run A_fixmat_capped A --fix-material
run F2b_foam F2b --set surfaceBendStiffness=600000
run F1_foam F1 --set surfaceBendStiffness=600000
echo ALLDONE >> dqueue2.log
