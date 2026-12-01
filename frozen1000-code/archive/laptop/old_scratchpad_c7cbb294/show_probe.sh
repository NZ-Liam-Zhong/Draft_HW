python3 - "$1" <<'P'
import json,sys
n=0
for l in open(f"/home/test/rss/probe_{sys.argv[1]}.out"):
    if l.startswith("{"):
        d=json.loads(l); n+=1
        print(d["group"], d["ok"], d["start_drift_mm"], d["joint_breaks"], (d["reason"] or "")[:140], "| carried", list((d.get("carried") or {}).keys())[:6])
print("probed", n)
P
