#!/bin/bash
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70
cd $D && LEVEL2GAP_ROOT=$D/root ~/rss/robosimstudio/.venv/bin/python ~/rss/doab_level2gap/dev/gapgrasp/run_gap.py $S 1 --graph $D/graph --film $D/staged --record --repeats 1 > $D/g1d.log 2>&1
