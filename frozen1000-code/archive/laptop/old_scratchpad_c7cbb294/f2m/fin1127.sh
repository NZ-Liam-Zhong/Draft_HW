#!/bin/bash
# fin1127.sh : wait for colfix on staged, then fixer5 mass patch LAST, then start + L1 x3 (sequential, one process)
D=~/rss/fixes2/E/eval_1__112768bda8b341c286ca377317c917bd; cd $D
while pgrep -f "colfix.py staged/scene.usda" >/dev/null; do sleep 10; done
grep -q pieces_after f2m/colfix.json || { echo COLFIX_FAILED; exit 1; }
cp -n staged/scene.usda staged/scene.usda.pre_f2m_mass
~/rss/isaac/bin/python ~/rss/fixes2/f2k/f5_mass.py staged/scene.usda 2>/dev/null | tail -1 > f2m/mass.json
MS=1 bash ~/rss/fixes2/f2k/l1b.sh staged f2m/goal_a.json f2m/l1_fin1
bash ~/rss/fixes2/f2k/l1b.sh staged f2m/goal_a.json f2m/l1_fin2
bash ~/rss/fixes2/f2k/l1b.sh staged f2m/goal_a.json f2m/l1_fin3
cat f2m/mass.json; python3 ~/rss/fixes2/f2k/rd.py f2m/l1_fin1 f2m/l1_fin2 f2m/l1_fin3
python3 -c "
import json;r=json.load(open('f2m/l1_fin1_start/measure_start.json'));print('START stable',r['stable'],'moved',r['bodies_moved_over_20mm_after_settle'],'worst',r['worst_motion_after_settle'][0],[(c['check']['pred_args'],c['pass']) for c in r['checks']])"
