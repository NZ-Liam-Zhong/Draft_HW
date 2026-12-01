#!/bin/bash
cd ~/rss/film_reexport_x2/rodreg
for s in egoinfinity__1873b5fd929d47f2923727e2fd7c3625 egoinfinity__22c56e99e9e9406ca40b588d922a6b9c openaoe__raw_019fec67-113d-4fab-a7fd-7bd767947f38_seg_2 egoinfinity__GX011518_d9789c1899c9; do
  bash one.sh $s live & bash one.sh $s cand; wait
  python3 ~/rss/film_reexport/tools/usd_physdiff.py $s/live/isaac/scene.usda $s/cand/isaac/scene.usda > $s/diff.json 2> $s/diff.err
done; echo done > run.done
