B=gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011440_ca0ba802db9d; W=$(mktemp -d); cd $W
gcloud storage cp -q $B/ACCEPTED $B/VERIFY.json $B/staged_twin/scene.py $B/staged_twin/task.json . 
gcloud storage cp -q ACCEPTED $B/ACCEPTED.bak_1k; gcloud storage cp -q VERIFY.json $B/VERIFY.json.bak_1k
echo "ACCEPTED 2026-11-13 fixer1k (refresh; work by fixer1c/1d/1f/1g): user decision 2026-11-13 option 1 - standard sewn rss.bag 0.19 x 0.23 m (staged_twin/scene.py = twin_sewn, DIFF.patch) + Isaac START pack bundle (isaac_startpack, scene.usda md5 ccdf40a4, now out/) + a1 isaac_pack goal sewn3 (drape 3.0 s); standalone L1 GOAL VALID, stable, on that bundle. Released to the NAS 2026-11-13 (FILM rebase, TWIN, GOAL; RELEASE_LOG)." > ACCEPTED
python3 - <<'PY'
import json,hashlib
v=json.load(open("VERIFY.json")); sha=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest()
v["kind"]="twin change (user decision 2026-11-13 option 1: standard sewn rss.bag 0.19 x 0.23 m, staged_twin) + Isaac START pack bundle (isaac_startpack md5 ccdf40a4) + a1 isaac_pack goal (sewn3)"
v["twin_staged"]={"task_json_sha256":sha("task.json"),"scene_py_sha256":sha("scene.py")}
v["refresh_fixer1k"]="2026-11-13: kind/twin_staged/ACCEPTED refreshed to cover the twin_sewn change (was: goal-only text); L1 result unchanged"
json.dump(v,open("VERIFY.json","w"),indent=1); print(v["agent"], v["verdict"], v["twin_staged"]["scene_py_sha256"][:8])
PY
gcloud storage cp -q ACCEPTED VERIFY.json $B/; gcloud storage cat $B/ACCEPTED; rm -rf $W
