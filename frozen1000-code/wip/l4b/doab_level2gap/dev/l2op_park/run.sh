#!/bin/bash
# 019fea70 g1: fea70c setup (code6, graph8, staged film) + dev level2.py 474c7a5a (judge-holding park lowers the part before opening)
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70c; P=~/rss/doab_level2gap/dev/l2op_park
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
cd $D && LEVEL2GAP_HARNESS=$P/l2/level2.py LEVEL2GAP_ROOT=$P/root nice -n 5 ~/rss/robosimstudio/.venv/bin/python $D/code6/run_gap.py $S 1 --graph $D/graph8 --film $D/staged --record --repeats 1 > $P/g1.log 2>&1
echo G1DONE >> $P/g1.log
