import json,sys
L=json.load(open(sys.argv[1]))
print({k:(v if not isinstance(v,(list,dict)) else len(v)) for k,v in L.items()})
for k in ("log","messages","routine_log"):
    for x in L.get(k,[]) or []:
        print("LOG", str(x)[:300])
for c in L.get("commands",[])[:200]:
    print("CMD", json.dumps(c)[:220])
