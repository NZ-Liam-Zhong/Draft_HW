import json,sys,os,glob
hits=json.load(open(sys.argv[1]))
H=os.path.expanduser("~/rss")
for sid,rs in hits.items():
    for r in rs:
        f=r["file"].replace("~/rss",H)
        if not os.path.exists(f): continue
        pkg=f.split("/original/")[0] if "/original/" in f else None
        if not pkg: continue
        root=pkg[:-len("/staged")] if pkg.endswith("/staged") else pkg
        info=next((p for p in (pkg+"/doab/doab_info.json",root+"/doab/doab_info.json") if os.path.exists(p)),None)
        task=next((p for p in (pkg+"/doab/task_rss.json",root+"/doab/task_rss.json") if os.path.exists(p)),None)
        names={}
        if info:
            d=json.load(open(info))
            def walk(o):
                if isinstance(o,dict):
                    for k,v in o.items():
                        if isinstance(v,dict) and v.get("asset_root"): names[v["asset_root"].split("/")[-1]]=k
                        else: walk(v)
            walk(d)
        refs={}
        if task:
            t=json.load(open(task)); ch=(t.get("success") or {}).get("checks") or []
            for b in r["bodies"]:
                n=0; kinds=set()
                for c in ch:
                    s=json.dumps(c.get("args"))
                    if "/"+b+"/" in s or s.endswith("/"+b+'"') or ('"'+b+'"') in s:
                        n+=1; kinds.add(("frame" if '"frame": "/World/'+b in s else c["measure"]))
                refs[b]=[n,sorted(kinds)]
        print(json.dumps({"sid":sid,"pkg":pkg.replace(H,"~/rss"),"bodies":{b:{"name":names.get(b),"checks":refs.get(b)} for b in r["bodies"]}}))
        break
