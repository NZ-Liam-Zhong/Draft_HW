#!/bin/bash
# 019fea70 g1 run 5: fleet level2gap + mech_prims a13cf3fe + gap_connector 9a492907 (rest-topology edge pinch), staged film
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; F=~/rss/doab_level2gap/dev/fea70b; K=${1:-1}
cd $F && LEVEL2GAP_ROOT=$F/root ~/rss/robosimstudio/.venv/bin/python $F/code/run_gap.py $S $K --graph $F/graph --film $F/staged --record --repeats 1 > $F/g$K.log 2>&1
echo "RUNDONE g$K" >> $F/g$K.log
