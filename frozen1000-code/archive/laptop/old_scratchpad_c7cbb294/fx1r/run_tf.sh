#!/bin/bash
# run_tf.sh [extra args]: thread_friction_test on ba0295 (new exporter bundle), each runtime x 2 screws, one at a time
export OMNI_KIT_ACCEPT_EULA=YES; cd ~/rss/fixes/f1r; B=~/rss/fixes/f1j/ba0295/staged; G=~/rss/fixes/f1j/cmp/egoinfinity__Video_ba0295fc0962/goal.json
tag=${TAG:-tf}; rts=${RTS:-b6 632 coul}
for rt in $rts; do for sc in center_thread seat_thread_1; do
  ~/rss/isaac/bin/python thread_friction_test.py --bundle $B/isaac --twin $B/twin --goal $G --rt $PWD/rt_$rt --out ${tag}_${rt}_$sc.json --screws $sc "$@" > ${tag}_${rt}_$sc.log 2>&1
  echo "$rt $sc $(grep -h THREAD_FRICTION_TEST ${tag}_${rt}_$sc.log | cut -c1-600)"
done; done; echo TFDONE
