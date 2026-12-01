import json,os,sys,collections,statistics as st
B="/mnt/nas/Finished_Scenes/Usable_Scenes_1278"
rows=[]
for n in sorted(os.listdir(B)):
    if n.startswith("eval") or "." in n: continue
    f=os.path.join(B,n,"status.json")
    try: d=json.load(open(f))
    except Exception: rows.append(dict(n=n,agent="NO_STATUS")); continue
    a=d.get("attempts") or []
    b=[x for x in a if x.get("mode")=="build"]
    bs=(b[0].get("agent_run") or {}).get("seconds") if b else (d.get("agent_run") or {}).get("seconds")
    cu=d.get("claude_usage") or {}
    rows.append(dict(n=n,agent=str(d.get("agent")),model=str(d.get("model"))[:40],host=str(d.get("host") or d.get("gpu_host") or ""),modes=[x.get("mode") for x in a],nattempt=len(a),bs=bs,tot=d.get("total_seconds"),cost=cu.get("cost_usd"),kept=d.get("kept_attempt"),started=d.get("started_at","")[:10]))
json.dump(rows,open(sys.argv[1],"w"))
print(len(rows))
