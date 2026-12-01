#!/bin/bash
# fixer1am: stage1am.sh SID GOALDIR L1PREFIX "kind" [accept]
#   GOALDIR has goal.json (+ *.npy it references); L1 runs SID/<L1PREFIX>{,2,3}/level1_result.json must all be pass+stable.
#   SID/FIX.md must exist. Uploads VERIFY.json FIX.md goal_used.json (+npy) results/level1{,_run2,_run3} [+pack_result.json] [ACCEPTED]
cd ~/rss/fixes1am; s=$1; gd=$2; lp=$3; kind=$4; B=gs://rss-frozen1000-sync/fixes_staged/$s
[ -f $s/FIX.md ] || { echo "no FIX.md"; exit 1; }
python3 - $s $gd $lp "$kind" <<"PY" || exit 1
import json,sys,hashlib,datetime
s,gd,lp,kind=sys.argv[1:5]; md5=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
runs=[]; ok=True
for k in ["","2","3"]:
    r=json.load(open(f"{s}/{lp}{k}/level1_result.json"))
    CK=r["checks"]; good=r["pass"] and r["stable"] and r["checks_pass"] and not r.get("error") and not r["joint_breaks"]
    ok&=good
    runs.append({"dir":f"{lp}{k}","pass":r["pass"],"stable":r["stable"],"checks":"%d/%d"%(sum(1 for c in CK if c["pass"]),len(CK)),
      "failing":[[c["check"]["measure"],c["check"]["args"],c["value"]] for c in CK if not c["pass"]],"joint_breaks":r["joint_breaks"],
      "moved_over_20mm":r["bodies_moved_over_20mm_after_settle"],"worst_motion":r["worst_motion_after_settle"][:3],
      "deformable_goal_ok":r.get("deformable_goal_ok"),"unmeasurable":r.get("unmeasurable")})
v={"scene":s,"frozen_id":s,"agent":"fixer1am","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),"kind":kind,
 "scene_bundle":"released NAS Usable_Scenes_1278/<sid>/isaac (unchanged)","scene_usda_md5":md5(f"{s}/acc_bundle/isaac/scene.usda"),
 "twin_scene_py_md5":md5(f"{s}/twin/scene.py"),
 "evaluator":{"level1_md5":md5("/home/test/rss/isaac_doab/level1.py")[:8],"doab_eval_md5":md5("/home/test/rss/isaac_doab/doab_eval.py")[:8]},
 "goal_md5":md5(f"{gd}/goal.json"),"L1_runs":runs,"L1_after":runs[0],
 "level1":{"verdict_line":"GOAL VALID" if ok else "FAIL","how":"standalone level1.py x3 on the released bundle with goal_used.json"},
 "verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1); print(s,v["verdict"],[r["checks"] for r in runs])
sys.exit(0 if ok else 1)
PY
gcloud storage cp -q $s/VERIFY.json $s/FIX.md $B/
gcloud storage cp -q $gd/goal.json $B/goal_used.json
ls $gd/*.npy >/dev/null 2>&1 && gcloud storage cp -q $gd/*.npy $B/
[ -f $gd/pack_result.json ] && gcloud storage cp -q $gd/pack_result.json $B/results/pack/pack_result.json
gcloud storage rsync -r -q $s/$lp $B/results/level1
gcloud storage rsync -r -q $s/${lp}2 $B/results/level1_run2
gcloud storage rsync -r -q $s/${lp}3 $B/results/level1_run3
if [ "$5" = accept ]; then echo "ACCEPTED $(date -u +%FT%H:%MZ) fixer1am: $kind; standalone L1 3/3 pass+stable (Release N doab_eval 7bc4ab57 level1 9df9422c)" > $s/ACCEPTED; gcloud storage cp -q $s/ACCEPTED $B/ACCEPTED; echo "ACCEPTED $s"; fi
gcloud storage ls -r $B | grep -v "/:$" | grep -v _superseded | head -40
