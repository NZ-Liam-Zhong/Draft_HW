#!/usr/bin/env python3
"""rep_verdict.py <sid> <rep dir> <out dir>: repeat-run verdict (3 runs base, 3 runs patched).
Per Level 1 check: pass = majority of the runs pass; value = median; spread = max - min; a check "flips" when its
runs disagree. Patched is worse on a check when base passes by majority and patched fails by majority (film
containment checks excluded, as in the single-run rule). Rest: worse when base is ok by majority and patched is not,
or the median count of rigid bodies over rest tolerance grows, or the deformable rest check flips ok -> fail by majority.
Writes VERIFY.repeat + status.repeat, and resets accepted / verdict / criteria.no_real_regression / l1_not_worse."""
import json, os, statistics, sys
s, W, out = sys.argv[1:4]
def J(p):
    try: return json.load(open(p))
    except Exception: return None
def runs(kind, v): return [x for x in (J(f"{W}/{kind}_{v}_{k}.json") for k in (1, 2, 3)) if x]
def key(c):
    ch = c.get("check") or {}
    a = ch.get("args") or {}
    return f"{ch.get('measure')}({a.get('a')},{a.get('b')})"
def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None
def l1_table(rs):
    t = {}
    for r in rs:
        for i, c in enumerate(r.get("checks") or []):
            e = t.setdefault((i, key(c)), {"pass": [], "value": [], "op": (c.get("check") or {}).get("op"), "threshold": (c.get("check") or {}).get("value")})
            e["pass"].append(bool(c.get("pass"))); e["value"].append(num(c.get("value")))
    out = {}
    for (i, k), e in t.items():
        vals = [v for v in e["value"] if v is not None]
        out[(i, k)] = {"n": len(e["pass"]), "passes": sum(e["pass"]), "pass": sum(e["pass"]) * 2 > len(e["pass"]),
                       "median": round(statistics.median(vals), 4) if vals else None,
                       "spread": round(max(vals) - min(vals), 4) if vals else None,
                       "values": [None if v is None else round(v, 4) for v in e["value"]],
                       "flips": 0 < sum(e["pass"]) < len(e["pass"]), "op": e["op"], "threshold": e["threshold"]}
    return out
lb, lp = runs("l1", "base"), runs("l1", "patched")
tb, tp = l1_table(lb), l1_table(lp)
man = J(f"{out}/isaac/manifest.json") or {}
soft = {k.rsplit("/", 1)[-1] for k in (man.get("cloth") or {})}
def film(n): return isinstance(n, str) and (n in soft or any(x.startswith(n + "_") for x in soft))
checks, worse, film_only = {}, [], []
for ik in sorted(set(tb) | set(tp)):
    b, p = tb.get(ik), tp.get(ik)
    checks[ik[1] if ik[1] not in checks else f"{ik[1]}#{ik[0]}"] = {"base": b, "patched": p}
    if b and p and b["pass"] and not p["pass"]:
        ch = ik[1]; m = ch.split("(")[0]; bname = ch[ch.index(",") + 1:-1] if "," in ch else None
        (film_only if m == "containment" and film(bname) else worse).append(ch)
stab_b = [bool(r.get("stable")) for r in lb]; stab_p = [bool(r.get("stable")) for r in lp]
if lb and lp and sum(stab_b) * 2 > len(stab_b) and not sum(stab_p) * 2 > len(stab_p):
    worse.append("stability")
def rest_s(r):
    return {"ok": bool(r.get("ok")), "deformables_ok": r.get("deformables_ok"), "rigid_over_tol": r.get("n_bodies_over_rest_tol") or 0,
            "max_rest_drift_mm": round(1000 * (r.get("max_rest_drift_m") or 0), 2)}
rb = [rest_s(r) for r in runs("rest", "base")]; rp = [rest_s(r) for r in runs("rest", "patched")]
maj = lambda xs: sum(xs) * 2 > len(xs)
rest_worse = []
if rb and rp:
    if maj([x["ok"] for x in rb]) and not maj([x["ok"] for x in rp]): rest_worse.append("rest check ok->FAIL (majority)")
    if statistics.median([x["rigid_over_tol"] for x in rp]) > statistics.median([x["rigid_over_tol"] for x in rb]):
        rest_worse.append("more rigid bodies over rest tol (median)")
    if maj([x["deformables_ok"] is not False for x in rb]) and not maj([x["deformables_ok"] is not False for x in rp]):
        rest_worse.append("deformable rest check ok->FAIL (majority)")
rest = {"base": rb, "patched": rp, "base_ok_runs": sum(x["ok"] for x in rb), "patched_ok_runs": sum(x["ok"] for x in rp),
        "rigid_over_tol_spread": {"base": [x["rigid_over_tol"] for x in rb], "patched": [x["rigid_over_tol"] for x in rp]}}
flipping = sorted({k for k, v in checks.items() for x in (v["base"], v["patched"]) if x and x["flips"]})
reg = rest_worse + ([f"L1 check(s) worse by majority over 3 runs: {worse}"] if worse else [])
rep = {"rule": "3 runs each; check pass = majority; values = median (spread = max-min); worse = base passes by majority and patched fails by majority (film containment excluded); rest: majority ok, median rigid-over-tol",
       "runs": {"l1_base": len(lb), "l1_patched": len(lp), "rest_base": len(rb), "rest_patched": len(rp)},
       "l1_checks": checks, "l1_flipping_checks": flipping, "l1_worse": worse, "l1_film_containment_only": film_only,
       "stable": {"base": stab_b, "patched": stab_p}, "rest": rest, "regression": reg,
       "complete": len(lb) == 3 and len(lp) == 3 and len(rb) == 3 and len(rp) == 3}
accepted = False
for f in ("VERIFY.json", "status.json"):
    v = J(f"{out}/{f}")
    if v is None: continue
    v["repeat"] = rep
    v["single_run_regression"] = v.get("regression")
    v["regression"] = reg
    if f == "VERIFY.json":
        c = v.setdefault("criteria", {})
        c["no_real_regression"] = not reg
        c["l1_not_worse"] = not worse
        c["repeat_runs_complete"] = rep["complete"]
        if rp: c["rest_ok"] = maj([x["ok"] for x in rp])
        acc = all(c.values()); v["accepted"] = acc; v["verdict"] = "PASS" if acc else "FAIL"
        accepted = acc
    json.dump(v, open(f"{out}/{f}", "w"), indent=1)
st = J(f"{out}/status.json") or {}
st["accepted"] = accepted; st["per_scene_unresolved"] = not accepted
st["per_scene_override"] = "repeat-run verdict (default film rule)" if accepted else None
json.dump(st, open(f"{out}/status.json", "w"), indent=1)
if accepted: open(f"{out}/ACCEPTED", "w").write("repeat-run verdict\n")
elif os.path.exists(f"{out}/ACCEPTED"): os.remove(f"{out}/ACCEPTED")
print(json.dumps({"scene": s, "accepted": accepted, "regression": reg, "flipping": flipping, "film_only": film_only,
                  "rest_ok_runs": [rest["base_ok_runs"], rest["patched_ok_runs"]], "rigid_over_tol": rest["rigid_over_tol_spread"]}))
