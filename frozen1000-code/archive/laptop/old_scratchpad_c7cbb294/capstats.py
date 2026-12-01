import json, glob, collections
rows=[]
for f in glob.glob("/home/rss/rss/results/*__codex/status.json"):
    try: j=json.load(open(f))
    except Exception: continue
    att=j.get("attempts") or []
    first=att[0] if att and isinstance(att[0], dict) else {}
    secs=((first.get("agent_run") or {}).get("seconds")) or ((j.get("agent_run") or {}).get("seconds")) or 0
    v1=(first.get("verdict") or {}).get("class"); vf=(j.get("verdict") or {}).get("class")
    rows.append((secs, v1, vf))
print("scenes:", len(rows), "| with agent time:", sum(1 for r in rows if r[0]))
b=collections.defaultdict(collections.Counter)
for secs,v1,vf in rows:
    if not secs: continue
    k="a <30m" if secs<1800 else "b 30-45m" if secs<2700 else "c 45-58m" if secs<3480 else "d cap(60m)"
    b[k]["n"]+=1; b[k]["p1"]+=(v1=="pass"); b[k]["pf"]+=(vf=="pass")
for k in sorted(b):
    c=b[k]; n=c["n"]; print("%-11s n=%4d  first-attempt pass %3d%%  final pass %3d%%" % (k[2:], n, 100*c["p1"]//n, 100*c["pf"]//n))
