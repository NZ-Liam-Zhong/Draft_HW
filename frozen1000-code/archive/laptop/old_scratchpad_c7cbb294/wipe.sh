set -e
S=openaoe__raw_019fd53f-e168-4f2d-988e-d864ce8af2c8_seg_1__t0201
cd ~/rss/fixes/$S
rm -rf staged; mkdir staged; cp -r shipped/twin staged/twin; cp -r shipped/isaac staged/isaac
python3 - <<'PY'
import json
p="staged/twin/task.json"; t=json.load(open(p)); n=0
for c in t["success"]["checks"]:
    if c["measure"]=="height" and c["args"].get("a")=="cleaning_wipe" and c["value"]==0.785:
        c["value"]=0.753; n+=1
assert n==1
t["notes"]+=" FIX 2026-11-12 (threshold tweak, coordinator-approved, as 019ff587): height(cleaning_wipe) >= 0.785 encoded the wipe still held in the hand; now >= 0.753, a resting height. Measured in Isaac: wipe resting in the housing 0.7564 (and 5 mm from its root), flat on the bare table at start 0.7506. Location is scored by the distance check."
json.dump(t,open(p,"w"),indent=2)
PY
cd ..; python3 fixv.py run $S before --goal ~/rss/fixes/$S/probe/goal_in2.json > $S/before.out 2>&1; python3 fixv.py run $S after --goal ~/rss/fixes/$S/probe/goal_in2.json > $S/after.out 2>&1; python3 fixv.py report $S | python3 -c "import json,sys;v=json.load(sys.stdin);print(v['verdict'],json.dumps(v['after'])[:400])"
