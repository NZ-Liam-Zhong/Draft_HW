#!/bin/bash
# L2h: v4 (ext_patches 573df381) g29 + regression d40ab1d1 g11, 7af68b32 g3; one at a time behind capwait; no upload
D=~/rss/doab_level2gap/dev/l2h_artic
O=$D/logs/chain_v4.out
echo "chain start $(date -u +%T)" > $O
for job in "egoinfinity__3da8c7b7b1f149b1946de8d18a06c743 29" "egoinfinity__d40ab1d18fd045e2ac0ba1a564e4dc43 11" "egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec1 3"; do
  set -- $job; sid=$1; k=$2
  [ -d $D/root/$sid ] || cp -r ~/rss/doab_level2gap/$sid $D/root/
  [ -d $D/root/${sid}__g$k ] || { [ -d ~/rss/doab_level2gap/${sid}__g$k ] && cp -r ~/rss/doab_level2gap/${sid}__g$k $D/root/; }
  bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
  echo "start $sid g$k $(date -u +%T) load $(cut -d' ' -f1 /proc/loadavg)" >> $O
  LEVEL2GAP_ROOT=$D/root LEVEL2GAP_LIVE=$D/live nice -n 5 ~/rss/robosimstudio/.venv/bin/python $D/code/run_gap.py $sid $k --graph $D/root/$sid/graph --repeats 1 --record > $D/logs/v4_${sid##*__}_g$k.log 2>&1
  echo "end $sid g$k $(date -u +%T) rc $?" >> $O
  tail -1 $D/logs/v4_${sid##*__}_g$k.log | cut -c1-700 >> $O
done
echo CHAINDONE >> $O
