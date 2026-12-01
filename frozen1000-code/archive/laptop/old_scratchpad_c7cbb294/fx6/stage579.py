import json,hashlib,os,shutil,subprocess,datetime
D=os.path.expanduser("~/rss/fixes6/GX011579"); os.chdir(D); O="out"; shutil.rmtree(O,ignore_errors=True); os.makedirs(O+"/staged/doab"); os.makedirs(O+"/results")
sha=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest(); md=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
shutil.copy("task_rss.json",O+"/staged/doab/task_rss.json"); shutil.copy("pkg/doability/goal_flush.json",O+"/goal_used.json")
open(O+"/DIFF.patch","w").write(subprocess.run(["diff","-u","--label","a/doab/task_rss.json","--label","b/doab/task_rss.json","task_rss.orig.json","task_rss.json"],capture_output=True,text=True).stdout)
runs=[]
for R in ("r1","r2"):
    l=json.load(open(f"{R}/level1/level1_result.json")); s=json.load(open(f"{R}/start/measure_start.json"))
    shutil.copytree(R+"/level1",f"{O}/results/{R}/level1"); shutil.copytree(R+"/start",f"{O}/results/{R}/start")
    ag=[c.get("agrees_with_holds_at_start") for c in s["checks"]]
    runs.append({"run":R,"pass":l.get("pass"),"stable":l.get("stable"),"checks":f'{sum(1 for c in l["checks"] if c.get("pass"))}/{len(l["checks"])}',"start_stable":s.get("stable"),"start_disagree":[i for i,a in enumerate(ag) if a is False],"start_unjudged":[i for i,a in enumerate(ag) if a is None]})
ok=all(r["pass"] and r["stable"] and r["start_stable"] and not r["start_disagree"] for r in runs)
v={"scene":"eval_1__GX011579_402110b7df75","frozen_id":"GX011579_402110b7df75","agent":"fixer6","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
 "kind":"task change (minor tweak): aligned_with_guide checks 4-6 geometry corrected to strip_2's real mesh (half-width 0.0250, long edge axis); supersedes fixer2's band on top of the released package",
 "scene_usda_md5":md("pkg/scene.usda"),"base_scene_usda_md5":md("pkg/scene.usda"),"scene_changed":False,"base_twin_scene_sha256":sha("pkg/scene.usda"),
 "base_task_rss_md5":md("task_rss.orig.json"),"staged_task_rss_md5":md("task_rss.json"),"changed_files":["doab/task_rss.json"],"goal_files":["goal_used.json"],
 "evaluator":{k:md(os.path.expanduser("~/rss/isaac_doab/"+f))[:8] for k,f in (("doab_eval_md5","doab_eval.py"),("level1_md5","level1.py"),("measure_start_md5","measure_start.py"))},
 "L1_runs":runs,"how":"standalone level1.py/measure_start.py --task staged task_rss.json --info doab_info.json on the released package (NAS Usable eval_1__GX011579, usda aa3a37e1)",
 "level1":{"verdict_line":"GOAL VALID" if ok else "NOT VALID"},"verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(O+"/VERIFY.json","w"),indent=1); print(v["verdict"],runs)
