import json, sys, os, collections
d=sys.argv[1]; q=collections.defaultdict(set)
for l in open(d+"/queue.tsv"):
    p=l.split()
    if len(p)>=2 and p[1].isdigit(): q[p[0]].add(int(p[1]))
cens={}
for l in open(d+"/census.tsv"):
    p=l.rstrip("\n").split("\t")
    if len(p)>3 and p[1].isdigit(): cens[(p[0],int(p[1]))]=p[2]
triv=set()
for l in open(d+"/start_trivial.tsv"):
    p=l.split("\t")
    if len(p)>1 and p[1].isdigit(): triv.add((p[0],int(p[1])))
tot=collections.Counter(); out=[]
for sid in sorted(q):
    tf=f"{d}/tasks/{sid}.json"; ff=f"{d}/graphs/{sid}/facts.json"
    if not os.path.exists(tf) or not os.path.exists(ff): tot["missing"]+=1; continue
    ch=json.load(open(tf))["success"]["checks"]; f=json.load(open(ff))
    sg=f["strict_groups"]
    if len(f.get("checks") or [])!=len(ch): tot["task_changed"]+=1
    try:
        inv=[k for k,g in enumerate(sg) if all(ch[i].get("holds_at_start") for i in g)]
    except IndexError:
        tot["idx"]+=1; continue
    ops=[k for k in range(len(sg)) if k not in inv]
    if not inv: continue
    tot["scenes"]+=1
    if not ops: tot["scenes_no_op"]+=1
    for k in inv:
        tot["inv_groups"]+=1
        if k in q[sid]: tot["inv_queued"]+=1
        v=cens.get((sid,k),"strict/not-in-census" if k in q[sid] else "-")
        tot["verdict:"+v]+=1
        if (sid,k) in triv: tot["in_start_trivial_tsv"]+=1
        out.append(f"{sid}\t{k}\t{v}\tops={ops}")
print(dict(tot)); print("\n".join(out))
