import json,glob,os,socket
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for t in sorted(glob.glob(W+"/*__level1")):
    if not os.path.exists(t+"/doability/level1/level1_result.json") or not os.path.exists(t+"/doability/goal.json"): continue
    try: task=json.load(open(t+"/task.json"))
    except Exception: continue
    ks=set()
    for c in (task.get("success") or {}).get("checks") or []:
        if c.get("measure")=="upright":
            ks|={k for k in (c.get("args") or {}) if k.startswith("axis") or k=="local_axis"}
    if ks: print(socket.gethostname(), os.path.basename(t)[:-8], ",".join(sorted(ks)))
