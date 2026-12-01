#!/bin/bash
# Wait (<=4 h) for live core/mechanisms.py == 77b6aeb3, then: twin press record (MuJoCo, live lib) + level1 on tri1's staged bundle/twin/goal.
D=$HOME/rss/fx7d/gx1519/live; G=$HOME/rss/fx7d/gx1519; LIB=$HOME/rss/robosimstudio/robosimstudio/core/mechanisms.py
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
for i in $(seq 1 240); do [ "$(md5sum $LIB | cut -c1-8)" = 77b6aeb3 ] && break; sleep 60; done
m=$(md5sum $LIB | cut -c1-8); echo "lib $m $(date -u +%H:%MZ)"; [ "$m" = 77b6aeb3 ] || { echo NOTDEPLOYED; exit 3; }
md5sum $LIB $HOME/rss/isaac_doab/*.py > $D/toolkit_md5.txt
T=$HOME/rss/robosimstudio; [ -f $T/tests/test_stamp_latch_cpu.py ] || { T=$D/testonly; mkdir -p $T/tests; cp $G/pkg/test_stamp_latch_cpu.py $T/tests/; }
(cd $G/l1/staged_twin && timeout 1200 $HOME/rss/robosimstudio/.venv/bin/python $G/press_twin.py $G/l1/staged_twin/scene.py $T) > $D/press_twin.txt 2>$D/press_twin.err; echo "press rc=$?"
timeout 3600 $HOME/rss/isaac/bin/python $HOME/rss/isaac_doab/level1.py --bundle $G/l1/staged_isaac --twin $G/l1/staged_twin --goal $G/tri1/goal_used.json --out $D/level1 > $D/level1.log 2>&1; echo "l1 rc=$?"
echo RUNDONE
