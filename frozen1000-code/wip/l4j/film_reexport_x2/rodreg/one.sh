#!/bin/bash
# one.sh <sid> <live|cand>: export with --settle 0 (deterministic) on the live film pipe or the coil candidate
S=$1; W=$2; R=~/rss/film_reexport; O=$PWD/$S/$W; rm -rf $O; mkdir -p $O
P=$R/pipe; [ $W = cand ] && P=$HOME/rss/film_reexport_x2/pipe
cd ~/rss/robosimstudio
PYTHONPATH=$P:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1800 .venv/bin/python -m rss_isaac_export $R/src/$S/twin --out $O/isaac --settle 0 > $O/export.log 2>&1
echo "rc=$?" > $O/rc.txt
