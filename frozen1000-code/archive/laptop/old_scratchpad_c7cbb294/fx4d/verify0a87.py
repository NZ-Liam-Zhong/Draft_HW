import json,hashlib,os,datetime,sys
from pathlib import Path
src=open(os.path.expanduser("~/rss/fixes/r3_verify.py")).read().split("sid, out = sys.argv[1]")[0]; exec(src)
F="eval_1__0a8734b471044db199b502995367ee52"
m=lambda p:hashlib.md5(open(os.path.expanduser(p),"rb").read()).hexdigest()
L=l1("results/level1"); S=st("results/start"); R=st("results/requal_rest5"); o=json.load(open("overlap_q.json"))
tr=json.load(open("staged/doab/task_rss.json")); td=json.load(open("staged/task_definition.json"))
nat=[f"{p['predicate']}({','.join(p['args'])})" for p in td["success_conditions"]["all_scene_predicates"]]
cov={}
for c in tr["success"]["checks"]:
    k=f"{c['predicate']}({','.join(c['pred_args'])})".replace("tray_support_stand","floor"); cov.setdefault(k,[]).append(c["measure"])
miss=[n for n in nat if n not in cov]
v={"scene":F,"frozen_id":F,"agent":"fixer4d","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
 "base_nas_path":"/mnt/nas/Finished_Scenes/Usable_Scenes_1278/"+F,
 "scene_usda_md5":m("staged/scene.usda"),"base_scene_usda_md5":m("shipped/scene.usda"),
 "base_twin_scene_sha256":None,"base_twin_note":"frozen eval_1 Isaac-native package: no RoboSimStudio twin; base = NAS scene.usda (base_scene_usda_md5)",
 "evaluator":{"doab_eval_md5":m("~/rss/isaac_doab/doab_eval.py")[:8],"level1_md5":m("~/rss/isaac_doab/level1.py")[:8],"measure_start_md5":m("~/rss/isaac_doab/measure_start.py")[:8]},
 "start_after":S,"L1_after":L,"rest5_after":R,
 "overlap_query":{"passed":o["passed"],"dynamic_penetrating_pairs":len(o["dynamic_penetrating_pairs"]),"tol_m":o.get("tol_m")},
 "native_coverage":{n:cov.get(n) for n in nat},"checks_cover_all_native_predicates":not miss,
 "requal_method":"requal_native (start + 5 s rest + t=0 overlap query, as 7b2a8919)"}
g={"start_agreement":S["start_agreement"],"start_stable":bool(S["stable"]),"level1_pass":bool(L["pass"]),"level1_stable":bool(L["stable"]),
   "no_joint_breaks":not L["joint_breaks"],"shipped_equals_nas":v["base_scene_usda_md5"]=="4c769dfe38df7cbd8d2bf723fe365e4b",
   "scene_fix_requalified":bool(R["stable"]) and o["passed"],"checks_cover_all_native_predicates":not miss}
v["gates"]=g; v["verdict"]="PASS" if all(g.values()) else "FAIL"; v["level1"]={"verdict_line":"GOAL VALID" if all(g.values()) else "FAIL",**L}
json.dump(v,open("VERIFY.json","w"),indent=1); print(v["verdict"],L["checks"],g,miss)
