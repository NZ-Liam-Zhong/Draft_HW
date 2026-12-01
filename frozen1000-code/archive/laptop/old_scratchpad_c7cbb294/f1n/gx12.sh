#!/bin/bash
# fixer1n: GX011112 rest-offset measurement: acc_goal with the 4 adhesion snaps NOT enabled (they read separate; pos_err = offset from mated at rest)
cd ~/rss/fixes1c; s=egoinfinity__GX011112_7a6367ded0f4
until grep -q REG1N_DONE reg1n.out 2>/dev/null; do sleep 20; done
mkdir -p $s/nosnap
python3 -c "
import json;g=json.load(open('$s/acc_goal/goal.json'));print('mech',g.get('mechanisms'))
g['mechanisms']={k:v for k,v in (g.get('mechanisms') or {}).items() if 'adhesion' not in k}
json.dump(g,open('$s/nosnap/goal.json','w'),indent=1)"
OMNI_KIT_ACCEPT_EULA=YES timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $PWD/$s/acc_bundle/isaac --twin $PWD/$s/twin --goal $PWD/$s/nosnap/goal.json --out $PWD/$s/nosnap/level1 > $s/nosnap/l1.log 2>&1
python3 -c "
import json;d=json.load(open('$s/nosnap/level1/level1_result.json'))
for c in d['checks']:
  if c['check']['measure']=='mechanism_state': print('NOSNAP',c['check']['args']['a'],c['value'],c.get('detail'))
print('NOSNAP stable',d['stable'],'jb',d.get('joint_breaks'))"
echo GX12_DONE
