#!/bin/bash
# fx7c: pack_var.sh LABEL 'SPECJSON'  -- 0ebed0ea fine1 bundle variant -> 1ad packer (f2 cfg) -> gate + L1. Dev only.
cd ~/rss/fixes/f7c/ws; S=eval_2__0ebed0ea016d4819a9b14222c9d2e3db; L=$1; SPEC=$2
B=$PWD/var/$L/isaac; mkdir -p var/$L
~/rss/isaac/bin/python ~/rss/fixes/f7c/tools/vary.py $PWD/$S/f1aj/fine1/isaac $B "$SPEC" > var/$L/vary.log 2>&1 || { echo "VARYFAIL $L"; exit 1; }
env OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python isaac_pack_1ad.py --bundle $B --twin $PWD/$S/twin_fine --goal $PWD/$S/ref_doab/goal.json --out $PWD/var/$L/pack --doab ${DOAB:-$HOME/rss/isaac_doab} --l1-even-if-gate-fails --cfg cfg1aj/$S.f2.json > var/$L/pack.log 2>&1
python3 - var/$L <<'P'
import json,ast,sys
d=json.load(open(sys.argv[1]+"/pack/pack_result.json")); g=d["gate"]; g=ast.literal_eval(g) if isinstance(g,str) else g
try:
    r=json.load(open(sys.argv[1]+"/pack/level1/level1_result.json")); l1=(r.get("pass"), r.get("stable"), r.get("deformable_goal_interpenetration"))
except Exception as e: l1=str(e)
print("RESULT", sys.argv[1], "gate", g.get("pass"), g.get("film_points_inside_items"), "L1", l1)
P
