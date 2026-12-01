"""Aggregate patch_eval: per scene baseline vs patched for (a) isaac_check, (b) L1 goal replay, (c) bagging test,
(d) L2 replays, plus pile stability. Writes compare.json + compare.md in patch_eval/. Run with python3 in patch_eval."""
import glob, json, os
E = os.path.expanduser("~/rss/filmtest/patch_eval")
os.chdir(E)
ids = [l.strip() for l in open("soft_ids.txt") if l.strip()]
def J(p):
    try:
        return json.load(open(p))
    except Exception:
        return None
def soft_names(s):
    m = J(f"exp/base/{s}/manifest.json") or {}
    return sorted({k.rsplit("/", 1)[-1] for k in (m.get("cloth") or {})})
def a_sum(r):
    if not r:
        return None
    d = r.get("deformables") or []
    worst = max(d, key=lambda x: x.get("peak_point_motion_m") or 0) if d else {}
    return {"ok": r.get("ok"), "rigid_ok": r.get("rigid_ok"), "deformables_ok": r.get("deformables_ok"),
            "n_rigid": r.get("n_bodies_measured"), "rigid_over_tol": r.get("n_bodies_over_rest_tol"),
            "max_rest_drift_mm": round(1000 * (r.get("max_rest_drift_m") or 0), 2),
            "worst_rigid": (r.get("worst_drift") or [{}])[0].get("body"),
            "soft_peak_mm": round(1000 * (worst.get("peak_point_motion_m") or 0), 1),
            "soft_worst": (worst.get("prim") or "").rsplit("/", 1)[-1],
            "rest_failures": [str(x)[:80] for x in (r.get("rest_failures") or [])][:4]}
def b_sum(r):
    if not r:
        return None
    return {"pass": r.get("pass"), "checks": f"{sum(1 for c in r.get('checks', []) if c.get('pass'))}/{len(r.get('checks', []))}",
            "stable": r.get("stable"), "moved_gt20mm": len(r.get("bodies_moved_over_20mm_after_settle") or []),
            "values": [(c["check"].get("measure"), (c["check"].get("args") or {}).get("a"), (c["check"].get("args") or {}).get("b"),
                        c.get("value"), c.get("pass")) for c in r.get("checks", []) if isinstance(c.get("check"), dict)]}
VARIANTS = ["base", "patched", "cap0.5", "cap0.2", "capnear0.02"]
out = {}
for s in ids:
    row = {"soft": soft_names(s)}
    for v in VARIANTS:
        if v not in ("base", "patched") and not os.path.isdir(f"exp/{v}/{s}"):
            continue
        man = J(f"exp/{v}/{s}/manifest.json") or {}
        row[v] = {"counts": {k: x for k, x in (man.get("counts") or {}).items() if "depen" in k or "fold" in k or "soft_rest" in k},
                  "a": a_sum(J(f"exp/{v}/{s}/isaac_check.json")), "b": b_sum(J(f"l1/{v}/{s}/level1_result.json")),
                  "c": {}, "d": {}, "b_fixeval": b_sum(J(f"l1fix/{v}/{s}/level1_result.json"))}
        for f in sorted(glob.glob(f"bag/{v}/{s}_*.json")):
            mode = f.rsplit("_", 1)[-1][:-5].split("-")[0]; r = J(f) or {}
            if mode == "drop" and not f.rsplit("_", 1)[-1].startswith("drop-"):
                continue  # superseded all-at-once drop (items overlapped each other over stacked bags)
            def cls(x):
                e = x.get("end") or {}
                if x.get("verdict") in ("off_bag", "no_pose", "non_finite", "closed", None) or not e:
                    return x.get("verdict")
                b, lo, hi = e["item_bottom"], e["film_under_min"], e["film_under_max"]
                if lo > b:
                    return "UNDER"          # every film point under the item above its bottom: through the bottom film
                if hi <= b + 0.001:
                    return "on_top"         # all film under the item at/below its bottom
                return "between"            # film below and above its bottom: inside (or through the top layer)
            row[v]["c"].setdefault(mode, {}); row[v]["c"][mode].update({k: {"verdict": x.get("verdict"), "class": cls(x), "film_rise_m": x.get("film_rise_m"),
                                     "item_bottom": (x.get("end") or {}).get("item_bottom"),
                                     "film_under_min": (x.get("end") or {}).get("film_under_min"),
                                     "film_under_max": (x.get("end") or {}).get("film_under_max"),
                                     "layer_gap_m": x.get("layer_gap_m"), "item_height_m": x.get("item_height_m"),
                                     "error": x.get("error")} for k, x in (r.get("pairs") or {}).items()} or {"error": {"error": r.get("error")}})
        for f in sorted(glob.glob(f"l2run/{v}/{s}_*/level2_result.json")):
            r = J(f) or {}
            row[v]["d"][f.split("/")[-2].split("_")[-1]] = {
                "checks": f"{sum(1 for c in r.get('checks', []) if c.get('pass'))}/{len(r.get('checks', []))}",
                "valid_strict": r.get("valid_strict"), "valid_relaxed": r.get("valid_relaxed"), "routine_ok": r.get("routine_ok"),
                "values": [((c.get("check") or {}).get("args", {}).get("a"), (c.get("check") or {}).get("args", {}).get("b"),
                            c.get("value"), c.get("pass")) for c in r.get("checks", [])]}
    out[s] = row
json.dump(out, open("compare.json", "w"), indent=1)
# markdown table
def fa(x):
    if not x: return "-"
    return f"{'ok' if x['ok'] else 'FAIL'} rig>{x['rigid_over_tol']} soft{x['soft_peak_mm']}mm"
def fb(x):
    if not x: return "-"
    return f"{'PASS' if x['pass'] else 'fail'} {x['checks']}"
def fc(x):
    if not x: return "-"
    parts = []
    for mode in ("start", "drop", "goal", "inside"):
        if mode in x and isinstance(x[mode], dict):
            vs = [p.get("class") for p in x[mode].values() if isinstance(p, dict)]
            if vs:
                from collections import Counter
                parts.append(f"{mode}:" + ",".join(f"{k}{n}" for k, n in Counter(vs).items()))
    return " ".join(parts) or "-"
def fd(x):
    if not x: return "-"
    return " ".join(f"{k}:{v['checks']} vS={v['valid_strict']} vR={v['valid_relaxed']}" for k, v in x.items())
L = ["| scene | film | (a) rest base | (a) rest patched | (b) L1 base | (b) L1 patched | (c) bag base | (c) bag patched | (d) L2 base | (d) L2 patched |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for s, r in out.items():
    L.append(f"| {s[:40]} | {' '.join(r['soft'])[:40]} | {fa(r['base']['a'])} | {fa(r['patched']['a'])} | {fb(r['base']['b'])} | {fb(r['patched']['b'])} | {fc(r['base']['c'])} | {fc(r['patched']['c'])} | {fd(r['base']['d'])} | {fd(r['patched']['d'])} |")
open("compare.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
