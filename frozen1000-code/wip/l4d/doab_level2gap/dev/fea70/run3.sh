#!/bin/bash
# 019fea70 g1 code3: connector 7-fraction edge pinch + mech_prims d5456995
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70
cd $D && LEVEL2GAP_ROOT=$D/root nice -n 5 ~/rss/robosimstudio/.venv/bin/python $D/code3/run_gap.py $S 1 --graph $D/graph --film $D/staged --record --repeats 1 > $D/g1g.log 2>&1
echo G1DONE >> $D/g1g.log
