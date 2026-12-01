# fixer4e: fin4e.sh SID "note" "changed file list" : add freshness fields to VERIFY.json, upload, write ACCEPTED (on PASS)
cd ~/rss/fixes/$1 || exit 1; B=gs://rss-frozen1000-sync/fixes_staged/$1
python3 - "$1" "$2" "$3" <<"PY"
import json,sys,hashlib,os
s,note,chg=sys.argv[1:4]; v=json.load(open("VERIFY.json"))
md=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
v["scene_usda_md5"]=md("staged/isaac/scene.usda"); v["base_scene_usda_md5"]=md("src/isaac/scene.usda")
v["base_twin_scene_sha256"]=hashlib.sha256(open("src/twin/scene.py","rb").read()).hexdigest()
v["scene_changed"]=v["scene_usda_md5"]!=v["base_scene_usda_md5"]; v["changed_files"]=chg.split(); v["goal_files"]=["goal_used.json"]
v["evaluator"]={k:md(os.path.expanduser("~/rss/isaac_doab/"+f))[:8] for k,f in (("doab_eval_md5","doab_eval.py"),("level1_md5","level1.py"),("measure_start_md5","measure_start.py"))}
v["agent"]="fixer4e"; v["how"]="fixer4e: "+note; v["note"]=note
json.dump(v,open("VERIFY.json","w"),indent=1); print(v["verdict"],v["scene_usda_md5"][:8],v["evaluator"])
PY
gcloud storage cp -q VERIFY.json FIX.md DIFF.patch $B/
if grep -q '"verdict": "PASS"' VERIFY.json; then echo "ACCEPTED $(date -u +%FT%H:%MZ) fixer4e: $2" > ACCEPTED; gcloud storage cp -q ACCEPTED $B/ACCEPTED; echo ACCEPTED; fi
gcloud storage ls $B/ | wc -l
