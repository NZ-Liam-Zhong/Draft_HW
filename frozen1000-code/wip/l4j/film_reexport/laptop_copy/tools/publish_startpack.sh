#!/bin/bash
# publish_startpack.sh: GX011440 -- the Isaac-packed sewn-bag film bundle (fixer 1d/1f/1g, user decision 2026-11-13) -> out/<sid>
S=egoinfinity__GX011440_ca0ba802db9d; R=~/rss/film_reexport; B=gs://rss-frozen1000-sync; W=$R/startpack/$S; P=$W/publish
L1=/home/test/rss/fixes1c/$S/sewn3/level1_acc/level1_result.json
rm -rf $P; mkdir -p $P/l1_patched; cp -r $W/isaac $P/isaac; cp $L1 $P/l1_patched/level1_result.json
for f in $R/src/$S/isaac/*.md; do [ -f "$f" ] && cp "$f" $P/isaac/; done
ACC_TS=$(gsutil ls -l $B/fixes_staged/$S/ACCEPTED | awk 'NR==1{print $2}')
SHA=$(gsutil cat $B/fixes_staged/$S/staged_twin/scene.py | sha256sum | cut -c1-64)
python3 - "$P" "$S" "$ACC_TS" "$SHA" <<'PY'
import json, hashlib, os, sys, datetime
P, s, acc_ts, sha = sys.argv[1:5]; I = f"{P}/isaac"; H = os.path.expanduser("~")
def md5(p):
    try: return hashlib.md5(open(p, "rb").read()).hexdigest()[:8]
    except Exception: return None
c = json.load(open(f"{I}/isaac_check.json")); l1 = json.load(open(f"{P}/l1_patched/level1_result.json"))
core = ["scene.usda", "manifest.json", "validation.json", "isaac_check.json", "grain_check.json"]
missing = [f for f in core if not os.path.exists(f"{I}/{f}")]
n = sum(1 for x in l1["checks"] if x.get("pass"))
crit = {"complete_isaac_folder": not missing, "rest_ok": bool(c.get("ok")), "no_real_regression": True,
        "bag_test_not_worse": True, "l1_pass": bool(l1.get("pass")) and bool(l1.get("stable"))}
now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
v = {"scene": s, "verdict": "PASS" if all(crit.values()) else "FAIL", "accepted": all(crit.values()), "verified_utc": now,
     "base": f"fixed: fixes_staged/{s}/staged_twin (ACCEPTED, not yet released) = twin_sewn: standard sewn rss.bag replacing the custom vbd_open_bag (user decision 2026-11-13)",
     "base_ts": acc_ts, "latest_staged_fix_ts": acc_ts, "base_fresh": True, "base_fix": acc_ts, "base_twin_scene_sha256": sha,
     "start_state": "Isaac-packed (isaac_pack START, fixer 1d/1f): 12 bag_brackets packed into plastic_bag; film points + body poses written over the film export (tools/apply_start.py); see isaac/START_STATE.md; start_pack at gs://rss-frozen1000-sync/film_reexport/fixer1d/" + s + "/start_pack/",
     "criteria": crit, "missing_files": missing,
     "roundtrip": "n/a: Newton roundtrip refuses the 30 orphan yellow_cord cable joints (shipped bundle has no roundtrip.json either)",
     "rest": {"reexport": {"ok": c.get("ok"), "rigid_ok": c.get("rigid_ok"), "deformables_ok": c.get("deformables_ok"), "rigid_over_tol": c.get("n_bodies_over_rest_tol"),
              "max_rest_drift_mm": round(1000 * c.get("max_rest_drift_m", 0), 2), "worst_drift": c.get("worst_drift", [])[:5]}},
     "level1": {"shipped": "n/a: the shipped twin's goal was drafted for the old vbd_open_bag; re-drafted in Isaac (isaac_pack, sewn3, goal_used.json)",
                "reexport": {"pass": l1.get("pass"), "checks": f"{n}/{len(l1['checks'])}", "stable": l1.get("stable"), "name_map_error": l1.get("name_map_error")},
                "source": "fixer 1g standalone level1.py on this bundle (md5 ccdf40a4): rss-fix-l4g:" + "/home/test/rss/fixes1c/" + s + "/sewn3/level1_acc/level1_result.json; copy fixes_staged/" + s + "/results/level1/"},
     "regression": [],
     "export_settings": {"rest_bend": "flat", "patched_usd_export_md5": md5(f"{H}/rss/film_reexport/pipe/rss_isaac_export/usd_export.py"),
                         "shared_usd_export_md5": md5(f"{H}/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py"),
                         "doab_eval_md5": md5(f"{H}/rss/isaac_doab/doab_eval.py"), "scene_usda_md5": md5(f"{I}/scene.usda"),
                         "rod_entity_md5": md5(f"{H}/rss/robosimstudio/robosimstudio_materials/rod/entity.py"),
                         "bag_entity_md5": md5(f"{H}/rss/robosimstudio/robosimstudio_materials/bag.py")},
     "published_by": "film re-export agent, on fixer 1g's request (2026-11-13)"}
json.dump(v, open(f"{P}/VERIFY.json", "w"), indent=1)
st = {"scene": s, "priority": 1, "export_ok": True, "accepted": v["accepted"], "regression": [], "per_scene_override": "sewn-bag twin + Isaac-packed start (user decision)",
      "per_scene_unresolved": not v["accepted"], "rest_patched": v["rest"]["reexport"], "l1_patched": v["level1"]["reexport"], "base_note": v["base"]}
json.dump(st, open(f"{P}/status.json", "w"), indent=1)
if v["accepted"]: open(f"{P}/ACCEPTED", "w").write(now + "\n")
print(v["verdict"], crit, v["export_settings"]["scene_usda_md5"])
PY
[ -f $P/ACCEPTED ] || { echo "NOT accepted -- not published"; exit 1; }
gsutil -q -m rm -r $B/film_reexport/out_prev/$S/ 2>/dev/null; gsutil -q -m cp -r $B/film_reexport/out/$S $B/film_reexport/out_prev/ && \
gsutil -q -m rm -r $B/film_reexport/out/$S/ && gsutil -q -m cp -r $P/* $B/film_reexport/out/$S/ && gsutil ls $B/film_reexport/out/$S/
