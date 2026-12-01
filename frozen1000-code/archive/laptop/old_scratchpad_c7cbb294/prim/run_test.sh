#!/bin/bash
# run_test.sh SLOT SCENE TEST [extra level2 args] -> ~/rss/prim_test/out/<TEST>; uses private slots 4/5 (cores 16-23)
slot=$1; s=$2; t=$3; shift 3
cd ~/rss/prim_test/$s
rm -rf ../out/$t
exec 9>/tmp/isaac_slot_$slot
flock 9
OMNI_KIT_ACCEPT_EULA=YES DOAB_SLOT_HELD=1 timeout 1500 taskset -c $((slot*4))-$((slot*4+3)) ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle isaac --twin twin \
  --routine ../tests/$t.py --out ../out/$t --max-seconds 400 "$@" > ../out/$t.log 2>&1
echo "done $t rc=$?" >> ../out/$t.log
