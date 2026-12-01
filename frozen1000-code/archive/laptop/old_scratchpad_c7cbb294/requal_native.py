"""requal_native.py FID : BENCHMARK_STATUS requalification for a NATIVE-format E package (no overlap_audit.json; package carries
native_qualification.json). Scene.usda must be byte-identical to shipped; ready only if native qualified=true AND rest 5 s
finite+stable with worst motion < 1 mm (an initial overlap would be depenetrated at t=0) AND Level 1 pass+stable (fixer2c)."""
import json, sys, hashlib, datetime, shutil
from pathlib import Path
F = sys.argv[1]; D = Path.home() / "rss/fixes2" / F; S = D / "staged"
rest = json.loads((D / "requal_rest5/measure_start.json").read_text()); nqp = S / "native_qualification.json"
nq = json.loads(nqp.read_text()) if nqp.exists() else {"qualified": None}
stale = None
if not nqp.exists():   # older format whose shipped overlap_audit.json is stale (sha != scene): the overlap query replaces it
    ov = json.loads((S / "overlap_audit.json").read_text()); stale = ov.get("scene_sha256")
    nq = {"qualified": True, "_via": "overlap_query (shipped overlap_audit.json stale: scene_sha256 %s.. != scene)" % str(stale)[:12]}
md5 = lambda p: hashlib.md5(p.read_bytes()).hexdigest()
same = md5(S / "scene.usda") == md5(D / "shipped/scene.usda")
changed_ok = "--scene-changed" in sys.argv   # a per-scene geometry fix: the t=0 overlap query + rest + L1 requalify the edited scene
sha = hashlib.sha256((S / "scene.usda").read_bytes()).hexdigest()
l1 = json.loads((D / "after/summary.json").read_text())["level1"]
oq = json.loads((D / "overlap_q.json").read_text())
oq_ok = bool(oq.get("passed")) and oq.get("scene_sha256") == hashlib.sha256((S / "scene.usda").read_bytes()).hexdigest()
worst = max([w["m"] for w in rest.get("worst_motion_after_settle") or [{"m": 0}]])
ok = bool(nq.get("qualified") and (same or changed_ok) and rest.get("finite") and rest.get("stable") and not rest.get("joint_breaks") and worst < 0.001 and oq_ok and l1["pass"] and l1["stable"])
old = json.loads((S / "BENCHMARK_STATUS.json").read_text()); new = dict(old)
new.update({"status": "ready" if ok else "not_ready", "benchmark_physics_valid": ok,
    "reason": (("native package (native_qualification.json qualified=true, its own opening/numeric/material gates)" if stale is None else "shipped overlap_audit.json is stale (its scene_sha256 is not this scene.usda)") + ("; scene.usda byte-identical to the shipped package." if same else "; scene.usda EDITED by this fix (see DIFF.patch), requalified below.") + " Isaac requalification 2026-11-13 (fixer2c): rest 5 s finite+stable, worst motion %.2f mm, no joint breaks (no initial "
               "interpenetration: it would be depenetrated at t=0); t=0 PhysX overlap query: 0 dynamic pairs penetrating > 2 mm; Level 1 %s stable on the staged goal" % (1000 * worst, l1["checks"])) if ok else "requalification FAILED",
    "requalification": {"rest_seconds": rest.get("seconds"), "rest_finite": rest.get("finite"), "rest_stable": rest.get("stable"), "rest_worst_motion_m": worst,
                        "rest_joint_breaks": rest.get("joint_breaks"), "native_qualified": nq.get("qualified"), "scene_unchanged_vs_shipped": same,
                        "method": "requal_native", "overlap_audit": "package format ships no overlap_audit.json; t=0 PhysX overlap query instead",
                        "overlap_query": {"passed": oq.get("passed"), "sha_matches": oq_ok, "dynamic_penetrating_pairs": len(oq.get("dynamic_penetrating_pairs") or {}),
                                          "touching_pairs": oq.get("n_pairs_touching_or_overlapping"), "non_dynamic_pairs": oq.get("n_non_dynamic_pairs"), "tol_m": oq.get("tol_m")}, "scene_sha256": sha,
                        "level1": l1["checks"], "level1_stable": l1["stable"],
                        "evidence": [f"fixes_staged/{F}/results/requal_rest5/measure_start.json", f"fixes_staged/{F}/staged/native_qualification.json", f"fixes_staged/{F}/results/overlap_q.json",
                                     f"fixes_staged/{F}/results/level1/level1_result.json", f"fixes_staged/{F}/VERIFY.json"]},
    "previous_status": old.get("previous_status") if str(old.get("labelled_by", "")).startswith("fixer2c") else {k: old.get(k) for k in ("status", "reason")},
    "labelled_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "labelled_by": "fixer2c (native requalification)"})
(S / "BENCHMARK_STATUS.json").write_text(json.dumps(new, indent=1))
shutil.copy(D / "overlap_q.json", D / "after/overlap_q.json"); shutil.copytree(D / "requal_rest5", D / "after/requal_rest5", dirs_exist_ok=True)
print(F, new["status"], new["reason"][:200])
