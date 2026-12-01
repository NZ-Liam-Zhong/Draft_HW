#!/bin/bash
# runev.sh SID GOAL TAG EVDIR : level1 + measure_start with an evaluator copy, twin = src/twin (fixer6)
S=$1; G=$(readlink -f $2); D=~/rss/fixes6/$S; E=$(readlink -f $4); cd $D || exit 1; T=$D/$3; mkdir -p $T
TW=$D/staged_twin; [ -d $TW ] || TW=$D/src/twin
run(){ OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1800 ~/rss/isaac/bin/python "$@"; }
run $E/level1.py --bundle $D/src/isaac --twin $TW --goal $G --out $T/level1 > $T/l1.log 2>&1
run $E/measure_start.py --bundle $D/src/isaac --twin $TW --out $T/start > $T/start.log 2>&1
python3 ~/rss/fixes6/sum6.py $T
