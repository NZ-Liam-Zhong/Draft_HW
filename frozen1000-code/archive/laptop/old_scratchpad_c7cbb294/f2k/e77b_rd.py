import json, sys
# e77b_rd.py TAG... : per part (s, t, lean |thin.z|, containment) from level1 results of e77b
O = [0.0119, -0.175, 0.517]
for g in sys.argv[1:]:
    r = json.load(open(f"f2k/l1_f2l_{g}/level1_result.json")); D = {}
    for c in r["checks"]:
        nm = c["check"]["pred_args"][0]; d = D.setdefault(nm, {}); m = c["check"]["measure"]; pr = c["check"].get("predicate", "")
        if m == "containment" and c.get("detail", {}).get("origin"):
            p = [a - b for a, b in zip(c["detail"]["origin"], O)]
            d["s"] = round(0.0086 * p[0] + 0.9902 * p[1] + 0.1392 * p[2] + 0.0502, 4); d["t"] = round(0.001 * p[0] - 0.1392 * p[1] + 0.9902 * p[2] + 0.0333, 4); d["x"] = round(p[0], 4); d["in"] = c["value"]
        elif m == "upright" and not c["check"]["args"].get("world_axis"): d["lean"] = round(c["value"], 3)
        else: d[pr or m] = round(c["value"], 3)
    print(g, "stable", r["stable"], "pass", r["pass"], "fails", sum(1 for c in r["checks"] if not c["pass"]))
    for nm in sorted(D): print("   ", nm, D[nm])
