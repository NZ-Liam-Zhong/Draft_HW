# which commanded move was active at each palm-contact time of a level2gap run (reads level2_log.json + result)
import json, re, sys
log = json.load(open(sys.argv[1])); res = json.load(open(sys.argv[2]))
txt = " ".join(res.get("invalid_reasons") or []) if isinstance(res, dict) else ""
ts = [float(x) for x in re.findall(r"palm \(kinematic\) touched scene bodies at t=([0-9.]+)s", txt)]
cmds = [c for c in log["commands"] if "issue" in c]
for t in ts[:2]:
    prev = [c for c in cmds if c["t"] <= t]
    for c in prev[-3:]:
        print(f"  t={t} <- {c['t']} g{c['gripper']} {c['issue']} {c.get('pos')} {c.get('quat')}")
