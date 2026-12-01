#!/bin/bash
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
mkdir -p cfg1n_g
S=egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8
python3 -c "
import json
g={f'pouch_{i}':{'cols':5,'rows':3,'layers':2} for i in range(1,6)}
json.dump({'standing':True,'grid':g,'why':'fixer1n standing-pouch drape (approved tooling); layout tweak: 20 ties per pouch in a 5x3x2 grid (they overran the interior by 6 mm)'},open('cfg1n_g/$S.json','w'))
json.dump({'standing':True,'grid':{'packing_pouch':{'cols':3,'rows':2,'layers':2}},'why':'fixer1n standing-pouch drape; layout: charms and chains gridded into the pouch (the goal items were 1.35 m off the pouch along its normal)'},open('cfg1n_g/egoinfinity__raw_81aae0002258.json','w'))"
w; PK=isaac_pack_1n3.py CFGD=cfg1n_g ./pg1n.sh g1 egoinfinity__raw_81aae0002258 | grep PILOT
w; PK=isaac_pack_1n3.py CFGD=cfg1n_g ./pg1n.sh g1 $S | grep PILOT
echo QG_DONE
