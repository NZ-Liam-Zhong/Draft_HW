#!/bin/bash
# 019fea70 g1 with code2 (connector 9a492907 + mech_prims free-edge slide), staged film bundle
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70
cd $D && LEVEL2GAP_ROOT=$D/root ~/rss/robosimstudio/.venv/bin/python $D/code2/run_gap.py $S 1 --graph $D/graph --film $D/staged --record --repeats 1 > $D/g1e.log 2>&1
echo G1DONE >> $D/g1e.log
