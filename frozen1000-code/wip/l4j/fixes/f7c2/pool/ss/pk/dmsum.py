# dmsum.py J SID TS DYN: old (live) vs new (stageS: live + shell contact sampling); DYN arg = per-arm 'contact samples' info / 'Refine its cells' warning counts: probe (dyn mirrors, per-body end displacement, NaN, max excursion), export/check/L1.
import json, sys, numpy as np
J, SID, TS, FED = sys.argv[1:5]
S = {"sid": SID, "twin": TS, "shell_samples": FED}


def load(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


def pos(e):
    return np.array(e["p"][:3]) if "p" in e else np.array(e["c"])


pr = {v: load(f"{J}/{v}/probe.json") for v in ("old", "new")}
for v, d in pr.items():
    if not d:
        S[f"{v}_probe"] = "MISSING"
        continue
    f0, fl = d["frames"][0]["s"], d["frames"][-1]["s"]
    exc = {n: max(float(np.linalg.norm(pos(fr["s"][n]) - pos(f0[n]))) for fr in d["frames"] if n in fr["s"]) for n in f0}
    worst = sorted(exc.items(), key=lambda kv: -kv[1])[:3]
    S[f"{v}_probe"] = {"fed": d["fed_pins"], "dyn": len(d.get("dynamic_mirrors", [])), "run_s": d["run_s"], "nan": [n for n, e in fl.items() if e.get("nan")],
                       "max_excursion_mm": [(n, round(x * 1000, 1)) for n, x in worst]}
if pr["old"] and pr["new"]:
    a, b = pr["old"]["frames"][-1]["s"], pr["new"]["frames"][-1]["s"]
    dd = sorted(((n, float(np.linalg.norm(pos(a[n]) - pos(b[n])))) for n in a if n in b), key=lambda kv: -kv[1])[:3]
    S["end_old_vs_new_mm"] = [(n, round(x * 1000, 1)) for n, x in dd]
for v in ("old", "new"):
    c = load(f"{J}/{v}/isaac/isaac_check.json")
    l = load(f"{J}/{v}/l1/level1_result.json")
    if c is not None:
        S[f"{v}_check"] = {k: c.get(k) for k in ("ok", "finite", "max_rest_drift_m", "worst_drift", "n_bodies_over_rest_tol")}
    if l is not None:
        cs = l.get("checks", [])
        S[f"{v}_l1"] = {"n": f"{sum(1 for x in cs if x.get('pass'))}/{len(cs)}", "unstable": l.get("unstable"), "stable": l.get("stable"), "breaks": l.get("joint_breaks"),
                        "fails": [(x["check"].get("measure"), json.dumps(x["check"].get("args"))[:80]) for x in cs if not x.get("pass")]}
print(json.dumps(S))
json.dump(S, open(f"{J}/summary.json", "w"))
