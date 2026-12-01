#!/bin/bash
# fx7c: rx_rep.sh SID.. -- 2 more L1 runs on cmp/<sid>/restx (l1r_1, l1r_2) for no-change-set scenes that dropped
F=~/rss/fixes/f7c; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 DOAB_POSE_MAP_TIMEOUT_S=600
for S in "$@"; do C=$F/cmp/$S; O=$C/restx
  ( eval export $(cat $C/env_used.txt)
  for L in l1r_1 l1r_2; do [ -f $O/$L/level1_result.json ] || timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O/$L > $O/$L.log 2>&1; done )
  echo "RXREP $S"; done
