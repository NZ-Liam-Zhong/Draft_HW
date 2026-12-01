#!/bin/bash
# 019fea70 g1 rerun of l4d run8 on l4b (code6 = connector 3f5e998b, mech_prims d5456995; graph8; staged film 6020cd63; fleet level2.py live)
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70c
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
cd $D && LEVEL2GAP_ROOT=$D/root nice -n 5 ~/rss/robosimstudio/.venv/bin/python $D/code6/run_gap.py $S 1 --graph $D/graph8 --film $D/staged --record --repeats 1 > $D/g1.log 2>&1
echo G1DONE >> $D/g1.log
