#!/bin/bash
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
mkdir -p cfg1n_i
python3 -c "
import json
json.dump({'carried':{f'ring_{i}':f'case_{i}' for i in range(1,6)},'why':'fixer1n: each ring rides inside its closed latched case (final_state[0]); the case is the bag item'},open('cfg1n_i/egoinfinity__bec580c84f284541a2bdf99997ce1c5b.json','w'))
json.dump({'carried':{f'ring_{i}':f'case_{i}' for i in range(1,4)},'why':'fixer1n: each ring rides inside its snapped case (final_state[0]); the case is the bag item'},open('cfg1n_i/egoinfinity__f36866f85570478c99b916e5f4db2c24.json','w'))"
w; ./l1n.sh openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193 ref_doab/goal.json twin_l2 l2ref
w; ./l1n.sh openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 ref_doab/goal.json twin_l2 l2ref
w; PK=isaac_pack_1n4.py CFGD=cfg1n_i ./pg1n.sh i1 egoinfinity__bec580c84f284541a2bdf99997ce1c5b | grep PILOT
w; TW=twin_l2 PK=isaac_pack_1n4.py CFGD=cfg1n_i ./pg1n.sh i1 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
w; PK=isaac_pack_1n4.py CFGD=cfg1n_i ./pg1n.sh i1 egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 | grep PILOT
echo QI_DONE
