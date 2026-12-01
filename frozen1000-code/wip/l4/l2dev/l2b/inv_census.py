import json, sys, glob, os, collections
rows=[]; nsc=0; nh=0
for f in sorted(glob.glob(sys.argv[1]+"/*.json")):
    sid=os.path.basename(f)[:-5]
    try: t=json.load(open(f))
    except Exception: continue
    ch=(t.get("success") or {}).get("checks") or []
    if any(c.get("holds_at_start") for c in ch): nh+=1
    gs=collections.OrderedDict()
    for i,c in enumerate(ch):
        a=(c.get("args") or {})
        key=(c.get("measure"),c.get("op"),json.dumps(c.get("value")),json.dumps(a.get("b")),str(a.get("a")))
        gs.setdefault(key,[]).append(i)
    gl=list(gs.values())
    inv=[k for k,g in enumerate(gl) if all(ch[i].get("holds_at_start") for i in g)]
    op=[k for k,g in enumerate(gl) if k not in inv]
    if inv:
        nsc+=1
        rows.append((sid,len(gl),inv,op))
print("scenes",len(glob.glob(sys.argv[1]+"/*.json")),"with any holds_at_start",nh,"with invariant-only groups",nsc,
      "inv groups",sum(len(r[2]) for r in rows),"scenes with no operative group",sum(1 for r in rows if not r[3]))
for r in rows: print("\t".join(map(str,r)))
