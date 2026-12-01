#!/bin/bash
# run_l1.sh: level1 (live ~/rss/isaac_doab/level1.py, md5 38e81019...) on every scenes/<sid>/<bundle> listed in jobs.txt ("<sid> <bundle>").
# Writes only under this dir. Prints "<sid> <bundle> rc=N" per run and L1DONE at the end.
cd "$(dirname "$0")"; D=$PWD
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
L1=$HOME/rss/isaac_doab/level1.py
m=$(md5sum $L1 | cut -c1-8); [ "$m" = 38e81019 ] || { echo "STOP: level1.py md5 $m != 38e81019"; exit 2; }
while read sid b; do [ -z "$sid" ] && continue
  S=$D/scenes/$sid
  mkdir -p $D/out/$sid; timeout 3600 $HOME/rss/isaac/bin/python $L1 --bundle $S/$b --twin $S/twin --goal $S/goal.json --out $D/out/$sid/l1_$b > $D/out/$sid/l1_$b.log 2>&1
  rc=$?; [ -s $D/out/$sid/l1_$b/level1_result.json ] && r=result || r=noresult; echo "$sid $b rc=$rc $r"
done < jobs.txt
echo L1DONE
