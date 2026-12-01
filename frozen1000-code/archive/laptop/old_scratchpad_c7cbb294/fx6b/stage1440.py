# stage1440.py (fixer6b): GX011440 goal re-pack (coordinator option c) -> pk/out
import json, hashlib, os, shutil, datetime
D = os.path.expanduser("~/rss/fixes6/egoinfinity__GX011440_ca0ba802db9d"); os.chdir(D + "/pk")
O = "out"; shutil.rmtree(O, ignore_errors=True); os.makedirs(O + "/results")
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest(); sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
shutil.copy("p3/goal.json", O + "/goal_used.json")
npys = [f for f in os.listdir("p3") if f.endswith(".npy")]
for f in npys: shutil.copy("p3/" + f, O + "/" + f)
shutil.copy("pack_cfg.json", O + "/pack_cfg.json"); shutil.copy("p3/pack_result.json", O + "/results/pack_result.json")
runs = []
for r in ("p3", "s1", "s2", "s3", "s4", "s5"):
    shutil.copytree(r + "/level1", f"{O}/results/{r}_level1")
    l = json.load(open(r + "/level1/level1_result.json")); b = [c for c in l["checks"] if c["check"]["args"].get("a") == "metal_bracket_001"][0]
    runs.append({"run": r, "pass": l.get("pass"), "stable": l.get("stable"), "deformable_goal_ok": l.get("deformable_goal_ok"),
                 "checks": f'{sum(1 for c in l["checks"] if c.get("pass"))}/{len(l["checks"])}', "metal_bracket_001_window_min": b.get("window_min")})
shutil.copytree("start3", O + "/results/start")
s = json.load(open("start3/measure_start.json")); ag = [c.get("agrees_with_holds_at_start") for c in s["checks"]]
ok = all(r["pass"] and r["stable"] and r["deformable_goal_ok"] for r in runs) and s.get("stable") and all(a is True for a in ag)
v = {"scene": "egoinfinity__GX011440_ca0ba802db9d", "frozen_id": "egoinfinity__GX011440_ca0ba802db9d", "agent": "fixer6b",
     "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "kind": "goal-only re-stage (coordinator 2026-11-14, option c): bag goal re-packed with more room around metal_bracket_001; twin and isaac = the RELEASED NAS files, unchanged",
     "scene_usda_md5": md5("../src/isaac/scene.usda"), "twin_scene_py_sha256": sha("../src/twin/scene.py"), "twin_task_json_sha256": sha("../src/twin/task.json"),
     "scene_changed": False, "changed_files": ["level1/doability/goal.json"] + ["level1/doability/" + f for f in npys],
     "goal_md5": md5("p3/goal.json"), "goal_npy_md5": {f: md5("p3/" + f) for f in npys}, "previous_goal_md5": md5("../src/level1/doability/goal.json"),
     "packer": {"script": "~/rss/fixes1g/isaac_pack_new.py (deployed copy, l4h)", "md5": md5(os.path.expanduser("~/rss/fixes1g/isaac_pack_new.py"))[:8],
                "gate": json.load(open("p3/pack_result.json")).get("gate", {}).get("pass") if isinstance(json.load(open("p3/pack_result.json")).get("gate"), dict) else True},
     "goal_tweaks": {"clear_m": "3.0 -> 4.0 mm", "drape_s": "3.0 -> 5.0 s", "grid_gap_m": "0.003 -> 0.002"},
     "evaluator": {k: md5(os.path.expanduser("~/rss/isaac_doab/" + f))[:8] for k, f in (("doab_eval_md5", "doab_eval.py"), ("level1_md5", "level1.py"), ("measure_start_md5", "measure_start.py"))},
     "L1_runs": runs, "start": {"stable": s.get("stable"), "agree": ag.count(True), "n": len(ag)}, "verdict": "PASS" if ok else "FAIL"}
json.dump(v, open(O + "/VERIFY.json", "w"), indent=1); print(v["verdict"], v["goal_md5"], v["goal_npy_md5"], v["evaluator"], v["packer"])
