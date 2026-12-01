import json,hashlib,os,shutil,subprocess,datetime
S="egoinfinity__fb51a9f7eedf4d93a69f933dcc7d5662"; D=os.path.expanduser(f"~/rss/fixes/{S}"); os.chdir(D)
O="f6/out"; shutil.rmtree(O,ignore_errors=True); os.makedirs(O+"/staged_twin"); os.makedirs(O+"/results")
sha=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest(); md=lambda p: hashlib.md5(open(p,"rb").read()).hexdigest()
shutil.copy("staged/twin/task.json",O+"/staged_twin/task.json"); shutil.copy("staged/twin/scene.py",O+"/staged_twin/scene.py")
open(O+"/DIFF.patch","w").write(subprocess.run(["diff","-u","--label","a/twin/task.json","--label","b/twin/task.json","staged/twin/task.json.pre_fixer6","staged/twin/task.json"],capture_output=True,text=True).stdout)
shutil.copy("pack13/goal.json",O+"/goal_used.json")
for b in range(1,6): shutil.copy(f"pack13/bag_{b}_points.npy",O+f"/bag_{b}_points.npy")
shutil.copy("pack_cfg_nofold.json",O+"/pack_cfg_nofold.json"); shutil.copy("pack13/pack_result.json",O+"/pack_result.json")
shutil.copytree("pack13/level1",O+"/results/l1a"); shutil.copytree("f6/l1b",O+"/results/l1b"); shutil.copytree("f6/start",O+"/results/start")
la=json.load(open("pack13/level1/level1_result.json")); lb=json.load(open("f6/l1b/level1_result.json")); s=json.load(open("f6/start/measure_start.json"))
ag=[c.get("agrees_with_holds_at_start") for c in s["checks"]]
ok=la["pass"] and la["stable"] and lb["pass"] and lb["stable"] and s.get("stable") and not any(a is False for a in ag)
v={"scene":S,"frozen_id":S,"agent":"fixer6","date":datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
 "kind":"task change by user decision 2026-11-14 (film folds are Level 2): 5 flap tip-to-closed-end checks moved unchanged to level2_checks_fixer2[flap_folded]; L1 goal = packed, unfolded (isaac_pack_4h 3982c740, pack_cfg_nofold)",
 "scene_bundle":"gs://rss-frozen1000-sync/film_reexport/out/"+S+"/isaac (film re-export ACCEPTED 2026-11-13T22:41Z; NOT the NAS rss bundle 97ddd04a)",
 "scene_usda_md5":md("staged/isaac/scene.usda"),"scene_changed_vs_nas":True,"scene_change_source":"film re-export (film agent), not this fix",
 "base_twin_scene_sha256":sha("staged/twin/scene.py"),"twin_baseline":{"task_json_sha256":sha("staged/twin/task.json.pre_fixer6")},"twin_staged":{"task_json_sha256":sha("staged/twin/task.json")},
 "changed_files":["twin/task.json"],"goal_files":["goal_used.json"]+[f"bag_{b}_points.npy" for b in range(1,6)],
 "evaluator":{k:md(os.path.expanduser("~/rss/isaac_doab/"+f))[:8] for k,f in (("doab_eval_md5","doab_eval.py"),("level1_md5","level1.py"),("measure_start_md5","measure_start.py"))},
 "L1_runs":[{"run":"l1a (pack13 packer L1)","pass":la["pass"],"stable":la["stable"],"checks":f'{sum(1 for c in la["checks"] if c.get("pass"))}/{len(la["checks"])}'},
            {"run":"l1b (standalone level1.py)","pass":lb["pass"],"stable":lb["stable"],"checks":f'{sum(1 for c in lb["checks"] if c.get("pass"))}/{len(lb["checks"])}'}],
 "start":{"stable":s.get("stable"),"disagree":[i for i,a in enumerate(ag) if a is False]},
 "level1":{"verdict_line":"GOAL VALID" if ok else "NOT VALID"},"verdict":"PASS" if ok else "FAIL"}
json.dump(v,open(O+"/VERIFY.json","w"),indent=1); print(v["verdict"],v["L1_runs"],v["start"])
