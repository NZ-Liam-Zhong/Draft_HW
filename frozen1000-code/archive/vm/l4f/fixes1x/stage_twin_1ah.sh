#!/bin/bash
# stage_twin.sh SID NEWTWIN GOALDIR RUNDIR KIND FIXMD [accept]: fixer1i - stage a twin task/scene change + goal under fixes_staged/<sid>/
#   NEWTWIN: the modified twin dir (only task.json/scene.py are shipped); baseline = SID/twin (the to_gcp twin)
#   GOALDIR: dir holding goal.json (+ any *_points.npy); RUNDIR: dir with l1.log and level1/ (standalone L1 on the accepted bundle)
#   FIXMD: path of a prepared FIX.md. Refuses an existing staged dir unless STAGE_INTO_EXISTING=1 (then builds on it).
cd ~/rss/fixes1x; s=$1; nt=$2; gd=$3; rd=$4; kind=$5; fm=$6; B=gs://rss-frozen1000-sync/fixes_staged/$s
[ "$STAGE_INTO_EXISTING" = 1 ] || { gcloud storage ls $B/ >/dev/null 2>&1 && { echo "REFUSE $s: fixes_staged/$s exists"; exit 2; }; }
(cd $s && for f in task.json scene.py; do diff -u --label a/twin/$f --label b/twin/$f twin/$f ${nt#$s/}/$f; done) > $s/DIFF.patch
python3 - "$s" "$nt" "$gd" "$rd" "$kind" <<"PY"
import json,sys,hashlib,datetime,re
s,nt,gd,rd,kind=sys.argv[1:6]
a=json.loads(re.search(r"DOAB_RESULT (\{.*\})",open(f"{rd}/l1.log").read()).group(1))
md5=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest(); sha=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest()
CK=a["checks"]; ok=a["pass"] and a["stable"] and not a.get("error")
v={"scene":s,"frozen_id":s,"agent":"fixer1ah","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),"kind":kind,
 "scene_bundle":f"gs://rss-frozen1000-sync/film_reexport/out/{s}/isaac","scene_usda_md5":md5(f"{s}/acc_bundle/isaac/scene.usda"),
 "twin_baseline":{"task_json_sha256":sha(f"{s}/twin/task.json"),"scene_py_sha256":sha(f"{s}/twin/scene.py")},
 "twin_staged":{"task_json_sha256":sha(f"{nt}/task.json"),"scene_py_sha256":sha(f"{nt}/scene.py")},
 "evaluator":{"level1_md5":md5("/home/test/rss/isaac_doab/level1.py")[:8],"doab_eval_md5":md5("/home/test/rss/isaac_doab/doab_eval.py")[:8]},
 "goal_md5":md5(f"{gd}/goal.json"),
 "L1_after":{"pass":a["pass"],"stable":a["stable"],"checks":f"{sum(1 for c in CK if c[-1])}/{len(CK)}","failing":[c for c in CK if not c[-1]],"raw":a,
  "how":"standalone level1.py on the accepted film bundle, staged_twin as --twin, goal_used.json"},
 "level1":{"verdict_line":"GOAL VALID" if ok else "FAIL"},"verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1); print(s,v["verdict"],v["L1_after"]["checks"])
PY
grep -q "\"verdict\": \"PASS\"" $s/VERIFY.json || { echo "NOT PASS $s"; exit 1; }
cp $fm $s/FIX.md
gcloud storage cp -q $s/VERIFY.json $s/FIX.md $s/DIFF.patch $B/
gcloud storage cp -q $gd/goal.json $B/goal_used.json
ls $gd/*_points.npy >/dev/null 2>&1 && gcloud storage cp -q $gd/*_points.npy $B/
gcloud storage cp -q $nt/task.json $nt/scene.py $B/staged_twin/
gcloud storage rsync -r -q $rd/level1 $B/results/level1
if [ "$7" = accept ]; then echo "ACCEPTED $(date -u +%F) fixer1ah: $kind; L1 GOAL VALID on the accepted film export" > $s/ACCEPTED; gcloud storage cp -q $s/ACCEPTED $B/ACCEPTED; echo "ACCEPTED $s"; fi
gcloud storage ls -r $B | grep -v results/ | head -20
