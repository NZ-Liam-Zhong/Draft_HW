#!/bin/bash
# fixer1ap: stage1ap.sh SID GOALDIR L1PREFIX "kind" OLDGOAL [accept]
#   GOALDIR has goal.json (+ *.npy it references); runs SID/<L1PREFIX>{,2,3}/level1_result.json must all be pass+stable, no joint breaks.
#   SID/FIX.md and SID/FLOOR.json (film floor check, ok=true) must exist. OLDGOAL = the goal being replaced (for DIFF.patch).
#   An existing fixes_staged/<sid>/ top level is copied to _superseded_fixer1ap_<ts>/ first (results/ left in place, replaced below).
cd ~/rss/fixes1ap; s=$1; gd=$2; lp=$3; kind=$4; og=$5; B=gs://rss-frozen1000-sync/fixes_staged/$s
[ -f $s/FIX.md ] || { echo "no FIX.md"; exit 1; }
python3 -c "import json,sys; sys.exit(0 if json.load(open('$s/FLOOR.json'))['ok'] else 1)" || { echo "FLOOR check missing or failed"; exit 1; }
TW=${STAGED_TWIN:-}
python3 - $s $gd $lp "$kind" "$TW" <<"PY" || exit 1
import json,sys,hashlib,datetime
s,gd,lp,kind,tw=sys.argv[1:6]; md5=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
runs=[]; ok=True
for k in ["","2","3"]:
    r=json.load(open(f"{s}/{lp}{k}/level1_result.json"))
    CK=r["checks"]; good=r["pass"] and r["stable"] and r["checks_pass"] and not r.get("error") and not r["joint_breaks"]
    ok&=good
    runs.append({"dir":f"{lp}{k}","pass":r["pass"],"stable":r["stable"],"checks":"%d/%d"%(sum(1 for c in CK if c["pass"]),len(CK)),
      "failing":[[c["check"]["measure"],c["check"]["args"],c["value"]] for c in CK if not c["pass"]],"joint_breaks":r["joint_breaks"],
      "moved_over_20mm":r["bodies_moved_over_20mm_after_settle"],"worst_motion":r["worst_motion_after_settle"][:3],
      "deformable_goal_ok":r.get("deformable_goal_ok"),"unmeasurable":r.get("unmeasurable"),
      "needs_level2_history":r.get("needs_level2_history"),"history_deferred_checks":r.get("history_deferred_checks")})
v={"scene":s,"frozen_id":s,"agent":"fixer1ap","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),"kind":kind,
 "scene_bundle":f"gs://rss-frozen1000-sync/film_reexport/out/{s}/isaac (ACCEPTED film re-export, unchanged)",
 "scene_usda_md5":md5(f"{s}/acc_bundle/isaac/scene.usda"),
 "twin_scene_py_md5":md5(f"{s}/twin/scene.py"),"twin_task_json_md5":md5(f"{s}/twin/task.json"),
 "evaluator":{"release":"O","level1_md5":md5("/home/test/rss/isaac_doab/level1.py")[:8],"doab_eval_md5":md5("/home/test/rss/isaac_doab/doab_eval.py")[:8]},
 "packer_md5":md5("/home/test/rss/fixes1ap/isaac_pack.py")[:8],
 **({"twin_staged":{"dir":"staged_twin/","task_json_md5":md5(f"{s}/{tw}/task.json"),"scene_py_md5":md5(f"{s}/{tw}/scene.py"),
   "note":"L1 runs used --twin staged_twin (task.json changed; scene.py identical to the film src twin)"}} if tw else {}),
 "goal_md5":md5(f"{gd}/goal.json"),"film_floor":json.load(open(f"{s}/FLOOR.json")),"L1_runs":runs,"L1_after":runs[0],
 "level1":{"verdict_line":"GOAL VALID" if ok else "FAIL","how":"standalone level1.py x3 on the film out/ bundle with goal_used.json"},
 "verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1); print(s,v["verdict"],v["scene_usda_md5"][:8],[r["checks"] for r in runs])
sys.exit(0 if ok else 1)
PY
diff -u --label a/goal_used.json --label b/goal_used.json <(python3 -m json.tool --sort-keys $og) <(python3 -m json.tool --sort-keys $gd/goal.json) > $s/DIFF.patch
[ -n "$TW" ] && { diff -u --label a/twin/task.json --label b/twin/task.json $s/twin/task.json $s/$TW/task.json; diff -u --label a/twin/scene.py --label b/twin/scene.py $s/twin/scene.py $s/$TW/scene.py; } >> $s/DIFF.patch
[ -s $s/DIFF.patch ] || echo "# goal_used.json unchanged (goal re-validated on the new film bundle; scene_usda_md5 updated in VERIFY.json)" > $s/DIFF.patch
TS=$(date -u +%Y%m%dT%H%MZ)
if gcloud storage ls $B/ >/dev/null 2>&1; then
  for f in $(gcloud storage ls $B/ | grep -v '/$'); do gcloud storage cp -q $f $B/_superseded_fixer1ap_$TS/; done
  gcloud storage ls $B/results/ >/dev/null 2>&1 && gcloud storage cp -q -r $B/results $B/_superseded_fixer1ap_$TS/
  gcloud storage rm -q $B/ACCEPTED 2>/dev/null
  gcloud storage rm -q -r $B/results 2>/dev/null
fi
gcloud storage cp -q $s/VERIFY.json $s/FIX.md $s/DIFF.patch $s/FLOOR.json $B/
gcloud storage cp -q $gd/goal.json $B/goal_used.json
[ -n "$TW" ] && gcloud storage cp -q $s/$TW/task.json $s/$TW/scene.py $B/staged_twin/
ls $gd/*.npy >/dev/null 2>&1 && gcloud storage cp -q $gd/*.npy $B/
[ -f $gd/pack_result.json ] && gcloud storage cp -q $gd/pack_result.json $B/results/pack/pack_result.json
gcloud storage rsync -r -q $s/$lp $B/results/level1
gcloud storage rsync -r -q $s/${lp}2 $B/results/level1_run2
gcloud storage rsync -r -q $s/${lp}3 $B/results/level1_run3
sz=$(gcloud storage cat $B/DIFF.patch | wc -c); echo "DIFF.patch bytes on bucket: $sz"; [ "$sz" -gt 0 ] || { echo "EMPTY DIFF"; exit 1; }
if [ "$6" = accept ]; then echo "ACCEPTED $(date -u +%FT%H:%MZ) fixer1ap: $kind; standalone L1 3/3 pass+stable on film scene.usda $(md5sum < $s/acc_bundle/isaac/scene.usda | cut -c1-8) (Release O doab_eval 3ba10266 level1 9df9422c)" > $s/ACCEPTED; gcloud storage cp -q $s/ACCEPTED $B/ACCEPTED; echo "ACCEPTED $s"; fi
gcloud storage ls -r $B | grep -v "/:$" | grep -v _superseded | head -40
