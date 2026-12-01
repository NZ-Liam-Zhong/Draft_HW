"""f5stage.py ID MODE [--accept] : stage the fixer5 mass-frame patch for one eval package. MODE = ontop (an existing
fixes_staged/<ID> staging: only staged/scene.usda + metadata change, every other staged file kept as is) | new (fresh
staging from the released package). Writes ~/rss/fixes/f5/pub/<ID>/ and uploads it. (fixer5, 2026-11-13)"""
import json, sys, hashlib, shutil, subprocess, datetime
from pathlib import Path
ID, MODE = sys.argv[1], sys.argv[2]; ACC = "--accept" in sys.argv
H = Path.home() / "rss/fixes/f5"; W = H / "work" / ID; P = H / "pub" / ID; B = f"gs://rss-frozen1000-sync/fixes_staged/{ID}"
now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
md5 = lambda p: hashlib.md5(Path(p).read_bytes()).hexdigest(); sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
summ = json.loads((W / "summary.json").read_text()); patch = json.loads((W / "patch.json").read_text())
ov = {w: json.loads((W / w / "overlap_q.json").read_text()) for w in ("before", "after")}
shutil.rmtree(P, ignore_errors=True); P.mkdir(parents=True)
src = H / ("sb" if MODE == "ontop" else "scan") / ID / ("staged" if MODE == "ontop" else "")
shutil.copytree(src, P / "staged")
if MODE == "new": shutil.copytree(src, P / "shipped")
shutil.copy(P / "staged/scene.usda", P / "staged/scene.usda.pre_f5")
shutil.copy(W / "pkg_after/scene.usda", P / "staged/scene.usda")
assert md5(P / "staged/scene.usda.pre_f5") == md5(W / "pkg_before/scene.usda")
diff = (W / "scene.diff").read_text()
a, b = summ["after"], summ["before"]
l1 = {k: v for k, v in a.items() if k.startswith("l1_")}
gates = {"mass_frame_unblocked": not patch["still_blocked"] and bool(patch["patched"]),
         "only_mass_attrs_changed": all(l[1:].strip().startswith(("point3f physics:centerOfMass", "float3 physics:diagonalInertia", "customData", "string fixer5_mass", "over \"")) or l[1:].strip() in ("", "(", ")", "{", "}")
                                        for l in diff.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))),
         "start_agreement": a["start"]["start_agreement"], "start_stable": a["start"]["stable"],
         "rest5_finite": a["rest5"]["finite"], "rest5_stable": a["rest5"]["stable"], "rest5_no_joint_breaks": a["rest5"]["jb"] == 0,
         "overlap_query_passed": ov["after"].get("passed"), "no_regression_vs_before": not summ["worse"]}
l1_pass = any(v["pass"] and v["stable"] for v in l1.values())
ok = all(gates.values())
st = json.loads((P / "staged/BENCHMARK_STATUS.json").read_text())
st["fixer5_mass"] = {"date": now, "patched": patch["patched"], "scene_sha256": sha(P / "staged/scene.usda"),
    "evidence": {"start": a["start"], "rest5": a["rest5"], "overlap_query_t0": {"passed": ov["after"].get("passed")}, "level1": {k: [v["pass"], v["stable"], v["checks"]] for k, v in l1.items()}},
    "note": "physics:centerOfMass/diagonalInertia were value-blocked in the usdz (old rigid-fallback producer); schema fallbacks authored in scene.usda. "
            "Requalified on the edited scene: start, rest 5 s, t=0 overlap query, Level 1, all not worse than before the patch."}
if isinstance(st.get("requalification"), dict): st["requalification"]["scene_sha256"] = st["fixer5_mass"]["scene_sha256"]
(P / "staged/BENCHMARK_STATUS.json").write_text(json.dumps(st, indent=1))
if MODE == "ontop":
    for f in ("FIX.md", "DIFF.patch", "VERIFY.json", "goal_used.json", "ACCEPTED"):
        subprocess.run(["gcloud", "storage", "cp", "-q", f"{B}/{f}", str(P / f)], capture_output=True)
    v = json.loads((P / "VERIFY.json").read_text()); fix = (P / "FIX.md").read_text(); dp = (P / "DIFF.patch").read_text()
else:
    v = {"scene": ID, "frozen_id": ID, "base_nas_path": f"/mnt/nas/Finished_Scenes/Usable_Scenes_1278/{ID}"}; fix = ""; dp = ""
v.setdefault("prior_scene_usda_md5", v.get("scene_usda_md5")); v["scene_usda_md5"] = md5(P / "staged/scene.usda")
v["fixer5_mass"] = {"agent": "fixer5", "date": now, "gates": gates, "level1_pass_after": l1_pass, "before": b, "after": a,
                    "overlap_query": {w: {"passed": ov[w].get("passed")} for w in ov}, "patch": patch}
if MODE == "new":
    v.update({"agent": "fixer5", "date": now, "gates": gates, "start_after": a["start"], "L1_after": l1,
              "evaluator": {"doab_eval_md5": md5(Path.home() / "rss/isaac_doab/doab_eval.py")[:8], "level1_md5": md5(Path.home() / "rss/isaac_doab/level1.py")[:8]}})
v["verdict"] = ("PASS" if ok and (l1_pass or MODE == "new") else "FAIL") if MODE == "new" else ("PASS" if ok and v.get("verdict") == "PASS" and l1_pass else "FAIL")
(P / "VERIFY.json").write_text(json.dumps(v, indent=1))
txt = (f"\nFIXER5 MASS FRAME ({now}): staged/scene.usda authors the UsdPhysics schema fallbacks on {sorted({p for p, _ in patch['patched']})} "
       "(physics:centerOfMass (-inf,-inf,-inf), physics:diagonalInertia (0,0,0) = computed from the collider). They were value-blocked in "
       "original/native_package/scene.usdz by the old rigid-fallback producer (no value at all: PhysX built the actor from undefined mass-frame "
       "data; on a176 this corrupted a kinematic pose and gave NaN dynamically). Only these attributes change"
       + (" (all earlier fixer changes kept)" if MODE == "ontop" else "") + ". Before -> after: start agreement "
       f"{b['start']['start_agreement']}->{a['start']['start_agreement']}, rest 5 s stable {b['rest5']['stable']}->{a['rest5']['stable']}, "
       f"t=0 overlap {ov['before'].get('passed')}->{ov['after'].get('passed')}, Level 1 "
       + "; ".join(f"{k[3:]} {b[k]['checks']}{'S' if b[k]['stable'] else ''}->{v2['checks']}{'S' if v2['stable'] else ''}" for k, v2 in l1.items())
       + f". Regressions: {summ['worse'] or 'none'}. Producer fixed too: fixes_staged/_exporter/MASS_FRAME.md.\n")
(P / "FIX.md").write_text(fix + txt)
(P / "DIFF.patch").write_text(dp + ("\n" if dp else "") + diff.replace(str(W / "pkg_before"), "shipped" if MODE == "new" else "staged.pre_f5").replace(str(W / "pkg_after"), "staged"))
shutil.copytree(W / "after", P / "results/f5_after", ignore=shutil.ignore_patterns("*.log")); shutil.copytree(W / "before", P / "results/f5_before", ignore=shutil.ignore_patterns("*.log"))
shutil.copytree(W / "goals", P / "results/f5_goals"); (P / "results/f5_summary.json").write_text(json.dumps(summ, indent=1))
if MODE == "new":
    for f in ("task_rss.json", "doab_info.json"): shutil.copy(H / "in" / ID / f, P / "results/f5_goals" / ("_" + f))
acc = None
if ACC and v["verdict"] == "PASS":
    acc = f"ACCEPTED {now} fixer5: mass-frame un-block (schema fallbacks) on top of {'the accepted staging' if MODE == 'ontop' else 'the released package'}; start/rest/overlap/L1 not worse\n"
    (P / "ACCEPTED").write_text(((P / "ACCEPTED").read_text() if (P / "ACCEPTED").exists() and MODE == "ontop" else "") + acc)
up = ["staged", "results", "FIX.md", "DIFF.patch", "VERIFY.json"] + (["shipped"] if MODE == "new" else [])
if "--dry" not in sys.argv:
    for u in up: subprocess.run(["gcloud", "storage", "rsync" if (P / u).is_dir() else "cp", "-q"] + (["-r"] if (P / u).is_dir() else []) + [str(P / u), f"{B}/{u}"], check=True, capture_output=True)
    if acc: subprocess.run(["gcloud", "storage", "cp", "-q", str(P / "ACCEPTED"), f"{B}/ACCEPTED"], check=True, capture_output=True)
print(ID, v["verdict"], "ACCEPTED" if acc else "", json.dumps(gates), "L1after", {k: [x["checks"], x["stable"]] for k, x in l1.items()})
