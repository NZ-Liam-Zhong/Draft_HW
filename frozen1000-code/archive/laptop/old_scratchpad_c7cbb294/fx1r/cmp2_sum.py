# cmp2_sum.py: old (deployed exporter) vs new2 (f1r proto2) per scene, same scoring as f1j/cmp_sum.py
import json, glob, os
H = os.path.expanduser("~/rss/fixes/f1j")
def load(p):
    try: s = json.loads(open(p).read().strip().splitlines()[-1])
    except Exception: s = {}
    l1 = s.get("level1") or {}; ms = s.get("measure_start") or {}; rx = s.get("reexport") or {}
    return {"l1": l1.get("pass"), "checks": l1.get("checks"), "stable": l1.get("stable"), "fail": l1.get("failing"),
            "start_ok": ms.get("start_agreement"), "start_stable": ms.get("stable"),
            "gates": {k: rx.get(k) for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok")}}
def score(x):
    c = x["checks"] or "0/1"; a, b = map(int, c.split("/")); return (bool(x["l1"]), a / max(b, 1), bool(x["stable"]), bool(x["start_ok"]), bool(x["start_stable"]))
rows = []
for d in sorted(glob.glob(H + "/cmp2/*/")):
    sid = d.rstrip("/").split("/")[-1]
    o = load(d + "old.out") if os.path.exists(d + "old.out") else load(f"{H}/cmp/{sid}/old.out")
    n = load(d + "new2.out")
    v = "same" if score(o) == score(n) and o["gates"] == n["gates"] else ("BETTER" if score(n) > score(o) else ("WORSE" if score(n) < score(o) else "gates differ"))
    rows.append({"sid": sid, "done": os.path.exists(d + "done"), "verdict": v, "old": o, "new2": n})
    print(sid[:58].ljust(58), "done" if rows[-1]["done"] else "....", v.ljust(12), "old", o["l1"], o["checks"], o["stable"], o["gates"]["roundtrip_ok"],
          o["gates"]["isaac_check_ok"], "| new2", n["l1"], n["checks"], n["stable"], n["gates"]["roundtrip_ok"], n["gates"]["isaac_check_ok"], (n["fail"] or "")[:80] if isinstance(n["fail"], str) else "")
json.dump(rows, open(H + "/cmp2_summary.json", "w"), indent=1)
