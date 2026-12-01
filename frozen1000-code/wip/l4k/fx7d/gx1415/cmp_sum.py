import json, glob, os
rows = []
for d in sorted(glob.glob(os.path.expanduser('~/rss/fx7d/gx1415/cmp/*'))):
    sid = os.path.basename(d); r = {"sid": sid, "done": os.path.exists(d + "/done")}
    for v in ("base", "dev"):
        try:
            x = json.load(open(f"{d}/l1_{v}/level1_result.json"))
            w = x.get("worst_motion_after_settle") or [{}]
            r[v] = {"pass": x.get("pass"), "stable": x.get("stable"), "checks": f"{sum(1 for c in x['checks'] if c.get('pass'))}/{len(x['checks'])}",
                    "worst": [w[0].get("body", "").split("/")[-1], w[0].get("m")]}
        except Exception as e:
            r[v] = f"missing ({os.path.exists(f'{d}/exp_{v}/manifest.json') and 'exported' or 'no export'})"
        try:
            m = json.load(open(f"{d}/exp_{v}/manifest.json")); c = m["counts"]
            if isinstance(r[v], dict): r[v]["fric"] = c.get("joint_friction_converted") or c.get("joint_friction_effort"); r[v]["wheels"] = c.get("wheel_rolling_resistance")
        except Exception:
            pass
    b, dv = r.get("base"), r.get("dev")
    r["same"] = isinstance(b, dict) and isinstance(dv, dict) and (b["pass"], b["checks"], b["stable"]) == (dv["pass"], dv["checks"], dv["stable"])
    rows.append(r); print(json.dumps(r))
json.dump(rows, open(os.path.expanduser('~/rss/fx7d/gx1415/cmp_results.json'), 'w'), indent=1)
