#!/bin/bash
# stage_pack.sh SID RUN [accept]: fixer1d - stage an a1 isaac_pack goal under fixes_staged/<sid>/ (goal only; scene = accepted film export)
cd ~/rss/fixes1x; s=$1; r=$2; B=gs://rss-frozen1000-sync/fixes_staged/$s
[ "$STAGE_INTO_EXISTING" = 1 ] || { gcloud storage ls $B/ >/dev/null 2>&1 && { echo "REFUSE $s: fixes_staged/$s exists; set STAGE_INTO_EXISTING=1 only when building on it"; exit 2; }; }
python3 - $s $r <<"PY"
import json,sys,hashlib,datetime,re
s,r=sys.argv[1:3]; d=f"{s}/{r}"
pr=json.load(open(f"{d}/pack_result.json")); log=open(f"{d}/l1_acc.log").read()
a=json.loads(re.search(r"DOAB_RESULT (\{.*\})",log).group(1))
md5=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
CK=a["checks"]; ok=a["pass"] and a["stable"] and not a.get("error")
v={"scene":s,"frozen_id":s,"agent":"fixer1ag","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
 "kind":"goal-only fix: a1 packed-bag goal draped in Isaac (isaac_pack.py); the scene is the ACCEPTED film export, unchanged",
 "scene_bundle":f"gs://rss-frozen1000-sync/film_reexport/out/{s}/isaac","scene_usda_md5":md5(f"{s}/acc_bundle/isaac/scene.usda"),
 "evaluator":{"level1_md5":md5("/home/test/rss/isaac_doab/level1.py")[:8],"doab_eval_md5":md5("/home/test/rss/isaac_doab/doab_eval.py")[:8]},
 "goal_md5":md5(f"{d}/goal.json"),"pack_run":r,"pack_level1_same_session":pr.get("level1"),
 "L1_after":{"pass":a["pass"],"stable":a["stable"],"checks":f"{sum(1 for c in CK if c[-1])}/{len(CK)}","failing":[c for c in a["checks"] if not c[-1]],"raw":a,
  "how":"standalone level1.py on the accepted film bundle with goal_used.json"},
 "level1":{"verdict_line":"GOAL VALID" if ok else "FAIL"},"verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1); print(s,v["verdict"],v["L1_after"]["checks"])
PY
grep -q "\"verdict\": \"PASS\"" $s/VERIFY.json || { echo "NOT PASS $s"; exit 1; }
gcloud storage cp -q $s/VERIFY.json $s/FIX.md $B/
gcloud storage cp -q $s/$r/goal.json $B/goal_used.json
gcloud storage cp -q $s/$r/pack_result.json $s/$r/*_points.npy $B/results/pack/
gcloud storage rsync -r -q $s/$r/level1_acc $B/results/level1
if [ "$3" = accept ]; then echo "ACCEPTED $(date -u +%F) fixer1ag: a1 isaac_pack goal, L1 GOAL VALID on the accepted film export" > $s/ACCEPTED; gcloud storage cp -q $s/ACCEPTED $B/ACCEPTED; echo "ACCEPTED $s"; fi
gcloud storage ls -r $B | head -30
