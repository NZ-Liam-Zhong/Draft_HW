#!/bin/bash
s=$1; t=$2; shift 2
P=~/rss/prim_test; B=$(readlink -f $P/$s)
L2=${L2DIR:-$HOME/rss/isaac_doab/level2}
rm -rf $P/out/$t
cd $P
OMNI_KIT_ACCEPT_EULA=YES timeout 1500 ~/rss/isaac/bin/python $L2/level2.py --bundle $B/isaac --twin $B/twin \
  --doab-dir $HOME/rss/isaac_doab --routine $P/tests/${TEST_FILE:-$t}.py --out $P/out/$t --max-seconds 400 "$@" > $P/out/$t.log 2>&1
echo "done $t rc=$?" >> $P/out/$t.log
