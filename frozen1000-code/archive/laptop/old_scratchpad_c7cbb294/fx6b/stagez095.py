# stagez095.py (fixer6b): package z095 re-export (deployed screw exporter 01271686) + fixer2 twin, Release N verification
import json, hashlib, os, shutil, subprocess, datetime
S = "holoassist__z095-july-11-22-marius_assemble"; D = os.path.expanduser(f"~/rss/fixes6/{S}"); os.chdir(D)
O = "out"; shutil.rmtree(O, ignore_errors=True); os.makedirs(O + "/results")
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
shutil.copytree("twin", O + "/staged_twin", ignore=shutil.ignore_patterns("twin_info*.json", "__pycache__"))
shutil.copytree("exp/out", O + "/staged_isaac")
shutil.copy("goal_nocar.json", O + "/goal_used.json")
d = subprocess.run(["diff", "-ruN", "-x", ".agents", "-x", ".aws", "-x", ".codex", "-x", ".git", "-x", "ref", "-x", "*.obj", "-x", "*.png", "-x", "lint.json",
                    "nas/twin", "twin"], capture_output=True, text=True).stdout
open(O + "/DIFF.patch", "w").write(d)
changed = []
for root, _, files in os.walk("twin"):
    for f in files:
        p = os.path.join(root, f); rel = os.path.relpath(p, "twin"); q = os.path.join("nas/twin", rel)
        if "__pycache__" in rel or rel.startswith("twin_info"): continue
        if not os.path.exists(q) or md5(q) != md5(p): changed.append("twin/" + rel)
for root, _, files in os.walk("exp/out"):
    for f in files:
        rel = os.path.relpath(os.path.join(root, f), "exp/out"); changed.append("isaac/" + rel)
for n, src in (("level1_r1", "z_nocar/level1"), ("level1_r2", "z_nocar2/level1"), ("level1_f2goal", "z_f2/level1"), ("start", "z_start")):
    shutil.copytree(src, f"{O}/results/{n}")
for g in ("gates.status", "rt.log"):
    shutil.copy("exp/" + g, f"{O}/results/{g}")
ic = [json.load(open(f"exp/ic_r{i}/isaac_check.json")) for i in (1, 2, 3)]
runs = []
for n in ("z_nocar", "z_nocar2"):
    l = json.load(open(n + "/level1/level1_result.json"))
    runs.append({"run": n, "pass": l.get("pass"), "stable": l.get("stable"), "finite": l.get("finite"), "joint_breaks": l.get("joint_breaks"),
                 "checks": f'{sum(1 for c in l["checks"] if c.get("pass"))}/{len(l["checks"])}', "unmeasurable": l.get("unmeasurable")})
s = json.load(open("z_start/measure_start.json")); ag = [c.get("agrees_with_holds_at_start") for c in s["checks"]]
gates = {"export": True, "roundtrip_ok": json.load(open("exp/out/roundtrip.json")).get("ok") is True,
         "isaac_strict_x3": all(x.get("strict_ok") and x.get("ok") for x in ic), "grain_ok": json.load(open("exp/out/grain_check.json")).get("ok") is True,
         "level1_x2": all(r["pass"] and r["stable"] and not r["joint_breaks"] for r in runs),
         "start_agreement": all(a is True for a in ag), "start_stable": s.get("stable") is True}
v = {"scene": S, "frozen_id": S, "agent": "fixer6b", "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "kind": "re-export with the deployed screw exporter (usd_export 01271686, roundtrip 3f7e7c80) of fixer2's staged twin (fixer1 screw retrofit + fixer2 half-lap/collider/fastener fixes)",
     "base_nas_path": f"/mnt/nas/Finished_Scenes/rss/{S}", "base_scene_usda_md5": md5("nas/isaac/scene.usda"), "scene_usda_md5": md5("exp/out/scene.usda"),
     "scene_changed": True, "changed_files": sorted(changed), "goal_files": ["goal_used.json"], "goal_md5": md5("goal_nocar.json"),
     "evaluator": {k: md5(os.path.expanduser("~/rss/isaac_doab/" + f))[:8] for k, f in (("doab_eval_md5", "doab_eval.py"), ("level1_md5", "level1.py"), ("measure_start_md5", "measure_start.py"))},
     "exporter": {"usd_export_md5": md5(os.path.expanduser("~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py"))[:8],
                  "roundtrip_md5": md5(os.path.expanduser("~/rss/rss_real2sim_pipeline/rss_isaac_export/roundtrip.py"))[:8]},
     "isaac_check": [{"ok": x.get("ok"), "strict_ok": x.get("strict_ok"), "max_rest_drift_m": x.get("max_rest_drift_m"), "mechanisms_ok": x.get("mechanisms_ok"), "joint_breaks": len(x.get("joint_break_events") or [])} for x in ic],
     "L1_runs": runs, "start": {"stable": s.get("stable"), "n": len(ag), "agree": ag.count(True)},
     "gates": gates, "verdict": "PASS" if all(gates.values()) else "FAIL"}
json.dump(v, open(O + "/VERIFY.json", "w"), indent=1)
print(v["verdict"], gates, len(changed), v["evaluator"], v["exporter"])
