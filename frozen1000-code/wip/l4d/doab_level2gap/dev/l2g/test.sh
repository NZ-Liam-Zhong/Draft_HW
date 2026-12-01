#!/bin/bash
# L2g: level2.py L2Sem plumbing test (noop routine) on GX011187 (observer), Video_8256 (mechcount), 019fd53f l2c case (regression)
R=~/rss/doab_level2gap/dev/l2g; T=~/rss/robosimstudio/examples/live/twins
while :; do l=$(cut -d' ' -f1 /proc/loadavg); awk -v l=$l 'BEGIN{exit !(l<38.4)}' && break; sleep 30; done
run() { n=$1; b=$2; t=$3
  mkdir -p $R/out_$n
  OMNI_KIT_ACCEPT_EULA=YES timeout 1800 nice -n 5 ~/rss/isaac/bin/python $R/level2/level2.py --bundle $b --twin $t --routine $R/noop.py --out $R/out_$n --grippers 1 --doab-dir ~/rss/isaac_doab --max-seconds 30 > $R/run_$n.log 2>&1
  echo "L2GDONE $n rc=$?" >> $R/run_$n.log; }
run gx $T/egoinfinity__GX011187_3a3f68cfc2e6__isaac $T/egoinfinity__GX011187_3a3f68cfc2e6__level1
run v8256 $T/egoinfinity__Video_8256a6813d4b__isaac $T/egoinfinity__Video_8256a6813d4b__level1
L=$R; run reg53f $L/case/src/isaac $L/case/staged_twin
echo ALLDONE > $R/ALLDONE
