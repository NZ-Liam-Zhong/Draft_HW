#!/bin/bash
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
S=openaoe__raw_019fe1f5-9ff8-4437-81b2-3a3592e656a1_seg_1__t0152
mkdir -p cfg1n_c2 cfg1n_c3
python3 -c "import json;c=json.load(open('cfg1n/$S.json'));c['clear_m']=0.0045;json.dump(c,open('cfg1n_c2/$S.json','w'));c['drape_s']=2.5;json.dump(c,open('cfg1n_c3/$S.json','w'))"
w; PK=isaac_pack_1n3.py CFGD=cfg1n_c2 ./pg1n.sh c2 $S | grep PILOT
w; PK=isaac_pack_1n3.py CFGD=cfg1n_c3 ./pg1n.sh c3 $S | grep PILOT
echo QF_DONE
