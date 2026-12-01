#!/bin/bash
# 019fea70 g1 code6 (L2g): code3 + edge_pinch thin-part grip (connector 5e12dcfe) + mech_prims d5456995
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
cd $D && LEVEL2GAP_ROOT=$D/root nice -n 5 ~/rss/robosimstudio/.venv/bin/python $D/code6/run_gap.py $S 1 --graph $D/graph8 --film $D/staged --record --repeats 1 > $D/g1l.log 2>&1
echo G1DONE >> $D/g1l.log
