"""estage.py FID PKG --fix TEXT --goal G [--accept BASIS] : stage an E-package fix (fixer2). Layout as round 4:
shipped/ (= NAS package files), staged/ (same + staged/doab/), DIFF.patch (staged/doab vs the previous conversion in
~/rss/fixes/E_pkgs/PKG/doab), FIX.md, VERIFY.json, goal_used.json, results/, ACCEPTED when every gate passes."""
import argparse, datetime, hashlib, json, shutil, subprocess
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("fid"); ap.add_argument("pkg"); ap.add_argument("--fix", required=True)
ap.add_argument("--goal", required=True); ap.add_argument("--accept"); ap.add_argument("--nas", required=True); ap.add_argument("--nas-md5", required=True)
a = ap.parse_args()
D = Path.home() / "rss/fixes2" / a.fid; P = D / "_pub"; B = f"gs://rss-frozen1000-sync/fixes_staged/{a.fid}"
shutil.rmtree(P, ignore_errors=True); P.mkdir(parents=True)
shutil.copytree(D / "shipped", P / "shipped"); shutil.copytree(D / "staged", P / "staged")
prev = Path.home() / "rss/fixes/E_pkgs" / a.pkg / "doab"
d = subprocess.run(["diff", "-ruN", "-x", "convert*.log", "-x", "goal_c*.json", str(prev), str(D / "staged/doab")], capture_output=True, text=True).stdout
(P / "DIFF.patch").write_text(d)
s = json.loads((D / "after/summary.json").read_text())
md5 = lambda p: hashlib.md5(Path(p).read_bytes()).hexdigest()
st, l1 = s.get("start") or {}, s.get("level1") or {}
gates = {"start_agreement": bool(st.get("start_agreement")), "start_stable": bool(st.get("stable")), "level1_pass": bool(l1.get("pass")),
         "level1_stable": bool(l1.get("stable")), "no_joint_breaks": not l1.get("joint_breaks"),
         "package_unchanged_vs_nas": md5(D / "staged/scene.usda") == md5(D / "shipped/scene.usda") == a.nas_md5}
v = {"scene": a.pkg, "frozen_id": a.fid, "agent": "fixer2", "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "base_nas_path": a.nas, "scene_usda_md5": md5(D / "staged/scene.usda"),
     "evaluator": {"doab_eval_md5": md5(Path.home() / "rss/isaac_doab/doab_eval.py")[:8], "level1_md5": md5(Path.home() / "rss/isaac_doab/level1.py")[:8]},
     "start_after": st, "L1_after": l1, "gates": gates}
tk = json.loads((D / "staged/doab/task_rss.json").read_text())
cov = tk.get("native_coverage_fixer2")
if cov:
    v["native_coverage"] = cov
    v["excluded_actor_clause"] = {k: c for k, c in cov.items() if c.startswith("excluded_actor_clause")}
    v["checks_cover_all_native_predicates"] = all(c and (c.startswith("excluded_actor_clause") or "check" in c) for c in cov.values())
    gates["checks_cover_all_native_predicates"] = v["checks_cover_all_native_predicates"]
v["verdict"] = "PASS" if all(gates.values()) else "FAIL"
import os as _os
_LIB = {"rod_entity": "robosimstudio/robosimstudio_materials/rod/entity.py", "superdex_bridge": "robosimstudio/robosimstudio/engines/superdex/bridge.py",
        "core_mechanisms": "robosimstudio/robosimstudio/core/mechanisms.py", "bag": "robosimstudio/robosimstudio_materials/bag.py",
        "usd_export": "rss_real2sim_pipeline/rss_isaac_export/usd_export.py", "latch_runtime": "rss_real2sim_pipeline/rss_isaac_export/latch_runtime.py",
        "doab_eval": "isaac_doab/doab_eval.py", "level1": "isaac_doab/level1.py", "measure_start": "isaac_doab/measure_start.py",
        "mech_runtime": "isaac_doab/level2/mech_runtime.py", "convert_eval": "fixes/_exporter/convert_eval_r4.py",
        "rigid_entity": "robosimstudio/robosimstudio/domains/rigid/entity.py", "scene_mechanisms": "robosimstudio/robosimstudio/scene/mechanisms.py"}
v["library_md5"] = {k: (hashlib.md5(open(_os.path.expanduser("~/rss/" + r), "rb").read()).hexdigest()[:8] if _os.path.exists(_os.path.expanduser("~/rss/" + r)) else None) for k, r in _LIB.items()}
(P / "VERIFY.json").write_text(json.dumps(v, indent=1, default=str))
(P / "FIX.md").write_text(a.fix.rstrip() + f"\n\nVerdict (fixer2, {v['date']}): {v['verdict']} {json.dumps(gates)}\n")
shutil.copy(a.goal, P / "goal_used.json")
(P / "results").mkdir()
for n in ("start", "level1", "requal_rest5"):
    if (D / "after" / n).exists(): shutil.copytree(D / "after" / n, P / "results" / n, ignore=shutil.ignore_patterns("*.png", "*.mp4"))
subprocess.run(["gcloud", "storage", "rm", "-r", "-q", f"{B}/staged", f"{B}/shipped", f"{B}/results", f"{B}/doab", f"{B}/ACCEPTED"], capture_output=True)
subprocess.run(["gcloud", "storage", "rsync", "-r", "-q", str(P), B], check=True)
if a.accept and v["verdict"] == "PASS":
    (D / "ACCEPTED").write_text(f"ACCEPTED {v['date']} fixer2: {a.accept}\n")
    subprocess.run(["gcloud", "storage", "cp", "-q", str(D / "ACCEPTED"), f"{B}/ACCEPTED"], check=True)
print(v["verdict"], json.dumps(gates), B)
