import json,glob,sys
for f in sorted(glob.glob(sys.argv[1]+"/*/doab/measure_start.json")):
    d=json.load(open(f)); sid=f.split("/")[-3]; ch=d["checks"]
    print("==",sid[:50],"start pass",sum(1 for c in ch if c["pass"] is True),"/",len(ch),"none",sum(1 for c in ch if c["pass"] is None))
    for c in ch:
        a=c["check"]["args"]
        if c["pass"] is not False: print("   ",c["pass"],c["check"]["measure"],json.dumps(a)[:110],str(c["value"])[:20],json.dumps({k:(c.get("detail") or {}).get(k) for k in ("mode","history_deferred","history_pending","soft_attachment_enabled")})[:160])
for f in sorted(glob.glob(sys.argv[1]+"/*/l1/level1_result.json")):
    d=json.load(open(f)); print("L1",f.split("/")[-3][:50],"pass",d["pass"],"needs_l2",d.get("needs_level2_history"))
