#!/bin/bash
# l2op 2026-11-14: 1ddaa s44: planner_lib 296e5ec8 (back-out escape before rise). g0 with hex-key primitive (mech_prims = sticky 2852c47f + hex_key_turn) + connector twist->hex fallback; planner_lib a2e6f8bf. s35: planner_lib 98f622bb, mech_prims 21138d59 (cam-out -> needs_tool). s41: planner_lib e47aefaa (no_path label + free_to diag).
S=egoinfinity__Video_1ddaa6de304d; F=$HOME/rss/doab_level2gap/dev/l2op_hex; K=${1:-0}
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
echo "START $(date -u +%T) mech_prims $(md5sum < $F/code/mech_prims.py | cut -c1-8) connector $(md5sum < $F/code/gap_connector.py | cut -c1-8)" > $F/logs/g$K.log
cd $F && PYTHONPATH=$HOME/rss/isaac_doab LEVEL2GAP_ROOT=$F/root LEVEL2GAP_HARNESS=$F/l2/level2.py ~/rss/robosimstudio/.venv/bin/python $F/code/run_gap.py $S $K --graph $F/graph --record --repeats 1 >> $F/logs/g$K.log 2>&1
echo "RUNDONE g$K rc=$? $(date -u +%T)" >> $F/logs/g$K.log
