# stage6.py SID GOAL RUNDIR[,RUNDIR..] "kind" : build fixes_staged package in ~/rss/fixes6/SID/out (VERIFY.json, DIFF.patch, goal_used.json, staged_twin, results)
import json,sys,hashlib,os,shutil,subprocess,datetime
S,G,RUNS,kind=sys.argv[1:5]; D=os.path.expanduser(f"~/rss/fixes6/{S}"); os.chdir(D)
O="out"; shutil.rmtree(O,ignore_errors=True); os.makedirs(O+"/staged_twin"); os.makedirs(O+"/results")
sha=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest(); md=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
chg=[]
for f in ("task.json","scene.py"):
    if sha(f"src/twin/{f}")!=sha(f"staged_twin/{f}"): chg.append("twin/"+f)
for f in chg: shutil.copy("staged_"+f, O+"/staged_twin/"+os.path.basename(f))
shutil.copy("staged_twin/scene.py",O+"/staged_twin/scene.py")
diff=subprocess.run(["diff","-u","src/twin/task.json","staged_twin/task.json"],capture_output=True,text=True).stdout
open(O+"/DIFF.patch","w").write(diff); shutil.copy(G,O+"/goal_used.json")
runs=[]
for R in RUNS.split(","):
    l=json.load(open(f"{R}/level1/level1_result.json")); s=json.load(open(f"{R}/start/measure_start.json"))
    shutil.copytree(R+"/level1",f"{O}/results/{os.path.basename(R)}/level1"); shutil.copytree(R+"/start",f"{O}/results/{os.path.basename(R)}/start")
    ag=[c.get("agrees_with_holds_at_start") for c in s["checks"]]
    runs.append({"run":os.path.basename(R),"pass":l.get("pass"),"stable":l.get("stable"),"finite":l.get("finite"),"joint_breaks":l.get("joint_breaks"),
      "checks":[[c["check"]["measure"],c["check"]["args"].get("a"),c.get("value"),c.get("pass")] for c in l["checks"]],
      "start_stable":s.get("stable"),"start_disagree":[i for i,a in enumerate(ag) if a is False],"start_unjudged":[i for i,a in enumerate(ag) if a is None]})
ok=all(r["pass"] and r["stable"] and not r["start_disagree"] and r["start_stable"] for r in runs)
v={"scene":S,"frozen_id":S,"agent":"fixer6","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),"kind":kind,
 "scene_bundle":f"/mnt/nas/Finished_Scenes/Usable_Scenes_1278/{S}/isaac (unchanged)",
 "scene_usda_md5":md("src/isaac/scene.usda"),"base_scene_usda_md5":md("src/isaac/scene.usda"),"scene_changed":False,
 "base_twin_scene_sha256":sha("src/twin/scene.py"),
 "twin_baseline":{"task_json_sha256":sha("src/twin/task.json"),"scene_py_sha256":sha("src/twin/scene.py")},
 "twin_staged":{"task_json_sha256":sha("staged_twin/task.json"),"scene_py_sha256":sha("staged_twin/scene.py")},
 "changed_files":chg,"goal_files":["goal_used.json"],"goal_md5":md(G),
 "evaluator":{k:md(os.path.expanduser("~/rss/isaac_doab/"+f))[:8] for k,f in (("doab_eval_md5","doab_eval.py"),("level1_md5","level1.py"),("measure_start_md5","measure_start.py"))},
 "L1_runs":runs,"how":"standalone level1.py + measure_start.py on the shipped Usable bundle (src/isaac), staged_twin as --twin, goal_used.json",
 "level1":{"verdict_line":"GOAL VALID" if ok else "NOT VALID"},"verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(O+"/VERIFY.json","w"),indent=1); print(v["verdict"],chg,[(r["run"],r["pass"],r["stable"],r["start_disagree"],r["start_unjudged"]) for r in runs])
