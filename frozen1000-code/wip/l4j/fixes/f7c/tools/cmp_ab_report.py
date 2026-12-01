"""fx7c: old/new comparison per scene in ~/rss/fixes/f7c/cmp: rest check + L1. Prints a row per scene and writes cmp_ab_report.json."""
import json, os, sys, glob
F = os.path.expanduser("~/rss/fixes/f7c/cmp"); rows = []
def J(p):
    try: return json.load(open(p))
    except Exception: return None
for d in sorted(glob.glob(F + "/*/ABDONE")):
    S = d.split("/")[-2]; r = {"sid": S}
    for V in ("old_px", "newx"):
        c, l = J(f"{F}/{S}/{V}/isaac/isaac_check.json"), J(f"{F}/{S}/{V}/l1/level1_result.json")
        m = J(f"{F}/{S}/{V}/isaac/manifest.json") or {}
        r[V] = {"rest_ok": c and c.get("ok"), "strict": c and c.get("strict_ok"), "rigid_over": c and c.get("n_bodies_over_rest_tol"),
                "drift_mm": c and round(1000 * (c.get("max_rest_drift_m") or 0), 1),
                "soft_peak_mm": c and round(1000 * max([x.get("peak_point_motion_m") or 0 for x in c.get("deformables") or []] or [0]), 1),
                "l1_pass": l and l.get("pass"), "l1_checks": l and f"{sum(1 for x in l['checks'] if x.get('pass'))}/{len(l['checks'])}",
                "l1_n": l and sum(1 for x in l['checks'] if x.get('pass')), "stable": l and l.get("stable"),
                "breaks": l and len(l.get("joint_breaks") or []), "sim_wall_s": l and l.get("sim_wall_s"),
                "superdex_shells": (m.get("counts") or {}).get("cloth_superdex_shell_material", 0)}
    o, n = r["old_px"], r["newx"]
    worse = []
    if o["rest_ok"] and not n["rest_ok"]: worse.append("rest ok->fail")
    if (n["rigid_over"] or 0) > (o["rigid_over"] or 0): worse.append("rigid over tol up")
    if o["l1_n"] is not None and n["l1_n"] is not None and n["l1_n"] < o["l1_n"]: worse.append("L1 checks down")
    if o["stable"] and n["stable"] is False: worse.append("stable->unstable")
    if (n["breaks"] or 0) > (o["breaks"] or 0): worse.append("more joint breaks")
    better = []
    if n["l1_n"] is not None and o["l1_n"] is not None and n["l1_n"] > o["l1_n"]: better.append("L1 checks up")
    if n["l1_pass"] and not o["l1_pass"]: better.append("L1 PASS")
    if not o["rest_ok"] and n["rest_ok"]: better.append("rest fail->ok")
    if (o["soft_peak_mm"] or 0) > 10 and (n["soft_peak_mm"] or 0) < 0.5 * (o["soft_peak_mm"] or 0): better.append("soft peak down")
    r["verdict"] = "WORSE" if worse else ("BETTER" if better else "same"); r["why"] = worse or better
    rows.append(r)
    print(f"{S[:40]:40s} {r['verdict']:6s} {r['why']} | old rest {o['rest_ok']} peak {o['soft_peak_mm']} L1 {o['l1_checks']} st {o['stable']} br {o['breaks']} t {o['sim_wall_s']} | new rest {n['rest_ok']} peak {n['soft_peak_mm']} L1 {n['l1_checks']} st {n['stable']} br {n['breaks']} t {n['sim_wall_s']} shells {n['superdex_shells']}")
json.dump(rows, open(os.path.expanduser("~/rss/fixes/f7c/cmp_ab_report.json"), "w"), indent=1)
from collections import Counter; print(Counter(r["verdict"] for r in rows))
