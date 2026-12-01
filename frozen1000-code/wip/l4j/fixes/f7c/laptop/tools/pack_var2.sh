#!/bin/bash
# fx7c: pack_var2.sh SID BUNDLEDIR TWINDIR CFGTAG LABEL 'SPEC' [PACKER]  -- bundle variant -> packer -> gate + L1. Dev only.
cd ~/rss/fixes/f7c/ws; S=$1; BD=$2; TW=$3; CT=$4; L=$5; SPEC=$6; P=${7:-isaac_pack_new.py}
O=$PWD/var2/$S/$L; B=$O/isaac; mkdir -p $O
~/rss/isaac/bin/python ~/rss/fixes/f7c/tools/vary.py $PWD/$S/$BD/isaac $B "$SPEC" > $O/vary.log 2>&1 || { echo "VARYFAIL $S $L"; exit 1; }
CF=""; [ -f cfg1aj/$S.$CT.json ] && CF="--cfg cfg1aj/$S.$CT.json"
env OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python $P --bundle $B --twin $PWD/$S/$TW --goal $PWD/$S/ref_doab/goal.json --out $O/pack --doab ${DOAB:-$HOME/rss/isaac_doab} --l1-even-if-gate-fails $CF > $O/pack.log 2>&1
python3 - $O $S $L <<'P'
import json,ast,sys
try:
    d=json.load(open(sys.argv[1]+"/pack/pack_result.json")); g=d["gate"]; g=ast.literal_eval(g) if isinstance(g,str) else g
except Exception as e: print("RESULT", sys.argv[2][:24], sys.argv[3], "NOPACK", e); sys.exit()
try:
    r=json.load(open(sys.argv[1]+"/pack/level1/level1_result.json"))
    fails=[(c["check"]["measure"], c["check"]["args"], c.get("value"), c.get("detail",{}).get("film_points_inside_item")) for c in r["checks"] if not c.get("pass")]
    l1=dict(passed=r.get("pass"), checks=r.get("checks_pass"), stable=r.get("stable"), breaks=r.get("joint_breaks"), pen=r.get("deformable_goal_interpenetration"), worst=r.get("worst_motion_after_settle"), fails=fails)
except Exception as e: l1=str(e)
print("RESULT", sys.argv[2][:24], sys.argv[3], "gate", g.get("pass"), g.get("film_points_inside_items"), "L1", json.dumps(l1, default=str)[:900])
P
