import json,glob,os,statistics as st
from datetime import datetime
H=os.path.expanduser("~/rss")
def p(t):
    try: return datetime.strptime(t,"%Y-%m-%dT%H:%M:%S%z")
    except Exception: return None
for lvl in ["doab_level1","doab_level2","doab_level2a","doab_level2op","doab_level2gap","doab_level2plan"]:
    c=[];w=[];n=0
    for f in glob.glob(f"{H}/{lvl}/*/result.json"):
        n+=1
        try: d=json.load(open(f))
        except Exception: continue
        ar=d.get("agent_runs") or []
        cs=[r.get("cost_usd") for r in ar if isinstance(r,dict) and r.get("cost_usd") is not None]
        if cs: c.append(max(cs))
        elif d.get("cost_usd") is not None: c.append(d["cost_usd"])
        a,b=p(d.get("started","")),p(d.get("finished",""))
        if a and b: w.append((b-a).total_seconds()/60)
    if n: print(lvl,"n",n,"cost n",len(c),"mean",round(st.mean(c),2) if c else None,"median",round(st.median(c),2) if c else None,"| wall min n",len(w),"mean",round(st.mean(w),1) if w else None,"median",round(st.median(w),1) if w else None)
