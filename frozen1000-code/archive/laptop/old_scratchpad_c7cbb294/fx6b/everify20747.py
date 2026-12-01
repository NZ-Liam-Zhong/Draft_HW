# everify20747.py (fixer6b): E-layout VERIFY for eval_2__20747e74 from the staged-copy run (after/)
import json, hashlib, os, datetime, subprocess
d = os.path.expanduser("~/rss/fixes/fx6b/E20747"); os.chdir(d)
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
l = json.load(open("after/level1/level1_result.json")); s = json.load(open("after/start/measure_start.json"))
t = json.load(open("staged/doab/task_rss.json")); n = len(t["success"]["checks"])
failing = [i for i, c in enumerate(l["checks"]) if not c.get("pass")]
ag = [c.get("agrees_with_holds_at_start") for c in s["checks"]]
L1 = {"pass": l.get("pass"), "stable": l.get("stable"), "finite": l.get("finite"), "joint_breaks": l.get("joint_breaks"),
      "checks": f"{n - len(failing)}/{n}", "failing": failing, "unmeasurable": l.get("unmeasurable"),
      "values": [c.get("value") for c in l["checks"]], "worst_motion_after_settle": l.get("worst_motion_after_settle")}
ST = {"stable": s.get("stable"), "finite": s.get("finite"), "unmeasurable": s.get("unmeasurable") or [], "agrees": ag,
      "start_agreement": bool(ag) and all(a is True for a in ag), "values": [c.get("value") for c in s["checks"]]}
cover = not any("deformable argument" in x for x in t.get("not_converted", []))
same = md5("staged/scene.usda") == md5("shipped/scene.usda")
gates = {"level1_pass": L1["pass"] is True, "level1_stable": L1["stable"] is True, "no_failing": not failing, "start_agreement": ST["start_agreement"],
         "start_stable": ST["stable"] is True, "checks_cover_all_native_predicates": cover, "scene_unchanged_vs_shipped": same}
v = {"scene": "eval_2__20747e7463e2441aa249ae5845497259", "frozen_id": "20747e7463e2441aa249ae5845497259", "agent": "fixer6b",
     "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "kind": "first E retrofit of the package (no doab/ on the NAS): staged/doab/{task_rss.json, doab_info.json, goal_l1agent.json}",
     "base_nas_path": "/mnt/nas/Finished_Scenes/Usable_Scenes_1278/eval_2__20747e7463e2441aa249ae5845497259 (= shipped/, byte-identical)",
     "scene_usda_md5": md5("staged/scene.usda"),
     "evaluator": {k: md5(os.path.expanduser("~/rss/isaac_doab/" + f))[:8] for k, f in (("doab_eval_md5", "doab_eval.py"), ("level1_md5", "level1.py"), ("measure_start_md5", "measure_start.py"))},
     "L1_after": L1, "start_after": ST, "checks_cover_all_native_predicates": cover, "not_converted": t.get("not_converted"),
     "mechanisms": "none in the task (native predicate Inside only; no voter-only predicate)",
     "physics": "staged/BENCHMARK_STATUS.json = shipped (ready; review_json_measured_physics_passed true; overlap_audit scene_sha256 matches scene.usda)",
     "gates": gates, "verdict": "PASS" if all(gates.values()) else "FAIL"}
json.dump(v, open("VERIFY.json", "w"), indent=1)
print(v["verdict"], gates, L1["checks"], ST["agrees"])
