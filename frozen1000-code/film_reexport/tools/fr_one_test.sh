#!/bin/bash
# fr_one.sh <sid> <priority> : STAGED film re-export of one scene (never touches shipped bundles / NAS / to_gcp).
# src  : gs://rss-frozen1000-sync/film_reexport/src/<sid>/{isaac,twin}   (the shipped export + its twin)
# out  : gs://rss-frozen1000-sync/film_reexport/out/<sid>/isaac/  COMPLETE export as the runner writes it (scene.usda,
#        manifest.json, textures/, validation, roundtrip, isaac_check, grain_check) -- a drop-in for the shipped isaac/
#        gs://.../out/<sid>/  test artifacts, status.json, VERIFY.json, and ACCEPTED when VERIFY passes
# 1 export with the patched exporter (soft_contact.patch; RSS_SOFT_CAP / RSS_SOFT_UNCAP from the environment)
# 2 Isaac rest check (production isaac_check.py) on it; baseline = the shipped isaac_check.json
# 3 film_into scenes: bag drop test (first item->bag pair, one item) on shipped and patched; L1 saved goal if any
S=$1; PRI=$2; R=~/rss/film_reexport; T=$R/tools; B=gs://rss-frozen1000-sync/film_reexport
SRC=$R/src/$S; TOP=$R/out/$S; OUT=$TOP/isaac; LOG=$R/logs/$S; mkdir -p $SRC $LOG; rm -rf $TOP; mkdir -p $TOP; rm -f $LOG/INFRA
gsutil -q -m rm -r $B/verify_test/$S/ > /dev/null 2>&1
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
# evaluator G retries a timed-out pose map only on a LATER call; one replay per bundle here, so give it 600 s up front
export DOAB_POSE_MAP_TIMEOUT_S=${DOAB_POSE_MAP_TIMEOUT_S:-600}
# local src cache must equal the bucket src (B/src swaps, e.g. z140 23:04Z): refetch when scene.py md5 differs
_bm=$(gsutil ls -L $B/src/$S/twin/scene.py 2>/dev/null | awk '/Hash \(md5\)/{print $3}' | base64 -d 2>/dev/null | od -An -tx1 | tr -d ' \n')
if [ -f $SRC/twin/scene.py ] && [ -n "$_bm" ] && [ "$(md5sum < $SRC/twin/scene.py | cut -c1-32)" != "$_bm" ]; then rm -rf $SRC.stale_$$; mv $SRC $SRC.stale_$$; mkdir -p $SRC; echo "stale local src moved to $SRC.stale_$$" >> $LOG/fetch.log; fi
[ -f $SRC/twin/scene.py ] || gsutil -q -m cp -r $B/src/$S/isaac $B/src/$S/twin $SRC/ > $LOG/fetch.log 2>&1
gsutil -q cp $B/src/$S/BASE $SRC/BASE >> $LOG/fetch.log 2>&1 || rm -f $SRC/BASE
# twins built on AutoDL keep absolute paths to their own folder in assets/*.json (977511c0's collision_paths.json):
# point them at this copy of the twin (only our src cache is edited)
for j in $SRC/twin/assets/*.json; do [ -f "$j" ] && grep -q '/twins/' "$j" && sed -i -E "s#\"/[^\"]*/twins/[^/\"]*/#\"$SRC/twin/#g" "$j"; done
# a scene with a staged (accepted, unreleased) fix is re-exported from the FIXED twin, so the film export keeps the fix;
# a released fix is already in the NAS twin the source was uploaded from (src/<sid>/BASE says so)
TWIN=$SRC/twin; BASE_NOTE=original
[ -f $SRC/BASE ] && BASE_NOTE="fixed: $(cat $SRC/BASE)"
FSD=${FR_FS_DIR:-$S}   # fixes_staged dir of the scene's ACCEPTED fix (sid or sid__<fixer>; live_one.sh picks it)
if gsutil -q stat gs://rss-frozen1000-sync/fixes_staged/$FSD/ACCEPTED 2>/dev/null && gsutil ls gs://rss-frozen1000-sync/fixes_staged/$FSD/staged_twin/ 2>/dev/null | grep -q .; then   # goal-only fixes (no staged_twin) keep the src twin
  rm -rf $SRC/fixed_twin; mkdir -p $SRC/fixed_twin
  # staged_twin holds only the files the fix changed: overlay them on the full twin (assets, helper modules)
  cp -r $SRC/twin/. $SRC/fixed_twin/
  gsutil -q -m cp -r "gs://rss-frozen1000-sync/fixes_staged/$FSD/staged_twin/*" $SRC/fixed_twin/ >> $LOG/fetch.log 2>&1
  if [ -f $SRC/fixed_twin/scene.py ]; then TWIN=$SRC/fixed_twin; BASE_NOTE="fixed: fixes_staged/$FSD/staged_twin (ACCEPTED, not yet released)"; fi
fi
# a fixer's full replacement twin (FR_TWIN_URL = gs://.../twin, e.g. fixer 1k's widened zip bags for 91ab9c25)
if [ -n "$FR_TWIN_URL" ]; then
  rm -rf $SRC/fixed_twin; mkdir -p $SRC/fixed_twin
  gsutil -q -m cp -r "$FR_TWIN_URL/*" $SRC/fixed_twin/ >> $LOG/fetch.log 2>&1
  if [ -f $SRC/fixed_twin/scene.py ]; then TWIN=$SRC/fixed_twin; BASE_NOTE="custom twin: $FR_TWIN_URL"; else echo "FR_TWIN_URL has no scene.py" > $LOG/INFRA; exit 3; fi
fi
# recorded per-scene exporter overrides (tools/per_scene_overrides.tsv: sid <TAB> VAR=value ... <TAB> reason)
while IFS=$'\t' read -r _s _kv _why; do [ "$_s" = "$S" ] && for _x in $_kv; do export "$_x"; done; done < $T/per_scene_overrides.tsv 2>/dev/null
echo "$BASE_NOTE" > $LOG/base_note.txt
# base freshness: the time of the fix this export is based on (staged ACCEPTED time / NAS release time / none)
BASE_TS=""
if [ "$TWIN" = "$SRC/fixed_twin" ]; then BASE_TS=$(gsutil ls -l gs://rss-frozen1000-sync/fixes_staged/$FSD/ACCEPTED 2>/dev/null | awk 'NR==1{print $2}')
elif gsutil -q stat gs://rss-frozen1000-sync/fixes_staged/$FSD/ACCEPTED 2>/dev/null; then   # goal-only fix: twin unchanged, export is current with it
  BASE_TS=$(gsutil ls -l gs://rss-frozen1000-sync/fixes_staged/$FSD/ACCEPTED 2>/dev/null | awk 'NR==1{print $2}'); echo "$BASE_NOTE (fixes_staged/$FSD is goal-only: twin unchanged)" > $LOG/base_note.txt
elif [ -f $SRC/BASE ]; then BASE_TS=$(grep -oE "20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9:]{8}[-+Z0-9:]*" $SRC/BASE | head -1); fi
echo "$BASE_TS" > $LOG/base_ts.txt
# bag-family rule (coordinator, 2026-11-13): a task that checks a seal or a containment INTO a bag exports with the
# twin's own flat rest bend (folded rest shapes throw packed bags: d678, b0d62); an explicit RSS_FR_REST_BEND wins
REST_RULE="auto (fold rule)"
if [ -z "$RSS_FR_REST_BEND" ] && [ "$(python3 $T/bag_family.py $TWIN)" = yes ]; then export RSS_FR_REST_BEND=flat; REST_RULE="flat (bag-family rule)"; fi
[ -n "$RSS_FR_REST_BEND" ] && [ "$REST_RULE" = "auto (fold rule)" ] && REST_RULE="$RSS_FR_REST_BEND (per-scene setting)"
echo "$REST_RULE" > $LOG/rest_rule.txt
sha256sum $TWIN/scene.py | cut -c1-64 > $LOG/base_twin_sha.txt
md5sum < $SRC/twin/scene.py | cut -c1-32 > $LOG/src_md5.txt; echo "$FSD" > $LOG/fs_dir.txt
st() { python3 - "$@" <<'P'
import json, sys
def J(p):
    try: return json.load(open(p))
    except Exception: return None
def rest(r):
    if not r: return None
    d = r.get("deformables") or []
    return {"ok": r.get("ok"), "deformables_ok": r.get("deformables_ok"), "rigid_over_tol": r.get("n_bodies_over_rest_tol"), "max_rest_drift_mm": round(1000 * (r.get("max_rest_drift_m") or 0), 2),
            "soft_peak_mm": round(1000 * max([x.get("peak_point_motion_m") or 0 for x in d] or [0]), 1)}
def bag(r):
    if not r: return None
    out = {}
    for k, x in (r.get("pairs") or {}).items():
        e = x.get("end") or {}
        if not e: out[k] = x.get("verdict"); continue
        b, lo, hi = e.get("item_bottom"), e.get("film_under_min"), e.get("film_under_max")
        out[k] = x.get("verdict") if lo is None else ("UNDER" if lo > b else "on_top" if hi <= b + 0.001 else "between")
    return out or r.get("error")
def L1C(r): return (r.get("checks") or []) if isinstance(r, dict) else []
def L1E(r):  # L1 result without a checks list = errored/unmeasurable run (e.g. base film lacks a prim the fix adds)
    if not isinstance(r, dict) or r.get("checks"): return None
    return str(r.get("error") or r.get("verdict") or "no checks in level1_result")[:300]
def L1S(r):
    if not r: return r
    d = {"pass": r.get("pass"), "checks": f"{sum(1 for c in L1C(r) if c.get('pass'))}/{len(L1C(r))}"}
    if L1E(r): d["error"] = L1E(r)
    return d
s, pri, out, src = sys.argv[1:5]
I = f"{out}/isaac"
res = {"scene": s, "priority": int(pri), "export_ok": bool(J(f"{I}/validation.json") and J(f"{I}/validation.json").get("ok")),
       "export_exit": open(f"{out}/../../logs/{s}/export.exit").read().strip() if __import__("os").path.exists(f"{out}/../../logs/{s}/export.exit") else None,
       "counts": {k: v for k, v in ((J(f"{I}/manifest.json") or {}).get("counts") or {}).items() if "depen" in k or "fold" in k or "soft_rest" in k or "light" in k},
       "rest_base": rest(J(f"{src}/isaac/isaac_check.json")), "rest_patched": rest(J(f"{I}/isaac_check.json")),
       "bag_base": bag(J(f"{out}/bag_base_drop.json")), "bag_patched": bag(J(f"{out}/bag_patched_drop.json")),
       "l1_base": L1S(J(f"{out}/l1_base/level1_result.json")),
       "l1_patched": L1S(J(f"{out}/l1_patched/level1_result.json"))}
rb, rp = res["rest_base"] or {}, res["rest_patched"] or {}
reg = []
if rb.get("ok") and rp and not rp.get("ok"): reg.append("rest check ok->FAIL")
if (rp.get("rigid_over_tol") or 0) > (rb.get("rigid_over_tol") or 0): reg.append("more rigid bodies over rest tol")
if rb.get("deformables_ok") is not False and rp.get("deformables_ok") is False: reg.append("deformable rest check ok->FAIL")
if rp.get("soft_peak_mm", 0) > max(2 * rb.get("soft_peak_mm", 0), rb.get("soft_peak_mm", 0) + 20):
    res["note_soft_motion"] = f"soft peak {rb.get('soft_peak_mm')} -> {rp.get('soft_peak_mm')} mm (deformable check still ok)"
lb, lp = J(f"{out}/l1_base/level1_result.json"), J(f"{out}/l1_patched/level1_result.json")
if lb and lp and (lb.get("pass") and not lp.get("pass") or
                  any(c0.get("pass") and not c.get("pass") for c0, c in zip(L1C(lb), L1C(lp)))):
    soft = {k.rsplit("/", 1)[-1] for k in ((J(f"{I}/manifest.json") or {}).get("cloth") or {})}
    def film(n): return isinstance(n, str) and (n in soft or any(x.startswith(n + "_") for x in soft))
    newly = [(c["check"].get("measure"), (c["check"].get("args") or {}).get("a"), (c["check"].get("args") or {}).get("b"))
             for c0, c in zip(L1C(lb), L1C(lp)) if c0.get("pass") and not c.get("pass")]
    other = [x for x in newly if not (x[0] == "containment" and film(x[2]))]
    res["l1_newly_failing"] = newly
    if other or (not newly and lb.get("stable") and not lp.get("stable")):
        reg.append("L1 check(s) pass->fail beyond film containment: " + str(other or "stability")[:200])
    else:
        res["l1_false_pass_correction"] = "only film-containment checks flipped: the saved goal overlaps the film (passes only while film interpenetrates)"
if not res["export_ok"]: reg.append("export/validation failed")
_sd = f"{out}/../../logs/{s}/settle_diverged.txt"
res["settle_diverged"] = open(_sd).read().strip() if __import__("os").path.exists(_sd) else None
if res["settle_diverged"]: res["export_ok"] = False; reg.append("export settle diverged (SuperDex NaN solve: " + res["settle_diverged"] + ")")
# bag drop test: an item that leaves the bag's footprint, or whose centre moves far more than on the shipped bundle,
# is a regression (2026-11-16, tri6 019ff5d7: UNDER -> off_bag 188 mm passed with regression=[])
def _dmove(r):
    o = {}
    for k, x in ((r or {}).get("pairs") or {}).items():
        a, b = (x.get("start") or {}).get("item_center"), (x.get("end") or {}).get("item_center")
        if a and b: o[k] = round(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5, 4)
    return o
_mb, _mp = _dmove(J(f"{out}/bag_base_drop.json")), _dmove(J(f"{out}/bag_patched_drop.json"))
res["bag_drop_xy_move_m"] = {"shipped": _mb, "reexport": _mp}
_LOST = ("off_bag", "no_pose", "non_finite")
for _k, _v in ((res["bag_patched"] or {}) if isinstance(res["bag_patched"], dict) else {}).items():
    _v0 = (res["bag_base"] or {}).get(_k) if isinstance(res["bag_base"], dict) else None
    if _v in _LOST and _v0 is not None and _v0 not in _LOST: reg.append(f"bag drop {_k}: {_v0} -> {_v}")
for _k, _m in _mp.items():
    if _k in _mb and _m > _mb[_k] + 0.05:
        reg.append(f"bag drop {_k}: item centre moved {_m*1000:.0f} mm (shipped {_mb[_k]*1000:.0f} mm)")
res["regression"] = reg
res["exporter_env"] = {k: v for k, v in __import__("os").environ.items() if k.startswith(("RSS_SOFT", "ROBOSIMSTUDIO_")) or k in ("RSS_FR_REST_BEND", "FR_EXPORT_MOD", "FR_TWIN_URL", "FR_L1_GOAL", "FR_SETTLE", "FR_START_DIR", "FR_FILMRES_EDGE", "FR_FILMRES_MATCH")}
json.dump(res, open(f"{out}/status.json", "w"), indent=1)
# ---- VERIFY.json / ACCEPTED (release gate)
import hashlib, os
def md5(p):
    try: return hashlib.md5(open(p, "rb").read()).hexdigest()[:8]
    except Exception: return None
H = os.path.expanduser("~")
# 2026-11-16 (tri6 019ff5d7): item thrown off the bag / lost ranks BELOW an item that stays in the bag footprint
RANK = {"off_bag": -1, "no_pose": -1, "non_finite": -1, "UNDER": 0, "through": 0, "on_top": 1, "in_or_on": 1, "between": 1}
def bag_rank(b):
    if not isinstance(b, dict) or not b: return None
    return min(RANK.get(v, 0) for v in b.values())
bb, bp = bag_rank(res["bag_base"]), bag_rank(res["bag_patched"])
def npass(r): return None if not r else sum(1 for c in r.get("checks", []) if c.get("pass"))
l1b, l1p = npass(lb), npass(lp)
# complete = the core files plus every file the SHIPPED isaac/ has (roundtrip.json is only required where the shipped
# export has one: the roundtrip times out on some scenes, shipped and re-exported alike -- 916b2e, 5c4a7756, GX011422)
core = ["scene.usda", "manifest.json", "validation.json", "isaac_check.json", "grain_check.json"]
shipped_files = [f for f in os.listdir(f"{src}/isaac") if os.path.isfile(f"{src}/isaac/{f}")] if os.path.isdir(f"{src}/isaac") else []
files = sorted(set(core) | {f for f in shipped_files if f.endswith(".json")})
missing = [f for f in files if not os.path.exists(f"{I}/{f}")]
res["roundtrip"] = "ok" if os.path.exists(f"{I}/roundtrip.json") else ("missing (also missing in shipped)" if "roundtrip.json" not in shipped_files else "MISSING")
crit = {
    "complete_isaac_folder": not missing,
    "rest_ok": bool(rp.get("ok")),
    "no_real_regression": not reg,
    "bag_test_not_worse": bb is None or bp is None or bp >= bb,
    "settle_not_diverged": not res.get("settle_diverged"),
    # base L1 error (no checks) counts as 0/n -> not worse; an errored PATCHED L1 is never accepted
    "l1_not_worse": (not (lp and L1E(lp))) and (l1b is None or l1p is None or l1p >= l1b or bool(res.get("l1_false_pass_correction"))),
}
_sc = J(f"{I}/start_change.json") if os.environ.get("FR_START_DIR") else None
if os.environ.get("FR_START_DIR"):  # start change: it must be applied, and isaac_check must pass at STRICT tolerance on the changed start
    crit["start_change_applied"] = bool(_sc and _sc.get("applied"))
    crit["isaac_check_strict"] = bool((J(f"{I}/isaac_check.json") or {}).get("strict_ok"))
def _latch(p):
    try: return bool(json.load(open(p)).get("all_ok"))
    except Exception: return None
_lb, _lp = _latch(f"{src}/isaac/isaac_latch_test.json"), _latch(f"{I}/isaac_latch_test.json")
if _lb is not None:  # latch scenes: the re-export's latch lane test must pass wherever the shipped one did
    crit["latch_test_not_worse"] = (not _lb) or bool(_lp)
base_note = open(f"{out}/../../logs/{s}/base_note.txt").read().strip() if os.path.exists(f"{out}/../../logs/{s}/base_note.txt") else "original"
verify = {"scene": s, "verdict": "PASS" if all(crit.values()) else "FAIL", "base": base_note, "verified_utc": __import__("datetime").datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
          "criteria": crit, "accepted": all(crit.values()), "missing_files": missing, "roundtrip": res["roundtrip"],
          "rest": {"shipped": rb, "reexport": rp}, "bag_drop_test": {"shipped": res["bag_base"], "reexport": res["bag_patched"], "xy_move_m": res.get("bag_drop_xy_move_m")},
          "level1": {"shipped": res["l1_base"], "reexport": res["l1_patched"],
                     "false_pass_correction": res.get("l1_false_pass_correction"),
                     "base_error": L1E(lb), "reexport_error": L1E(lp)},
          "regression": reg, "export_counts": res["counts"],
          "export_settings": {
              "rule": "film stages: rigid bodies uncapped (no maxDepenetrationVelocity); light bodies (<RSS_SOFT_UNCAP_MIN_KG) "
                      "in piles (>=RSS_SOFT_PILE_MIN in contact) keep cap RSS_SOFT_LIGHT_CAP; folded sheets keep rest dihedrals",
              "env": {k: v for k, v in os.environ.items() if k.startswith(("RSS_SOFT", "ROBOSIMSTUDIO_")) or k in ("RSS_FR_REST_BEND", "FR_EXPORT_MOD", "FR_TWIN_URL", "FR_L1_GOAL", "FR_SETTLE", "FR_START_DIR", "FR_FILMRES_EDGE", "FR_FILMRES_MATCH")},
              "defaults": {"RSS_SOFT_UNCAP": "all", "RSS_SOFT_UNCAP_MIN_KG": "0.005", "RSS_SOFT_PILE_MIN": "5", "RSS_SOFT_LIGHT_CAP": "0.2"},
              "shared_usd_export_md5": md5(f"{H}/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py"),
              "patched_usd_export_md5": md5(f"{H}/rss/film_reexport/pipe/rss_isaac_export/usd_export.py"),
              "rigid_entity_md5": md5(f"{H}/rss/robosimstudio/robosimstudio/domains/rigid/entity.py"),
              "doab_eval_md5": md5(f"{H}/rss/isaac_doab/doab_eval.py"),
              # every library file the export builds the twin with (first 8 hex of md5), keyed by repo path
              "library_md5": {p: md5(f"{H}/rss/robosimstudio/{p}") for p in sorted(
                  [str(x.relative_to(f"{H}/rss/robosimstudio")) for x in __import__("pathlib").Path(f"{H}/rss/robosimstudio/robosimstudio_materials").rglob("*.py")]
                  + ["robosimstudio/domains/rigid/entity.py", "robosimstudio/domains/articulated/entity.py",
                     "robosimstudio/robots/entity.py"])},
              "rod_entity_md5": md5(f"{H}/rss/robosimstudio/robosimstudio_materials/rod/entity.py"),
              "rest_bend": open(f"{out}/../../logs/{s}/rest_rule.txt").read().strip() if os.path.exists(f"{out}/../../logs/{s}/rest_rule.txt") else None,
              "rebase": "soft_contact.patch on the shared usd_export.py named in shared_usd_export_md5"}}
_hn = os.path.expanduser("~/rss/film_reexport/tools/held_notes.tsv")
if os.path.exists(_hn):
    for _l in open(_hn):
        _p = _l.rstrip("\n").split("\t")
        if len(_p) == 2 and _p[0] == s:
            verify["held_note"] = _p[1]
if _sc is not None:
    verify["start_change"] = {k: _sc.get(k) for k in ("start_change", "applied", "error", "start_md5", "files", "source", "bodies_written", "deformables_written", "scene_usda_md5_before", "scene_usda_md5_after", "manifest_poses_updated", "manifest_max_move_m", "manifest_md5_before", "manifest_md5_after", "manifest_bodies_not_in_manifest")}
    verify["start_change"]["start_dir"] = os.environ.get("FR_START_DIR")
json.dump(verify, open(f"{out}/VERIFY.json", "w"), indent=1)
# base freshness: a fix ACCEPTED after the base this export used makes it stale -> no ACCEPTED, re-queue
import subprocess, datetime as _dt
def _ts(x):
    try: return _dt.datetime.fromisoformat(x.replace("Z", "+00:00")).astimezone(_dt.timezone.utc)
    except Exception: return None
_fsd = open(f"{out}/../../logs/{s}/fs_dir.txt").read().strip() if os.path.exists(f"{out}/../../logs/{s}/fs_dir.txt") else s
base_ts = open(f"{out}/../../logs/{s}/base_ts.txt").read().strip() if os.path.exists(f"{out}/../../logs/{s}/base_ts.txt") else ""
cur = subprocess.run(["gsutil", "ls", "-l", f"gs://rss-frozen1000-sync/fixes_staged/{_fsd}/ACCEPTED"], capture_output=True, text=True).stdout.split()
cur_ts = cur[1] if len(cur) > 2 and cur[2].startswith("gs://") else ""
stale = bool(cur_ts) and (not base_ts or (_ts(cur_ts) and _ts(base_ts) and _ts(cur_ts) > _ts(base_ts)))
verify["base_ts"], verify["latest_staged_fix_ts"], verify["base_fresh"] = base_ts or None, cur_ts or None, not stale
_sha = f"{out}/../../logs/{s}/base_twin_sha.txt"
verify["base_twin_scene_sha256"] = open(_sha).read().strip() if os.path.exists(_sha) else None
verify["base_src_scene_md5"] = open(f"{out}/../../logs/{s}/src_md5.txt").read().strip() if os.path.exists(f"{out}/../../logs/{s}/src_md5.txt") else None
verify["base_fixes_staged_dir"] = _fsd if base_note.startswith("fixed: fixes_staged") else None
_g = os.environ.get("FR_L1_GOAL")
if _g:   # FIX+FILM: the fixer goal used for L1 (base and patched) on THIS bundle (coordinator 00:04Z)
    import hashlib
    _gb = subprocess.run(["gsutil", "cat", _g], capture_output=True).stdout
    verify["fr_l1_goal"] = {"path": _g, "md5": hashlib.md5(_gb).hexdigest() if _gb else None}
    verify["l1_with_fixer_goal"] = {"goal_md5": verify["fr_l1_goal"]["md5"], "result": verify.get("level1")}
try:
    import hashlib as _h; verify["bundle_scene_usda_md5"] = _h.md5(open(f"{out}/isaac/scene.usda", "rb").read()).hexdigest()
except Exception: pass
verify["base_fix"] = base_ts or "none"
if stale:
    verify["accepted"] = False; verify["verdict"] = "FAIL"; verify["criteria"]["base_fresh"] = False
    open(f"{out}/../../logs/{s}/INFRA", "w").write(f"stale base: fix accepted {cur_ts} after base {base_ts or 'original'} -> re-queue\n")
json.dump(verify, open(f"{out}/VERIFY.json", "w"), indent=1)  # with the base fields (written after them: they were lost before)
if verify["accepted"]:
    open(f"{out}/ACCEPTED", "w").write(verify["verified_utc"] + "\n")
elif os.path.exists(f"{out}/ACCEPTED"):
    os.remove(f"{out}/ACCEPTED")
res["accepted"] = verify["accepted"]
json.dump(res, open(f"{out}/status.json", "w"), indent=1)
print(json.dumps(res))
P
}
cd ~/rss/robosimstudio
PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m ${FR_EXPORT_MOD:-rss_isaac_export} $TWIN --out $OUT --settle ${FR_SETTLE:-100} ${RSS_FR_REST_BEND:+--cloth-rest-bend $RSS_FR_REST_BEND} > $LOG/export.log 2>&1; ex=$?; GL=$LOG/export.log
if [ $ex -ne 0 ] && [ ! -f $OUT/validation.json ]; then GL=$LOG/export0.log
  PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio timeout 2400 .venv/bin/python -m ${FR_EXPORT_MOD:-rss_isaac_export} $TWIN --out $OUT --settle 0 ${RSS_FR_REST_BEND:+--cloth-rest-bend $RSS_FR_REST_BEND} > $LOG/export0.log 2>&1; ex=$?; fi
echo $ex > $LOG/export.exit
# settle divergence guard (2026-11-20 expfix): a NaN SuperDex solve in the settle exits 0 with a broken start -> diverged settle
rm -f $LOG/settle_diverged.txt; SG=$(bash $T/settle_guard.sh $GL) || echo "$SG $(basename $GL)" > $LOG/settle_diverged.txt
# a fixer's START change (isaac_pack --start output: start_poses.json + goal.json/start_film.json + npy), FR_START_DIR = gs:// or local dir:
# written into the fresh export BEFORE every gate (roundtrip, isaac_check strict, bag test, L1 all judge the changed start)
if [ -n "${FR_START_DIR:-}" ] && [ -f $OUT/scene.usda ]; then
  rm -rf $SRC/start_change; mkdir -p $SRC/start_change
  case "$FR_START_DIR" in gs://*) gsutil -q -m cp -r "$FR_START_DIR/*" $SRC/start_change/ >> $LOG/fetch.log 2>&1;; *) cp -r "$FR_START_DIR"/. $SRC/start_change/;; esac
  timeout 2700 ~/rss/isaac/bin/python $T/fr_apply_start.py $OUT $SRC/start_change $TWIN > $LOG/apply_start.log 2>&1 || echo "apply_start rc=$?" >> $LOG/apply_start.log
  [ -f $OUT/start_change.json ] || echo '{"start_change": "isaac_pack_start", "applied": false, "error": "fr_apply_start produced no record"}' > $OUT/start_change.json
fi
# a GPU that is full or wedged (other agents' jobs) fails the Newton export before any physics: infrastructure, retry later
if [ $ex -ne 0 ] && grep -qh "Failed to acquire primary context\|CUDA error: out of memory\|cudaErrorMemoryAllocation\|ERROR_OUT_OF_DEVICE_MEMORY" $LOG/export.log $LOG/export0.log 2>/dev/null; then
  echo "export GPU failure $(date -u +%FT%TZ)" > $LOG/INFRA; exit 3; fi
if [ -f $OUT/scene.usda ]; then
  (cd ~/rss/robosimstudio && PYTHONPATH=$R/pipe:$HOME/rss/robosimstudio timeout 900 .venv/bin/python -m rss_isaac_export.roundtrip $OUT > $LOG/roundtrip.log 2>&1)
  # a GPU that is full (other agents' renders) makes PhysX fall back / corrupt its scene: deformables are then not
  # simulated at all -- an infrastructure failure, not a film regression. Retry, then give up WITHOUT a status
  # (logs/<sid>/INFRA), so the worker retries the scene on its next pass.
  rm -f $LOG/INFRA
  for k in 1 2 3; do
    timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $LOG/isaac_check.log 2>&1
    grep -q "Scene state is corrupted\|only supported on GPU\|ERROR_OUT_OF_DEVICE_MEMORY" $LOG/isaac_check.log || break
    [ $k = 3 ] && { echo "isaac_check GPU failure x3 $(date -u +%FT%TZ)" > $LOG/INFRA; exit 3; }
    sleep 120
  done
  timeout 900 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/grain_check.py $OUT --gpu 0 > $LOG/grain_check.log 2>&1
  # the roundtrip times out under load on big scenes (l4m, 6 parallel): where the shipped export has one, retry longer
  if [ ! -f $OUT/roundtrip.json ] && [ -f $SRC/isaac/roundtrip.json ]; then
    (cd ~/rss/robosimstudio && PYTHONPATH=$R/pipe:$HOME/rss/robosimstudio timeout ${FR_RT_TIMEOUT:-2700} nice -n 5 .venv/bin/python -m rss_isaac_export.roundtrip $OUT > $LOG/roundtrip2.log 2>&1); fi
  # latch scenes ship isaac_latch_test.json (latch lane test: every rss.latch toggled twice in PhysX) -- rerun it
  if [ -f $SRC/isaac/isaac_latch_test.json ]; then
    timeout 900 ~/rss/isaac/bin/python $T/isaac_latch_lane_test.py $OUT --gpu 0 > $LOG/isaac_latch_test.log 2>&1; fi
  PAIRS=$(python3 $T/bag_pairs.py $TWIN $OUT/manifest.json 2>/dev/null)
  if [ "$PRI" = 1 ] && [ -n "$PAIRS" ]; then
    P1=$(echo $PAIRS | cut -d, -f1)
    for V in base patched; do BB=$OUT; [ $V = base ] && BB=$SRC/isaac
      timeout 900 ~/rss/isaac/bin/python $T/bag_test.py --bundle $BB --twin $TWIN --pairs "$P1" --mode drop --out $TOP/bag_${V}_drop.json > $LOG/bag_$V.log 2>&1
    done
  fi
  # the scene's saved Level 1 goal (any priority): shipped vs patched, so every shipped verdict holds on what ships
  # goal + the files it references (deformable_points .npy, relative to the goal dir) in a clean dir (tools/goal_fetch.sh, 2026-11-15)
  rm -rf $SRC/l1goal; mkdir -p $SRC/l1goal; G=$SRC/l1goal/goal.json
  if [ -n "$FR_L1_GOAL" ]; then bash $T/goal_fetch.sh "$FR_L1_GOAL" $G 2>> $LOG/goal_fetch.log   # a fixer-supplied goal (custom twins)
  else bash $T/goal_fetch.sh gs://rss-frozen1000-sync/from_gcp/doability_level1/$S/doability/goal.json $G 2>> $LOG/goal_fetch.log; fi
  if [ -f $G ]; then for V in base patched; do BB=$OUT; [ $V = base ] && BB=$SRC/isaac; mkdir -p $TOP/l1_$V
    timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $BB --twin $TWIN --goal $G --out $TOP/l1_$V > $LOG/l1_$V.log 2>&1; done; fi
fi
for f in $SRC/isaac/*.md; do [ -f "$f" ] && [ -d $OUT ] && cp "$f" $OUT/; done   # keep shipped notes (SOFTFIX.md...)
st $S $PRI $TOP $SRC > $LOG/status.line 2>&1
gsutil -q -m cp -r $TOP/* $B/verify_test/$S/ > $LOG/upload.log 2>&1
cat $LOG/status.line
