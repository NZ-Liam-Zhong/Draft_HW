#!/bin/bash
# fixer1n queue C on l4h (one Isaac job at a time; waits for 1-min load < 30)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
w; PK=isaac_pack_1n3.py CFGD=cfg1n ./pg1n.sh c1 openaoe__raw_019fe1f5-9ff8-4437-81b2-3a3592e656a1_seg_1__t0152 | grep PILOT
w; PK=isaac_pack_1n3.py CFGD=cfg1n ./pg1n.sh c1 egoinfinity__8c34603b0a7b428e915b277e776fe2e4 | grep PILOT
w; ./l1n.sh openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275 ref_doab/goal.json twin_l2 l2ref
w; TW=twin_l2 PK=isaac_pack_1n3.py CFGD=cfg1n ./pg1n.sh c1 openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2 | grep PILOT
echo QC_DONE
