#!/bin/bash
# fx.sh FID GOAL : full requal of E package ~/rss/fixes2/E/FID: start + level1 + summary + rest5 + requal (fixer2c)
F=$1; G=$(readlink -f $2); D=~/rss/fixes2/E/$F; S=$D/staged; L=~/rss/fixes2/$F
[ -e $L ] || ln -s $D $L
rm -rf $D/after $D/requal_rest5; mkdir -p $D/after
run(){ OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 1800 ~/rss/isaac/bin/python "$@"; }
A="--bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json"
run ~/rss/isaac_doab/measure_start.py $A --out $D/after/start > $D/after/start.log 2>&1
run ~/rss/isaac_doab/level1.py $A --goal $G --out $D/after/level1 > $D/after/level1.log 2>&1
python3 ~/rss/fixes/r3_verify.py $F $D/after/summary.json start=$D/after/start level1=$D/after/level1 > /dev/null 2>&1
run ~/rss/isaac_doab/measure_start.py $A --seconds 5 --out $D/requal_rest5 > $D/requal_rest5.log 2>&1
python3 - $D <<'P' >> ~/rss/fixes2/E/fx.log
import json,sys,hashlib
D=sys.argv[1]
try:
  s=json.load(open(D+"/after/summary.json")); st=s.get("start") or {}; l=s.get("level1") or {}
  r=json.load(open(D+"/requal_rest5/measure_start.json")); ov=json.load(open(D+"/staged/overlap_audit.json"))
  sha=hashlib.sha256(open(D+"/staged/scene.usda","rb").read()).hexdigest()
  print(D.split("__")[1][:8],"start agree",st.get("start_agreement"),"stable",st.get("stable"),"| L1",l.get("pass"),l.get("stable"),l.get("checks"),"fail",str(l.get("failing"))[:300],"| rest5",r.get("finite"),r.get("stable"),r.get("joint_breaks"),"| ov",ov.get("passed"),len(ov.get("overlaps") or []),ov.get("scene_sha256")==sha)
except Exception as e: print(D,"FXFAIL",e)
P
echo "FXDONE $F $(date -u +%H:%MZ)" >> ~/rss/fixes2/E/fx.log
