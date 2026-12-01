cd ~/rss/fixes
S=egoinfinity__raw_6dd48be2ef98
python3 fixv.py stage $S
sed -i 's/release_pos_tol=0.006, hold=100.0))/release_pos_tol=0.02, hold=100.0))  # fix 2026-11-12: settling lips no longer re-arm and self-close the open seal (as raw_81aae)/' $S/staged/twin/scene.py
grep -c "release_pos_tol=0.02" $S/staged/twin/scene.py
python3 fixv.py run $S before > $S/before.out 2>&1
FIX_PYPATH=$HOME/rss/fixes/_exporter/stick_pkg python3 fixv.py run $S after --reexport > $S/after.out 2>&1
S2=egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d
python3 fixv.py stage $S2
python3 fixv.py run $S2 before > $S2/before.out 2>&1
FIX_PYPATH=$HOME/rss/fixes/_exporter/stick_pkg python3 fixv.py run $S2 after --reexport > $S2/after.out 2>&1
for s in $S $S2; do echo "== $s"; cat $s/before.out | cut -c1-300; cat $s/after.out | cut -c1-400; python3 -c "
import json
for w in ('before','after'):
  r=json.load(open('$s/'+w+'/start/measure_start.json'))
  for c in r['checks']:
    if c['check']['measure']=='mechanism_state': print(w,c['check']['args']['a'],c.get('t0'),c.get('agrees_with_holds_at_start'))
"; done
echo STICK2DONE
