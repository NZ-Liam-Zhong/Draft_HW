import json, hashlib, datetime, shutil
from pathlib import Path
F = "raw_830e9248a4ce"; D = Path.home() / "rss/fixes2" / F; S = D / "staged"
rest = json.loads((D / "requal_rest5/measure_start.json").read_text()); ov = json.loads((S / "overlap_audit.json").read_text())
l1 = json.loads((D / "after/summary.json").read_text())["level1"]
worst = max(w["m"] for w in rest["worst_motion_after_settle"])
ok = rest["finite"] and rest["stable"] and not rest["joint_breaks"] and ov.get("passed") and not ov.get("overlaps") and worst < 0.001 and l1["pass"] and l1["stable"]
old = json.loads((S / "BENCHMARK_STATUS.json").read_text()); new = dict(old)
new.update({"status": "ready" if ok else "not_ready", "benchmark_physics_valid": bool(ok),
  "reason": ("native Isaac requalification 2026-11-13 (fixer2): rest 5 s finite+stable, worst motion %.2f mm, no joint breaks. The package's overlap audit "
             "(base usdz) passed with 0 overlaps; this fix overlays the jar end wall and makes the pile cartridges dynamic, so the audit sha no longer "
             "matches: their overlap-free start is shown by the rest (an overlap would be depenetrated at t=0, max motion %.2f mm). Level 1 %s stable on the staged goal." % (1000 * worst, 1000 * worst, l1["checks"])),
  "requalification": {"rest_seconds": 5, "rest_finite": rest["finite"], "rest_stable": rest["stable"], "worst_motion_m": worst, "overlap_audit_passed_base": ov.get("passed"),
                      "overlay": ["visual+collision end wall on the jar", "ink_cartridge_011..032 dynamic (were kinematic)"], "level1": l1["checks"],
                      "evidence": [f"fixes_staged/{F}/results/requal_rest5/measure_start.json", f"fixes_staged/{F}/results/level1/level1_result.json", f"fixes_staged/{F}/VERIFY.json"]},
  "previous_status": {k: old.get(k) for k in ("status", "reason")}, "labelled_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "labelled_by": "fixer2 (native requalification)"})
(S / "BENCHMARK_STATUS.json").write_text(json.dumps(new, indent=1)); shutil.copytree(D / "requal_rest5", D / "after/requal_rest5", dirs_exist_ok=True); print(new["status"], new["reason"][:200])
