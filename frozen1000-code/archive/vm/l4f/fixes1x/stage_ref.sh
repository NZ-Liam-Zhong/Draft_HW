#!/bin/bash
# stage_ref.sh SID [accept]: fixer1g - the scene REFERENCE goal (ref_doab/goal.json) already passes standalone L1 on the ACCEPTED film export (ref1g run); stage it
cd ~/rss/fixes1x; s=$1; B=gs://rss-frozen1000-sync/fixes_staged/$s
RUN=${REF_RUN:-ref1g}; BUN=${REF_BUNDLE:-acc_bundle}
[ "$STAGE_INTO_EXISTING" = 1 ] || { gcloud storage ls $B/ >/dev/null 2>&1 && { echo "REFUSE $s: fixes_staged/$s exists; set STAGE_INTO_EXISTING=1 only when building on it"; exit 2; }; }
python3 - $s $RUN $BUN <<"PY"
import json,sys,hashlib,datetime,re
s,run,bun=sys.argv[1:4]; log=open(f"{s}/{run}/l1.log").read()
a=json.loads(re.search(r"DOAB_RESULT (\{.*\})",log).group(1))
md5=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
CK=a["checks"]; ok=a["pass"] and a["stable"] and not a.get("error")
v={"scene":s,"frozen_id":s,"agent":"fixer1x","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
 "kind":"no change: the scene reference goal (from_gcp/doability_level1/<sid>/doability/goal.json) passes Level 1 on the ACCEPTED film re-export; scene and goal unchanged",
 "scene_bundle":f"gs://rss-frozen1000-sync/film_reexport/out/{s}/isaac","scene_usda_md5":md5(f"{s}/{bun}/isaac/scene.usda"),
 "evaluator":{"level1_md5":md5("/home/test/rss/isaac_doab/level1.py")[:8],"doab_eval_md5":md5("/home/test/rss/isaac_doab/doab_eval.py")[:8]},
 "goal_md5":md5(f"{s}/ref_doab/goal.json"),
 "L1_after":{"pass":a["pass"],"stable":a["stable"],"checks":f"{sum(1 for c in CK if c[-1])}/{len(CK)}","failing":[c for c in CK if not c[-1]],"raw":a,
  "how":"standalone level1.py on the accepted film bundle with goal_used.json (= reference goal)"},
 "level1":{"verdict_line":"GOAL VALID" if ok else "FAIL"},"verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1)
ck=v["L1_after"]["checks"]; um=v["scene_usda_md5"][:8]
open(f"{s}/FIX.md","w").write(f"{s}: no fix needed (fixer1x, 2026-11-13).\nThe reference goal passes Level 1 ({ck} checks, stable) on the ACCEPTED film re-export (out/{s}/isaac, scene.usda md5 {um}). The earlier failure was on the pre-film export. Scene and goal unchanged; goal_used.json = the reference goal.\n")
print(s,v["verdict"],v["L1_after"]["checks"])
PY
grep -q "\"verdict\": \"PASS\"" $s/VERIFY.json || { echo "NOT PASS $s"; exit 1; }
gcloud storage cp -q $s/VERIFY.json $s/FIX.md $B/
gcloud storage cp -q $s/ref_doab/goal.json $B/goal_used.json
gcloud storage rsync -r -q $s/$RUN/level1 $B/results/level1
if [ "$2" = accept ]; then echo "ACCEPTED $(date -u +%F) fixer1x: reference goal L1 GOAL VALID on the accepted film export" > $s/ACCEPTED; gcloud storage cp -q $s/ACCEPTED $B/ACCEPTED; echo "ACCEPTED $s"; fi
