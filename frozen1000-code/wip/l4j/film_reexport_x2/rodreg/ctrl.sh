#!/bin/bash
cd ~/rss/film_reexport_x2/rodreg
while [ ! -f run.done ]; do sleep 30; done
S=egoinfinity__1873b5fd929d47f2923727e2fd7c3625
mv $S/live $S/live_orig; bash one.sh $S live; mv $S/live $S/live2; mv $S/live_orig $S/live; 
python3 ~/rss/film_reexport/tools/usd_physdiff.py $S/live1/isaac/scene.usda $S/live2/isaac/scene.usda > $S/diff_ctrl.json 2>&1; echo done > ctrl.done
