import json,os,glob,socket
H=os.path.expanduser("~/rss")
fs=glob.glob(H+"/robosimstudio/examples/live/twins/*__level1/doability/start/measure_start.json")+glob.glob(H+"/fixes/*/doab_out/**/measure_start.json",recursive=True)+glob.glob(H+"/fixes/E_pkgs/*/doab_out/**/measure_start.json",recursive=True)
for f in fs:
    try: d=json.load(open(f))
    except Exception: continue
    ch=d.get("checks") or []
    if not ch: continue
    if "/twins/" in f: sid=f.split("/twins/")[1].split("__level1")[0]
    else: sid=[p for p in f.split("/") if p.startswith(("eval_","egoinfinity","openaoe","caryx"))][0]
    n=len(ch); npass=sum(1 for c in ch if c.get("pass") is True); nunm=sum(1 for c in ch if c.get("pass") is None)
    hs=sum(1 for c in ch if c.get("pass") is True and (c.get("check") or {}).get("holds_at_start") is True)
    print(json.dumps({"sid":sid,"vm":socket.gethostname(),"f":f,"mtime":os.path.getmtime(f),"n":n,"pass":npass,"unm":nunm,"pass_marked_hs":hs}))
