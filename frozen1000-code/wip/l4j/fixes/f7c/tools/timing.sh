#!/bin/bash
# fx7c: timing.sh SID... -- clean timing on idle VM, strictly sequential: isaac_check wall + L1 sim_wall_s, old_px vs newx.
F=~/rss/fixes/f7c
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 DOAB_POSE_MAP_TIMEOUT_S=600
for S in "$@"; do C=$F/cmp/$S
  ( eval export $(cat $C/env_used.txt)
  for V in old_px newx; do P=pipe_old; [ $V = newx ] && P=pipe_new; O=$C/time/$V; rm -rf $O; mkdir -p $O
    cp -r $C/$V/isaac $O/isaac; rm -f $O/isaac/isaac_check.json
    L0=$(cut -d' ' -f1 /proc/loadavg); t0=$(date +%s.%N)
    timeout 1200 ~/rss/isaac/bin/python $F/$P/rss_isaac_export/isaac_check.py $O/isaac --gpu 0 > $O/check.log 2>&1
    t1=$(date +%s.%N)
    timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O/l1 > $O/l1.log 2>&1
    t2=$(date +%s.%N)
    SW=$(grep -o '"sim_wall_s": [0-9.]*' $O/l1/level1_result.json | head -1 | cut -d' ' -f2)
    echo "TIME $S $V load0 $L0 check_wall $(echo "$t1-$t0"|bc) l1_wall $(echo "$t2-$t1"|bc) sim_wall_s $SW"
  done )
done
echo TIME_DONE
