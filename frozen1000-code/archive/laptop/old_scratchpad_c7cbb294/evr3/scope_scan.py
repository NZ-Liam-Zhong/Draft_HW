import json,os,sys
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
RIGID=("ObjectSpec","StaticSpec","ArticulatedSpec","AssetSpec","")
for sid in open(sys.argv[1]).read().split():
    t=f"{W}/{sid}__level1"; b=f"{W}/{sid}__isaac"
    if not os.path.exists(f"{t}/doability/goal.json"):
        print(sid,"NOGOAL"); continue
    try:
        task=json.load(open(f"{t}/task.json")); info=json.load(open(f"{t}/twin_info.json")); man=json.load(open(f"{b}/manifest.json"))
    except Exception as e:
        print(sid,"ERR",type(e).__name__); continue
    checks=(task.get("success") or {}).get("checks") or []
    regs=info.get("regions") or {}; B=info.get("bodies") or {}
    mt={m["name"]:m.get("type") for m in man.get("mechanisms") or []}
    tags=set()
    for c in checks:
        a=c.get("args") or {}; m=c.get("measure")
        if m=="mechanism_state" and mt.get(a.get("a"))=="seal": tags.add("seal")
        if m=="containment" and isinstance(a.get("b"),str) and str((B.get(a["b"]) or {}).get("kind","")) not in RIGID: tags.add("defcont")
        for k in ("a","b","region","frame"):
            v=a.get(k)
            if isinstance(v,dict) or (isinstance(v,str) and (v in regs or k in ("region","frame"))): tags.add("region")
    if tags: print(sid,"TAGS",",".join(sorted(tags)))
