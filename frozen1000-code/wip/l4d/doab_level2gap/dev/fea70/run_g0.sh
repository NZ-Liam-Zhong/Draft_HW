#!/bin/bash
# fea70 g0 (distance <= 0.18) on the staged bundle with the staged deploy code (stage4: mech_prims a13cf3fe + gap_connector 9f19ad81)
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70
cd $D && LEVEL2GAP_ROOT=$D/root_g0 ~/rss/robosimstudio/.venv/bin/python ~/rss/doab_level2gap/dev/stage4/code/run_gap.py $S 0 --graph $D/graph --film $D/staged --record --repeats 1 > $D/g0.log 2>&1
echo G0DONE >> $D/g0.log
