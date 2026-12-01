# everify9eb.py (fixer6b): E VERIFY for eval_1__9eb78310 (second E release, re-verified from the staged copy on Release N)
import json, hashlib, os, datetime
d = os.path.expanduser("~/rss/fixes/fx6b/E9eb"); os.chdir(d)
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
l = json.load(open("after/level1/level1_result.json")); s = json.load(open("after/start/measure_start.json"))
t = json.load(open("staged/doab/task_rss.json")); td = json.load(open("staged/task_definition.json")); n = len(t["success"]["checks"])
failing = [i for i, c in enumerate(l["checks"]) if not c.get("pass")]
ag = [c.get("agrees_with_holds_at_start") for c in s["checks"]]
preds = ["%s(%s)" % (p["predicate"], ",".join(p["args"])) for p in td["success_conditions"]["all_scene_predicates"]]
cov = t["native_coverage_fixer2"]; missing = [p for p in preds if p not in cov]
cover = all(c and (c.startswith("excluded_actor_clause") or "check" in c) for c in cov.values()) and not missing
L1 = {"pass": l.get("pass"), "stable": l.get("stable"), "finite": l.get("finite"), "joint_breaks": l.get("joint_breaks"), "checks": f"{n - len(failing)}/{n}",
      "failing": failing, "unmeasurable": l.get("unmeasurable"), "values": [c.get("value") for c in l["checks"]]}
ST = {"stable": s.get("stable"), "unmeasurable": s.get("unmeasurable") or [], "agrees": ag, "start_agreement": bool(ag) and all(a is True for a in ag),
      "values": [c.get("value") for c in s["checks"]]}
same = md5("staged/scene.usda") == md5("shipped_scene.usda")
gates = {"level1_pass": L1["pass"] is True, "level1_stable": L1["stable"] is True, "no_failing": not failing, "start_agreement": ST["start_agreement"],
         "start_stable": ST["stable"] is True, "checks_cover_all_native_predicates": cover, "scene_unchanged_vs_shipped": same}
v = {"scene": "eval_1__9eb78310ca064d6c88d4f3e7d67cc07a", "frozen_id": "9eb78310ca064d6c88d4f3e7d67cc07a", "agent": "fixer6b (re-stage of fixer4g's fix)",
     "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "kind": "second E release: shipped/ = live NAS package (after the 11-13 06:52 E-retrofit); staged/ = that + fixer4g's doab/ changes + holds_at_start annotations",
     "fix": "fixer4g: tissue checks args.a softbody_mesh -> base_link; minor tweak OnTop(hand_broom,countertop) lower bound 0.9245 -> 0.908 (free rest 0.910-0.912). fixer6b: holds_at_start annotated per check from measure_start on Release N",
     "scene_usda_md5": md5("staged/scene.usda"), "changed_files": ["doab/task_rss.json", "doab/doab_info.json"], "goal_files": ["goal_used.json"],
     "evaluator": {k: md5(os.path.expanduser("~/rss/isaac_doab/" + f))[:8] for k, f in (("doab_eval_md5", "doab_eval.py"), ("level1_md5", "level1.py"), ("measure_start_md5", "measure_start.py"))},
     "L1_after": L1, "start_after": ST, "checks_cover_all_native_predicates": cover, "native_coverage": cov, "native_predicates": preds,
     "excluded_actor_clause": {k: c for k, c in cov.items() if c.startswith("excluded_actor_clause")}, "not_converted": t.get("not_converted"),
     "physics": "staged/BENCHMARK_STATUS.json = shipped (live NAS)", "gates": gates, "verdict": "PASS" if all(gates.values()) else "FAIL"}
json.dump(v, open("VERIFY.json", "w"), indent=1); print(v["verdict"], gates, L1["checks"])
