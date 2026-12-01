import json, glob, os, sys
rows = []
for d in sorted(glob.glob(os.path.expanduser("~/rss/fixes/f1j/cmp/*/"))):
    sid = d.rstrip("/").split("/")[-1]; r = {"sid": sid, "done": os.path.exists(d + "done")}
    for v in ("old", "new"):
        try: s = json.loads(open(d + v + ".out").read().strip().splitlines()[-1])
        except Exception: s = {}
        l1 = s.get("level1") or {}; ms = s.get("measure_start") or {}; rx = s.get("reexport") or {}
        r[v] = {"l1": l1.get("pass"), "checks": l1.get("checks"), "stable": l1.get("stable"), "fail": l1.get("failing"),
                "start_ok": ms.get("start_agreement"), "start_stable": ms.get("stable"),
                "gates": {k: rx.get(k) for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok")}}
    if os.path.exists(d + "new_rt.json"):
        r["new"]["gates"]["roundtrip_ok"] = json.load(open(d + "new_rt.json")).get("ok")
    def score(x): 
        c = x["checks"] or "0/1"; a, b = map(int, c.split("/")); return (bool(x["l1"]), a / max(b, 1), bool(x["stable"]), bool(x["start_ok"]), bool(x["start_stable"]))
    o, n = r["old"], r["new"]
    r["verdict"] = "same" if score(o) == score(n) and o["gates"] == n["gates"] else ("BETTER" if score(n) > score(o) else ("WORSE" if score(n) < score(o) else "gates differ"))
    rows.append(r)
for r in rows:
    print(r["sid"][:58].ljust(58), "done" if r["done"] else "....", r["verdict"].ljust(12),
          "old", r["old"]["l1"], r["old"]["checks"], r["old"]["stable"], r["old"]["gates"]["roundtrip_ok"], r["old"]["gates"]["isaac_check_ok"],
          "| new", r["new"]["l1"], r["new"]["checks"], r["new"]["stable"], r["new"]["gates"]["roundtrip_ok"], r["new"]["gates"]["isaac_check_ok"])
json.dump(rows, open(os.path.expanduser("~/rss/fixes/f1j/cmp_summary.json"), "w"), indent=1)
