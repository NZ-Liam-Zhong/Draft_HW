#!/bin/bash
# run_z.sh: fixer 1z thread tests on l4g (one Isaac at a time). ba0295 bundle with 1j/1r exporter.
export OMNI_KIT_ACCEPT_EULA=YES; cd ~/rss/fixes/f1z; B=$PWD/f1j/ba0295/staged; G=$PWD/f1j/cmp/egoinfinity__Video_ba0295fc0962/goal.json
one() { tag=$1 rt=$2 sc=$3; shift 3
  ~/rss/isaac/bin/python tf_diag.py --bundle $B/isaac --twin $B/twin --goal $G --rt $PWD/f1r/rt_$rt --out ${tag}_${rt}_$sc.json --screws $sc "$@" > ${tag}_${rt}_$sc.log 2>&1
  echo "$tag $rt $sc $(grep -h 'THREAD_FRICTION_TEST\|TF_NOCOLLIDE' ${tag}_${rt}_$sc.log | cut -c1-700)"; }
one rth v2 center_thread --rethread
one rth b6 center_thread --rethread
TF_NOCOLLIDE=/root/Objects/mount_screw_1 one nc v2 seat_thread_1
echo ZDONE
