import json, sys, hashlib, datetime, shutil
from pathlib import Path
F = sys.argv[1]; D = Path.home() / "rss/fixes2" / F; S = D / "staged"
rest = json.loads((D / "requal_rest5/measure_start.json").read_text()); ov = json.loads((S / "overlap_audit.json").read_text())
sha = hashlib.sha256((S / "scene.usda").read_bytes()).hexdigest()
l1 = json.loads((D / "after/summary.json").read_text())["level1"]
ok = rest.get("finite") and rest.get("stable") and not rest.get("joint_breaks") and ov.get("passed") and not ov.get("overlaps") and ov.get("scene_sha256") == sha and l1["pass"] and l1["stable"]
old = json.loads((S / "BENCHMARK_STATUS.json").read_text())
new = dict(old)
new.update({"status": "ready" if ok else "not_ready", "benchmark_physics_valid": bool(ok),
    "reason": ("native Isaac requalification 2026-11-13 (fixer2): rest 5 s finite+stable, worst motion %.4f m, no joint breaks; "
               "overlap audit passed (0 dynamic overlaps; audit scene_sha256 == staged scene.usda); Level 1 %s stable on the staged goal" %
               (max([w["m"] for w in rest.get("worst_motion_after_settle") or [{"m": 0}]]), l1["checks"])) if ok else "requalification FAILED",
    "requalification": {"rest_seconds": rest.get("seconds"), "rest_finite": rest.get("finite"), "rest_stable": rest.get("stable"),
                        "rest_joint_breaks": rest.get("joint_breaks"), "overlap_audit_passed": ov.get("passed"), "overlaps": len(ov.get("overlaps") or []),
                        "overlap_static_pairs_filtered": len(ov.get("static_pairs_filtered") or []), "scene_sha256": sha,
                        "level1": l1["checks"], "level1_stable": l1["stable"],
                        "evidence": [f"fixes_staged/{F}/results/requal_rest5/measure_start.json", f"fixes_staged/{F}/staged/overlap_audit.json",
                                     f"fixes_staged/{F}/results/level1/level1_result.json", f"fixes_staged/{F}/VERIFY.json"]},
    "previous_status": {k: old.get(k) for k in ("status", "reason")},
    "labelled_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "labelled_by": "fixer2 (native requalification)"})
(S / "BENCHMARK_STATUS.json").write_text(json.dumps(new, indent=1))
shutil.copytree(D / "requal_rest5", D / "after/requal_rest5", dirs_exist_ok=True)
print(F, new["status"], new["reason"])
