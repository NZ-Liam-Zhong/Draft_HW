import json,os,sys
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
RIGID=("ObjectSpec","StaticSpec","ArticulatedSpec","AssetSpec","")
for sid in open(sys.argv[1]).read().split():
    t=f"{W}/{sid}__level1"; b=f"{W}/{sid}__isaac"
    if not os.path.exists(f"{t}/doability/goal.json"): continue
    try:
        task=json.load(open(f"{t}/task.json")); info=json.load(open(f"{t}/twin_info.json")); man=json.load(open(f"{b}/manifest.json"))
    except Exception: continue
    regs=info.get("regions") or {}; B=info.get("bodies") or {}
    mt={m["name"]:m.get("type") for m in man.get("mechanisms") or []}
    tags=set()
    for c in (task.get("success") or {}).get("checks") or []:
        a=c.get("args") or {}; m=c.get("measure")
        if m=="mechanism_state" and mt.get(a.get("a"))=="seal": tags.add("seal")
        if m=="mechanism_state" and mt.get(a.get("a"))=="switch": tags.add("switch")
        if m=="mechanism_state" and "stamped" in a: tags.add("stamped")
        if m=="containment" and isinstance(a.get("b"),str):
            k=str((B.get(a["b"]) or {}).get("kind",""))
            if k not in RIGID: tags.add("defcont")
            elif a["b"] not in regs: tags.add("objcont")
        if m=="upright" and a.get("axis") is not None and not isinstance(a.get("axis"),str): tags.add("upright_axis")
        if m=="speed": tags.add("speed")
        if m in ("fill_fraction","joint_cycles"): tags.add(m)
        if a.get("statistic"): tags.add("statistic")
        if any(k in a for k in ("a_set","b_set","feature_a","feature_b","a_feature","b_feature","particle_set")) or any(str(a.get(k,"")).endswith(("_centroid","_tip")) for k in ("point_a","point_b")): tags.add("psets")
        for k in ("a","b","region","frame"):
            v=a.get(k)
            if isinstance(v,dict) or (isinstance(v,str) and (v in regs or k in ("region","frame"))): tags.add("region")
    if tags: print(sid,"TAGS",",".join(sorted(tags)))
