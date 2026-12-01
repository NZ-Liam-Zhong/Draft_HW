#!/bin/bash
# l2op: regression of planner_lib 8f9b74ac on a fleet strict two-gripper pass (0def6b123f6c g5). Arg: scene group.
S=${1:-egoinfinity__Video_0def6b123f6c}; K=${2:-5}; F=$HOME/rss/doab_level2gap/dev/l2op_rim
mkdir -p $F/reg_root; [ -d $F/reg_root/${S}__g$K ] || cp -r $HOME/rss/doab_level2gap/${S}__g$K $F/reg_root/
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
L=$F/logs/reg_${S#egoinfinity__}_g$K.log; echo "START $(date -u +%T)" > $L
cd $F && PYTHONPATH=$HOME/rss/isaac_doab LEVEL2GAP_ROOT=$F/reg_root LEVEL2GAP_HARNESS=$F/l2/level2.py ~/rss/robosimstudio/.venv/bin/python $F/code/run_gap.py $S $K --graph $HOME/rss/doab_level2gap/$S/graph --record --repeats 1 >> $L 2>&1
echo "RUNDONE g$K rc=$? $(date -u +%T)" >> $L
