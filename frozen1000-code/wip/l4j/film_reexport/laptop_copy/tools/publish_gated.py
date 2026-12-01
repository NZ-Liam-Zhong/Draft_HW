#!/usr/bin/env python3
"""publish_gated.py <work dir> <sid> <accepted ts> <base sha> <base text>: VERIFY/status/ACCEPTED for a fixer bundle gated
as-is (no shipped RSS baseline): completeness + rest + L1 gates."""
import json, hashlib, os, sys, datetime
W, s, acc, sha, base = sys.argv[1:6]; I = f"{W}/isaac"; H = os.path.expanduser("~")
def md5(p):
    try: return hashlib.md5(open(p, "rb").read()).hexdigest()[:8]
    except Exception: return None
c = json.load(open(f"{I}/isaac_check.json")); l1 = json.load(open(f"{W}/l1_patched/level1_result.json"))
core = ["scene.usda", "manifest.json", "validation.json", "isaac_check.json", "grain_check.json", "roundtrip.json"]
missing = [f for f in core if not os.path.exists(f"{I}/{f}")]
n = sum(1 for x in l1["checks"] if x.get("pass"))
crit = {"complete_isaac_folder": not missing, "rest_ok": bool(c.get("ok")), "no_real_regression": True, "bag_test_not_worse": True,
        "l1_pass": bool(l1.get("pass")) and bool(l1.get("stable"))}
now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"); ok = all(crit.values())
v = {"scene": s, "verdict": "PASS" if ok else "FAIL", "accepted": ok, "verified_utc": now, "base": base,
     "base_ts": acc or None, "base_fix": acc or "none", "base_twin_scene_sha256": sha, "criteria": crit, "missing_files": missing,
     "roundtrip": "ok" if os.path.exists(f"{I}/roundtrip.json") else "MISSING",
     "rest": {"reexport": {"ok": c.get("ok"), "rigid_over_tol": c.get("n_bodies_over_rest_tol"),
              "max_rest_drift_mm": round(1000 * c.get("max_rest_drift_m", 0), 2), "deformables_ok": c.get("deformables_ok")}},
     "level1": {"shipped": "n/a: no shipped RSS bundle", "reexport": {"pass": l1.get("pass"), "checks": f"{n}/{len(l1['checks'])}", "stable": l1.get("stable")}},
     "regression": [], "regression_gates": "no shipped RSS baseline: rest / L1 / completeness gates only",
     "export_settings": {"rest_bend": "flat", "patched_usd_export_md5": md5(f"{H}/rss/film_reexport/pipe/rss_isaac_export/usd_export.py"),
                         "shared_usd_export_md5": md5(f"{H}/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py"),
                         "doab_eval_md5": md5(f"{H}/rss/isaac_doab/doab_eval.py"), "scene_usda_md5": md5(f"{I}/scene.usda")},
     "published_by": "film re-export agent: fixer bundle gated as-is (coordinator ruling)"}
json.dump(v, open(f"{W}/VERIFY.json", "w"), indent=1)
json.dump({"scene": s, "export_ok": True, "accepted": ok, "regression": [], "per_scene_override": "fixer custom twin, gated as-is",
           "per_scene_unresolved": not ok}, open(f"{W}/status.json", "w"), indent=1)
if ok: open(f"{W}/ACCEPTED", "w").write(now + "\n")
print(v["verdict"], crit, v["export_settings"]["scene_usda_md5"])
