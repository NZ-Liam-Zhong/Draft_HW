"""sumab.py J SID TWINSRC ENV -> per-variant summary lines + summary.json (f7c tape-film iterations A/B)."""
import json, sys
from pathlib import Path
J, sid, ts, env = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
out = {"sid": sid, "twin": ts, "env": env, "toolkit": (J / "toolkit_md5.txt").read_text() if (J / "toolkit_md5.txt").exists() else None}
def L(p):
    try: return json.loads(Path(p).read_text())
    except Exception: return None
for v in ("old", "new"):
    d = J / v
    if not d.exists(): continue
    r = {}
    m = L(d / "isaac/manifest.json")
    if m:
        c = m.get("counts", {})
        r["counts"] = {k: c[k] for k in c if any(t in k for t in ("attach", "stick", "mechanism", "bond", "tape"))}
        r["unsupported"] = dict(m.get("unsupported") or {})
        r["sticks"] = [(x["name"], x.get("initial_state"), (x.get("params") or {}).get("bonds"), (x.get("params") or {}).get("adhesion"),
                        (x.get("params") or {}).get("restick"), (x.get("break") or {}).get("force"), (x.get("params") or {}).get("opening_normal_local"))
                       for x in m.get("mechanisms", []) if x.get("type") == "stick"]
    ck = L(d / "isaac/isaac_check.json")
    if ck: r["check"] = {k: ck.get(k) for k in ("ok", "rigid_ok", "deformables_ok", "mechanisms_ok", "finite", "max_rest_drift_m", "worst_drift", "n_bodies_over_rest_tol")}
    l1 = L(d / "l1/level1_result.json")
    if l1:
        cs = l1.get("checks", [])
        r["l1"] = {"pass": l1.get("pass"), "n": f"{sum(1 for x in cs if x.get('pass'))}/{len(cs)}", "unstable": l1.get("unstable"),
                   "fails": [(x["check"].get("measure"), json.dumps(x["check"].get("args"))[:80], x.get("value")) for x in cs if not x.get("pass")]}
    l1 = L(d / "l1p/level1_result.json")
    if l1:
        cs = l1.get("checks", [])
        r["l1p"] = {"pass": l1.get("pass"), "n": f"{sum(1 for x in cs if x.get('pass'))}/{len(cs)}",
                    "fails": [(x["check"].get("measure"), json.dumps(x["check"].get("args"))[:80], x.get("value")) for x in cs if not x.get("pass")]}
    r["film_iters"] = {k.rsplit("/", 1)[-1]: v.get("stick_film") for k, v in ((m or {}).get("cloth") or {}).items() if v.get("stick_film")}
    print(f"{v}: stick_films={json.dumps(r['film_iters'])}")
    r["peel"] = {}
    for f in sorted(d.glob("rig/*.json")):
        p = L(f)
        r["peel"][f.stem] = (p or {}).get("summary") if p else "NO RESULT"
    out[v] = r
    print(f"{v}: sticks={r.get('sticks')} counts={r.get('counts')} unsup={r.get('unsupported')}")
    print(f"{v}: check={r.get('check')}")
    print(f"{v}: L1={r.get('l1')}")
    if "l1p" in r: print(f"{v}: L1peeledgoal={r.get('l1p')}")
    for k, s in r["peel"].items(): print(f"{v}: {k} {json.dumps(s)}")
(J / "summary.json").write_text(json.dumps(out, indent=1, default=str))
t = J / "times.txt"
if t.exists(): print("times:", " ".join(t.read_text().split()))
