# stage20747.py (fixer6b): eval-package fix eval_2__20747e74 -> out6b/ + upload
import json, hashlib, os, shutil, subprocess, datetime
S = "eval_2__20747e7463e2441aa249ae5845497259"; D = os.path.expanduser(f"~/rss/fixes/{S}"); os.chdir(D)
O = "out6b"; shutil.rmtree(O, ignore_errors=True); os.makedirs(O + "/staged/doab"); os.makedirs(O + "/results")
md = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest(); sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
for f in ("task_rss.json", "doab_info.json"):
    shutil.copy("staged/doab/" + f, O + "/staged/doab/" + f)
open(O + "/DIFF.patch", "w").write(subprocess.run(["diff", "-u", "staged/doab/task_rss.json.orig", "staged/doab/task_rss.json"], capture_output=True, text=True).stdout)
shutil.copy("staged/doab/goal_l1agent.json", O + "/goal_used.json")
for r in ("l1", "l1b", "start"):
    shutil.copytree("fx6b/" + r, O + "/results/" + r)
runs = []
for r in ("l1", "l1b"):
    l = json.load(open(f"fx6b/{r}/level1_result.json"))
    runs.append({"run": r, "pass": l.get("pass"), "stable": l.get("stable"), "finite": l.get("finite"), "checks_pass": l.get("checks_pass"),
                 "values": [c.get("value") for c in l["checks"]]})
s = json.load(open("fx6b/start/measure_start.json"))
sv = [c.get("value") for c in s["checks"]]
ok = all(r["pass"] and r["stable"] for r in runs) and s.get("stable") and all(v == 0.0 for v in sv)
ev = {k: md(os.path.expanduser("~/rss/isaac_doab/" + f))[:8] for k, f in (("doab_eval_md5", "doab_eval.py"), ("level1_md5", "level1.py"), ("measure_start_md5", "measure_start.py"))}
v = {"scene": S, "frozen_id": S, "agent": "fixer6b", "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "kind": "eval package: task_rss.json (user decision 2026-11-13 option a: Inside = walls + floor..rim + support floor_or_contents)",
     "scene_usda_md5": md("staged/scene.usda"), "base_scene_usda_md5": md("shipped/scene.usda"), "scene_changed": md("staged/scene.usda") != md("shipped/scene.usda"),
     "base_task_rss_sha256": sha("staged/doab/task_rss.json.orig"), "staged_task_rss_sha256": sha("staged/doab/task_rss.json"),
     "base_package_note": "eval package: no twin scene.py; base = doab/task_rss.json.orig (to_gcp/doability) + shipped scene.usda",
     "changed_files": ["doab/task_rss.json"], "goal_files": ["goal_used.json"], "goal_md5": md("staged/doab/goal_l1agent.json"),
     "evaluator": ev, "L1_runs": runs,
     "start": {"stable": s.get("stable"), "values": sv, "note": "no holds_at_start annotated on these 8 checks (unjudged); all read 0.0 at start (boxes in the blue crate) = not done, consistent"},
     "how": "standalone level1.py x2 + measure_start.py on staged (= shipped scene.usda), --task staged/doab/task_rss.json --info staged/doab/doab_info.json, the L1 agent's goal unchanged",
     "verdict": "PASS" if ok else "FAIL"}
json.dump(v, open(O + "/VERIFY.json", "w"), indent=1); print(v["verdict"], ev, [(r["run"], r["pass"], r["stable"]) for r in runs], sv)
