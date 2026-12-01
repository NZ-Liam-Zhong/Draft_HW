# stage063.py (fixer6b): build ~/rss/fixes/fx6b/<sid>/out for fixes_staged (packed-bag goal, task change)
import json, hashlib, os, shutil, subprocess, datetime, glob
S = "egoinfinity__063f1648ccfb4da4b8e02acc91acf566"
D = os.path.expanduser(f"~/rss/fixes/fx6b/{S}"); os.chdir(D)
O = "out"; shutil.rmtree(O, ignore_errors=True); os.makedirs(O + "/staged_twin"); os.makedirs(O + "/results")
md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
shutil.copy("staged/twin/task.json", O + "/staged_twin/task.json"); shutil.copy("staged/twin/scene.py", O + "/staged_twin/scene.py")
open(O + "/DIFF.patch", "w").write(subprocess.run(["diff", "-u", "src/twin/task.json", "staged/twin/task.json"], capture_output=True, text=True).stdout)
shutil.copy("pack4/goal.json", O + "/goal_used.json")
for f in glob.glob("pack4/mailer_*_points.npy"):
    shutil.copy(f, O + "/")
shutil.copy("pack4/pack_result.json", O + "/results/pack_result.json")
shutil.copytree("pack4/level1", O + "/results/pack4_level1"); shutil.copytree("f6b/l1b", O + "/results/l1b"); shutil.copytree("f6b/start", O + "/results/start")
runs = []
for name, p in (("pack4_level1", "pack4/level1/level1_result.json"), ("l1b", "f6b/l1b/level1_result.json")):
    l = json.load(open(p))
    runs.append({"run": name, "pass": l.get("pass"), "stable": l.get("stable"), "finite": l.get("finite"),
                 "checks_pass": l.get("checks_pass"), "n_checks": len(l["checks"]), "failing": [c["check"]["args"].get("a") for c in l["checks"] if not c.get("pass")],
                 "deformable_goal_ok": l.get("deformable_goal_ok")})
s = json.load(open("f6b/start/measure_start.json")); ag = [c.get("agrees_with_holds_at_start") for c in s["checks"]]
pr = json.load(open("pack4/pack_result.json"))
ok = all(r["pass"] and r["stable"] for r in runs) and s.get("stable") and all(a is True for a in ag)
ev = {k: md(os.path.expanduser("~/rss/isaac_doab/" + f))[:8] for k, f in (("doab_eval_md5", "doab_eval.py"), ("level1_md5", "level1.py"), ("measure_start_md5", "measure_start.py"))}
v = {"scene": S, "frozen_id": S, "agent": "fixer6b", "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "kind": "task change (one-to-one bagging checks) + packed-bag goal", "scene_bundle": f"/mnt/nas/Finished_Scenes/Usable_Scenes_1278/{S}/isaac (unchanged)",
     "scene_usda_md5": md("staged/isaac/scene.usda"), "base_scene_usda_md5": md("src/isaac/scene.usda"), "scene_changed": md("staged/isaac/scene.usda") != md("src/isaac/scene.usda"),
     "base_twin_scene_sha256": sha("src/twin/scene.py"),
     "twin_baseline": {"task_json_sha256": sha("src/twin/task.json"), "scene_py_sha256": sha("src/twin/scene.py")},
     "twin_staged": {"task_json_sha256": sha("staged/twin/task.json"), "scene_py_sha256": sha("staged/twin/scene.py")},
     "changed_files": ["twin/task.json"], "goal_files": ["goal_used.json"] + sorted(os.path.basename(f) for f in glob.glob("pack4/mailer_*_points.npy")),
     "goal_md5": md("pack4/goal.json"), "evaluator": ev, "packer": {"script": "~/rss/fixes/fx4h/isaac_pack_b911.py", "md5": md(os.path.expanduser("~/rss/fixes/fx4h/isaac_pack_b911.py"))[:8],
     "gate": pr.get("gate") if "gate" in pr else True, "cfg": pr.get("cfg")},
     "L1_runs": runs, "start": {"stable": s.get("stable"), "n_checks": len(ag), "agree": ag.count(True), "disagree": [i for i, a in enumerate(ag) if a is False], "unjudged": [i for i, a in enumerate(ag) if a is None]},
     "how": "isaac_pack b911 (deployed packer) on the shipped Usable bundle + staged task; L1 inside the pack session (pack4) and a second standalone level1.py (l1b), measure_start on the staged task",
     "verdict": "PASS" if ok else "FAIL"}
json.dump(v, open(O + "/VERIFY.json", "w"), indent=1); print(v["verdict"], ev, runs, v["start"])
