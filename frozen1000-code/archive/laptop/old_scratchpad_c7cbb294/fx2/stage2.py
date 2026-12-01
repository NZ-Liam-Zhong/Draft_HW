"""stage2.py SID --fix "text" [--goal G] [--accept "basis"] [--extra k=json_file ...]
fixer2 staging: ~/rss/fixes2/SID/{shipped,staged,after} -> _pub -> gs://rss-frozen1000-sync/fixes_staged/SID/
DIFF.patch = whole-twin diff of staged/twin vs shipped/twin (shipped = current NAS copy). VERIFY.json from after/summary.json.
ACCEPTED only when every gate passes (isaac export gates, start agreement + stable, L1 pass + stable + no breaks)."""
import argparse, hashlib, json, shutil, subprocess, sys, datetime
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("sid"); ap.add_argument("--fix", required=True); ap.add_argument("--goal")
ap.add_argument("--accept"); ap.add_argument("--extra", action="append", default=[]); ap.add_argument("--base-path", required=True)
a = ap.parse_args()
D = Path.home() / "rss/fixes2" / a.sid; P = D / "_pub"; B = f"gs://rss-frozen1000-sync/fixes_staged/{a.sid}"
shutil.rmtree(P, ignore_errors=True); P.mkdir(parents=True)
ign = shutil.ignore_patterns("run", "__pycache__", "*.pyc", "lint.json")
shutil.copytree(D / "staged/twin", P / "staged_twin", ignore=ign)
shutil.copytree(D / "staged/isaac", P / "staged_isaac")
d = subprocess.run(["diff", "-ruN", "-x", "run", "-x", "__pycache__", "-x", "*.pyc", "-x", "twin_info.json", "-x", "lint.json",
                    str(D / "shipped/twin"), str(D / "staged/twin")], capture_output=True, text=True).stdout
(P / "DIFF.patch").write_text(d)
s = json.loads((D / "after/summary.json").read_text())
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
v = {"scene": a.sid, "agent": "fixer2", "date": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "base_nas_path": a.base_path, "base_twin_scene_sha256": sha(D / "shipped/twin/scene.py"),
     "staged_twin_scene_sha256": sha(D / "staged/twin/scene.py"), "staged_task_sha256": sha(D / "staged/twin/task.json"),
     "evaluator": {"doab_eval_md5": sha.__class__ and subprocess.run(["md5sum", str(Path.home() / "rss/isaac_doab/doab_eval.py")], capture_output=True, text=True).stdout[:8],
                   "level1_md5": subprocess.run(["md5sum", str(Path.home() / "rss/isaac_doab/level1.py")], capture_output=True, text=True).stdout[:8]},
     "reexport_after": s.get("reexport"), "start_after": s.get("start"), "L1_after": s.get("level1")}
ic = json.loads((D / "staged/isaac/isaac_check.json").read_text())
v["isaac_check"] = {k: ic.get(k) for k in ("ok", "strict_ok", "tolerance", "max_rope_drift_m", "rigid_ok", "deformables_ok", "mechanisms_ok")}
for e in a.extra:
    k, f = e.split("=", 1); v[k] = json.loads(Path(f).read_text())
r, st, l1 = s.get("reexport") or {}, s.get("start") or {}, s.get("level1") or {}
gates = {"export_gates": bool(r.get("validation_ok") and r.get("isaac_check_ok") and r.get("grain_check_ok")),
         "start_agreement": bool(st.get("start_agreement")), "start_stable": bool(st.get("stable")),
         "level1_pass": bool(l1.get("pass")), "level1_stable": bool(l1.get("stable")), "no_joint_breaks": not l1.get("joint_breaks")}
v["gates"] = gates; v["verdict"] = "PASS" if all(gates.values()) else "FAIL"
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
if a.goal:
    shutil.copy(a.goal, P / "goal_used.json")
(P / "results").mkdir()
for n in ("start", "level1"):
    if (D / "after" / n).exists():
        shutil.copytree(D / "after" / n, P / "results" / n, ignore=shutil.ignore_patterns("*.png", "*.mp4"))
for f in ("reexport.json", "summary.json"):
    if (D / "after" / f).exists(): shutil.copy(D / "after" / f, P / "results" / f)
subprocess.run(["gcloud", "storage", "rm", "-r", "-q", f"{B}/staged_twin", f"{B}/staged_isaac", f"{B}/results", f"{B}/as_doability", f"{B}/ACCEPTED"], capture_output=True)
subprocess.run(["gcloud", "storage", "rsync", "-r", "-q", str(P), B], check=True)
if a.accept and v["verdict"] == "PASS":
    (D / "ACCEPTED").write_text(f"ACCEPTED {v['date']} fixer2: {a.accept}\n")
    subprocess.run(["gcloud", "storage", "cp", "-q", str(D / "ACCEPTED"), f"{B}/ACCEPTED"], check=True)
print(v["verdict"], json.dumps(gates), B)
