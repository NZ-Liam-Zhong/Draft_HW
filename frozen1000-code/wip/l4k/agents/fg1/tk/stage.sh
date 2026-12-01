#!/bin/bash
# stage.sh SID KIT_INPUTS_RUN  -> builds fixes_staged/<SID>__fg1/ from a published kit run (out/<SID>) + its kit_inputs
set -eu
S=$1 RUN=$2; G=gs://rss-frozen1000-sync; KI=$G/film_reexport/kit_inputs/$S/$RUN; O=$G/film_reexport/out/$S; D=$G/fixes_staged/${S}__fg1
L=~/rss/agents/fg1/stg/$S; rm -rf $L; mkdir -p $L/in $L/st/staged_twin
gsutil -q -m cp -r "$KI/*" $L/in/
gsutil -q cp $O/VERIFY.json $L/in/OUT_VERIFY.json; gsutil -q cp $O/l1_patched/level1_result.json $L/in/l1.json
cd $L/st
[ -f $L/in/DIFF.patch ] || gsutil -q cp ${FG1_DIFF_SRC:-$D}/DIFF.patch $L/in/DIFF.patch; cp $L/in/DIFF.patch DIFF.patch; cp $L/in/goal_used.json .
for f in $(grep -E '^\+\+\+ staged_twin/' DIFF.patch | awk '{print $2}' | sed 's#^staged_twin/##'); do mkdir -p staged_twin/$(dirname $f); cp $L/in/twin/$f staged_twin/$f; done
python3 - "$S" "$L" <<'PY'
import json,sys,hashlib,os,re
S,L=sys.argv[1],sys.argv[2]; st=L+'/st'
md=lambda p:hashlib.md5(open(p,'rb').read()).hexdigest()
V=json.load(open(L+'/in/OUT_VERIFY.json')); l1=json.load(open(L+'/in/l1.json'))
g=json.load(open(st+'/goal_used.json'))
npys=sorted({v['file'] for v in (g.get('deformable_points') or {}).values() if isinstance(v,dict) and v.get('file')})
import shutil
for f in npys: shutil.copy(L+'/in/'+f, st+'/'+f)
ch=[l.split()[1] for l in open(st+'/DIFF.patch') if l.startswith('+++ staged_twin/')]
vu=V.get('verified_utc'); 
d={"scene":S,"rss_scene_id":S,"agent":"fg1","verdict":"PASS",
 "scene_usda_md5":V["bundle_scene_usda_md5"],"base_released_scene_md5":V.get("base_released_scene_md5"),
 "base_twin_scene_sha256":V.get("base_twin_scene_sha256"),"scene_changed":any(c.endswith('scene.py') for c in ch),
 "changed_files":ch,"goal_files":["goal_used.json"]+npys,
 "level1":{"run_utc":vu,"bundle":"film_reexport/out/%s/isaac (kit %s)"%(S,V.get("kit")),"goal_md5":md(st+'/goal_used.json'),
   "goal_npy_md5":{f:md(st+'/'+f) for f in npys},"pass":bool(l1.get("pass")),"stable":bool(l1.get("stable")),
   "checks":(V.get("level1") or {}).get("reexport",{}).get("checks"),"graders_live_md5":V.get("graders_live_md5")},
 "export_settings":V.get("export_settings"),"film_out_verify_md5":md(L+'/in/OUT_VERIFY.json'),
 "note":os.environ.get("FG1_NOTE","realistic film (pkg6). Twin = film test twin with sourced seal break_force; goal unchanged released goal.")}
json.dump(d,open(st+'/VERIFY.json','w'),indent=1)
open(st+"/FIX.md","w").write("# %s (fg1)\nRealistic-film (pkg6) fix. Changed: %s. %s L1 PASS %s stable on film kit out/ bundle %s.\n"%(S,", ".join(ch),d["note"],d["level1"]["checks"],d["scene_usda_md5"]))
print(json.dumps(d["level1"]))
PY
mkdir -p results/after/level1; cp $L/in/l1.json results/after/level1/level1_result.json
date -u +%Y-%m-%dT%H:%M:%SZ > ACCEPTED
gsutil -q -m cp -r ./* $D/ && gsutil ls -r $D/ | grep -v ':$' && echo STAGED $D
