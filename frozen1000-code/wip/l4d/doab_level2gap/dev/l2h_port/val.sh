#!/bin/bash
# L2h: validate code6 soft-pinch port on FLEET bases (connector 472f86c2 = fd38c9ae + 3f5e998b changes; mech_prims e7767ed5 = d8057606 + d5456995 slide/edge_push)
P=~/rss/doab_level2gap/dev/l2h_port; F=~/rss/doab_level2gap/dev/fea70; R=~/rss/doab_level2gap/dev/fscoop
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
LEVEL2GAP_ROOT=$P/root_fea nice -n 5 ~/rss/robosimstudio/.venv/bin/python $P/code/run_gap.py $S 1 --graph $F/graph --film $F/staged --record --repeats 1 > $P/logs/fea.log 2>&1
echo "FEA rc $? $(tail -1 $P/logs/fea.log | cut -c1-400)" >> $P/logs/val.out
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
LEVEL2GAP_ROOT=$P/root_fs nice -n 5 ~/rss/robosimstudio/.venv/bin/python $P/code/run_gap.py caryx__EM1-0114 9 --graph $R/graphs/caryx__EM1-0114 --repeats 1 --record > $P/logs/fs.log 2>&1
echo "FS rc $? $(tail -1 $P/logs/fs.log | cut -c1-400)" >> $P/logs/val.out
echo VALDONE >> $P/logs/val.out
