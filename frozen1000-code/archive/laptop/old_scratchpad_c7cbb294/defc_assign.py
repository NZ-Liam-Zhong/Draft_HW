import sys,collections
seen=set(); per=collections.defaultdict(list); load=collections.Counter()
skip={"egoinfinity__raw_81aae0002258"}
rows=[l.split() for l in open(sys.argv[1]) if l.strip()]
by=collections.defaultdict(list)
for r in rows: by[r[1]].append(r[0])
for s,vms in sorted(by.items(), key=lambda kv: len(kv[1])):
    if s in skip: continue
    vm=min(vms,key=lambda v: load[v]); load[vm]+=1; per[vm].append(s)
for vm,ss in per.items(): print(vm," ".join(ss))
