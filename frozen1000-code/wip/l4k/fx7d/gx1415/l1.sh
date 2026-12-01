#!/bin/bash
# l1.sh V... : live level1 (isaac_doab 38e81019) on exp/<V> with the shipped twin (twin_roll for dev_roll)
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
for v in "$@"; do T=/home/test/rss/fx7d/gx1415/src/twin; [ "${v#dev_roll}" != "$v" ] && T=/home/test/rss/fx7d/gx1415/twin_roll
  until grep -q "^rc=" /home/test/rss/fx7d/gx1415/exp/$v.log 2>/dev/null; do sleep 15; done
  mkdir -p /home/test/rss/fx7d/gx1415/l1/$v; timeout 3600 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle /home/test/rss/fx7d/gx1415/exp/$v --twin $T --goal /home/test/rss/fx7d/census/goal/egoinfinity__GX011415_6e6b451c4f07/doability/goal.json --out /home/test/rss/fx7d/gx1415/l1/$v > /home/test/rss/fx7d/gx1415/l1/$v.log 2>&1; echo "rc=$?" >> /home/test/rss/fx7d/gx1415/l1/$v.log
done
