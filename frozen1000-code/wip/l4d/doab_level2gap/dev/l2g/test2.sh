#!/bin/bash
# L2g: level2.py 576a231e L2Sem noop plumbing test #2 (GX011187 observer start guard, EM1-0770 after/ever_held, EM1-0796 time_scope, Video_8256)
R=~/rss/doab_level2gap/dev/l2g; T=~/rss/robosimstudio/examples/live/twins
while :; do l=$(cut -d' ' -f1 /proc/loadavg); awk -v l=$l 'BEGIN{exit !(l<38.4)}' && break; sleep 30; done
run() { n=$1; b=$2; t=$3; rm -rf $R/out2_$n; mkdir -p $R/out2_$n
  OMNI_KIT_ACCEPT_EULA=YES timeout 1800 nice -n 5 ~/rss/isaac/bin/python $R/level2/level2.py --bundle $b --twin $t --routine $R/noop.py --out $R/out2_$n --grippers 1 --doab-dir ~/rss/isaac_doab --max-seconds 30 > $R/run2_$n.log 2>&1
  echo "L2GDONE $n rc=$?" >> $R/run2_$n.log; }
run gx $T/egoinfinity__GX011187_3a3f68cfc2e6__isaac $T/egoinfinity__GX011187_3a3f68cfc2e6__level1
run e0770 $R/caryx__EM1-0770/src/isaac $R/caryx__EM1-0770/staged_twin
run e0796 $T/caryx__EM1-0796__isaac $R/tw0796
run v8256 $T/egoinfinity__Video_8256a6813d4b__isaac $T/egoinfinity__Video_8256a6813d4b__level1
echo ALLDONE > $R/ALLDONE2
