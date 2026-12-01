#!/bin/bash
# stage1n.sh SID GOALJSON L1DIR TWINDIR [accept]   (fixer1n, l4h fixes1g; paths relative to SID)
#  GOALJSON = the goal L1DIR was run with; L1DIR = standalone level1.py output dir (contains level1/ and l1.log) on SID/acc_bundle/isaac;
#  TWINDIR = twin (unchanged) or twin_l2 etc. (shipped as staged_twin/ + DIFF.patch). FIX.md must exist at SID/FIX.md.
#  BUNDLE_URL env overrides the scene bundle URL (default film_reexport/out/SID/isaac).
cd ~/rss/fixes1g; s=$1; g=$2; l=$3; tw=$4; B=gs://rss-frozen1000-sync/fixes_staged/$s
[ -f $s/FIX.md ] || { echo "NO FIX.md $s"; exit 3; }
[ "$STAGE_INTO_EXISTING" = 1 ] || { gcloud storage ls $B/ >/dev/null 2>&1 && { echo "REFUSE $s: fixes_staged/$s exists; set STAGE_INTO_EXISTING=1 only when building on it"; exit 2; }; }
BU=${BUNDLE_URL:-gs://rss-frozen1000-sync/film_reexport/out/$s/isaac}
python3 - $s $g $l $tw "$BU" <<"PY"
import json,sys,hashlib,datetime,re,os
s,g,l,tw,bu=sys.argv[1:6]
log=open(f"{s}/{l}/l1.log").read()
a=json.loads(re.search(r"DOAB_RESULT (\{.*\})",log).group(1))
md5=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
CK=a["checks"]; ok=a["pass"] and a["stable"] and not a.get("error")
pr=f"{s}/{os.path.dirname(g)}/pack_result.json"
v={"scene":s,"frozen_id":s,"agent":"fixer1n (work by fixer1c/1d/1f/1g/1i/1k/1l/1n)","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
 "kind":("goal fix (isaac_pack goal draped in Isaac)" if os.path.exists(pr) else "goal = reference goal")+("; twin task.json change ("+tw+")" if tw!="twin" else "")+"; scene = the ACCEPTED film export, unchanged",
 "scene_bundle":bu,"scene_usda_md5":md5(f"{s}/acc_bundle/isaac/scene.usda"),
 "evaluator":{"level1_md5":md5("/home/test/rss/isaac_doab/level1.py")[:8],"doab_eval_md5":md5("/home/test/rss/isaac_doab/doab_eval.py")[:8]},
 "goal_md5":md5(f"{s}/{g}"),"goal":g,"twin":tw,"pack_level1_same_session":(json.load(open(pr)).get("level1") if os.path.exists(pr) else None),
 "L1_after":{"pass":a["pass"],"stable":a["stable"],"checks":f"{sum(1 for c in CK if c[-1])}/{len(CK)}","failing":[c for c in CK if not c[-1]],"raw":a,
  "how":"standalone level1.py on the accepted film bundle with goal_used.json"+(" and staged_twin" if tw!="twin" else "")},
 "level1":{"verdict_line":"GOAL VALID" if ok else "FAIL"},"verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1); print(s,v["verdict"],v["L1_after"]["checks"])
PY
grep -q "\"verdict\": \"PASS\"" $s/VERIFY.json || { echo "NOT PASS $s"; exit 1; }
gd=$(dirname $s/$g)
gcloud storage cp -q $s/VERIFY.json $s/FIX.md $B/
gcloud storage cp -q $s/$g $B/goal_used.json
ls $gd/*_points.npy >/dev/null 2>&1 && gcloud storage cp -q $gd/*_points.npy $B/
[ -f $gd/pack_result.json ] && gcloud storage cp -q $gd/pack_result.json $B/results/pack/
gcloud storage rsync -r -q $s/$l/level1 $B/results/level1
if [ "$tw" != twin ]; then
  (cd $s; diff -u twin/task.json $tw/task.json > DIFF.patch; diff -u twin/scene.py $tw/scene.py >> DIFF.patch); gcloud storage cp -q $s/DIFF.patch $B/
  gcloud storage cp -q $s/$tw/task.json $s/$tw/scene.py $B/staged_twin/
fi
if [ "$5" = accept ]; then echo "ACCEPTED $(date -u +%F) fixer1n: L1 GOAL VALID on the accepted film export (standalone)" > $s/ACCEPTED; gcloud storage cp -q $s/ACCEPTED $B/ACCEPTED; echo "ACCEPTED $s"; fi
gcloud storage ls -r $B | head -30
