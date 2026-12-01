#!/bin/bash
D=/home/rss/rss/dev/latch
[ -z "$SKIP_PRE" ] && $D/run.sh $D/tests/make_scenes.py $D/orig $D/scenes
ISAAC_ARGS="--at 0,0.007,0.0028" bash $D/tests/lane.sh egoinfinity__2e22c742133f4828a66e53838d0c9179 printer_power 0 at=0,0.007,0.0028 > $D/out/laneA.log 2>&1 &
bash $D/tests/lane.sh egoinfinity__Video_19ca7eaac0d2 printer_sleep 1 > $D/out/laneB.log 2>&1 &
ISAAC_ARGS="--key2 sleep_key" bash $D/tests/lane.sh egoinfinity__9b910aa3bfdd482faac19d53429aa36a printer_state 2 key2=sleep_key > $D/out/laneC.log 2>&1 &
wait
echo ALLDONE
