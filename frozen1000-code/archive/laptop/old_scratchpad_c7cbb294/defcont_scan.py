import json,glob,os,socket
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for g in glob.glob(W+"/*__level1/doability/level1/level1_result.json"):
    try: d=json.load(open(g))
    except Exception: continue
    n=sum(1 for c in d.get("checks") or [] if (c.get("detail") or {}).get("box")=="deformable_points_aabb")
    if n: print(socket.gethostname(),g.split("/")[-4][:-8],n,"pass=",d.get("pass"))
