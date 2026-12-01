set -e
cd ~/rss/fixes/egoinfinity__ea83fcee31924b9f9243ecc0caecd256
diff -q shipped/twin/task.json staged/twin/task.json && echo "staged task == shipped"
python3 - <<'PY'
import json
p="staged/twin/task.json"; t=json.load(open(p))
n=0
for c in t["success"]["checks"]:
    if c["measure"]=="distance" and c["args"].get("a")=="clear_shell_1" and c["args"].get("b")=="prepaired_03_02_rim":
        c["args"]["b"]="working_case_rim"; n+=1
assert n==1
t["notes"]+=" FIX 2026-11-12 (task tweak, coordinator-approved): clear_shell_1 is now measured to working_case_rim (the rim it is stacked on) instead of prepaired_03_02_rim. The stack pitch is 11.5 mm per level, so the shell, two levels above 03_02, sat about 23 mm from it and could never be within 0.02 together with the working case. Threshold 0.02 unchanged; together the two checks still require working case on 03_02 and shell on the working case."
json.dump(t,open(p,"w"),indent=2)
PY
diff -u shipped/twin/task.json staged/twin/task.json | grep "^[-+]" | cut -c1-120
mkdir -p after; cd ..; python3 fixv.py run egoinfinity__ea83fcee31924b9f9243ecc0caecd256 after > egoinfinity__ea83fcee31924b9f9243ecc0caecd256/after.out 2>&1; cat egoinfinity__ea83fcee31924b9f9243ecc0caecd256/after.out
