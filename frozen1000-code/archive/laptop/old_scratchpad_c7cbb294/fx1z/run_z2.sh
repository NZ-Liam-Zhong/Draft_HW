#!/bin/bash
export OMNI_KIT_ACCEPT_EULA=YES; cd ~/rss/fixes/f1z; B=$PWD/f1j/ba0295/staged; G=$PWD/f1j/cmp/egoinfinity__Video_ba0295fc0962/goal.json
for rt in v2 b6; do
  ~/rss/isaac/bin/python tf_diag.py --bundle $B/isaac --twin $B/twin --goal $G --rt $PWD/f1r/rt_$rt --out rth2_${rt}.json --screws center_thread --rethread > rth2_${rt}.log 2>&1
  echo "rth2 $rt $(grep -h THREAD_FRICTION_TEST rth2_${rt}.log | cut -c1-700)"
done; echo Z2DONE
