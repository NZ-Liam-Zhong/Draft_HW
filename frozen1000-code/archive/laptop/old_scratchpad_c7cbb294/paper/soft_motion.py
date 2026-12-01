import os, json
B="/mnt/nas/Finished_Scenes/rss/"; out=[]
for s in sorted(os.listdir(B)):
    if s.startswith("_"): continue
    try: c=json.load(open(B+s+"/isaac/isaac_check.json"))
    except Exception: continue
    D=c.get("deformables") or []
    if not D or not c.get("ok"): continue
    mv=sorted(((d.get("max_point_motion_m") or 0), d["prim"].split("/")[-1]) for d in D)
    out.append((s, mv[-1][0], mv[-1][1], len(D), sum(1 for m,_ in mv if m>0.05), sum(1 for m,_ in mv if m>0.1), sum(1 for m,_ in mv if m>0.2), c.get("tolerance")))
json.dump(out, open("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/paper/soft_motion.json","w"))
print(len(out), "accepted soft scenes")
for t in (0.05,0.1,0.15,0.2,0.3,0.5,1.0):
    print(f"worst piece > {int(t*1000)} mm: {sum(1 for o in out if o[1]>t)} scenes")
