import json,os,sys,glob
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
ids=set(open(sys.argv[1]).read().split()) if len(sys.argv)>1 else None
for t in sorted(glob.glob(W+"/*__level1")):
    sid=os.path.basename(t)[:-8]
    if ids is not None and sid not in ids: continue
    try: info=json.load(open(t+"/twin_info.json")); task=json.load(open(t+"/task.json"))
    except Exception: continue
    B=info.get("bodies") or {}; regs=info.get("regions") or {}
    used={ (c.get("args") or {}).get("b") for c in (task.get("success") or {}).get("checks") or [] if c.get("measure")=="containment"}
    slabs=[]
    for n,b in B.items():
        if "Static" in str(b.get("kind","")) and b.get("pose") and b.get("half"):
            p=b["pose"]; h=b["half"]; slabs.append((n,p[0]-h[0],p[0]+h[0],p[1]-h[1],p[1]+h[1],p[2]+h[2]))
    for rn,r in regs.items():
        if rn not in used: continue
        fr=r.get("frame") or ""
        fo=(B.get(fr) or {}).get("pose",[0,0,0])[:3] if fr else [0,0,0]
        xy=r.get("xy_ranges") or r.get("ranges"); z=r.get("z_range",[0,0.15])
        if not xy: continue
        x0,x1=sorted([fo[0]+xy[0],fo[0]+xy[2]]); y0,y1=sorted([fo[1]+xy[1],fo[1]+xy[3]]); zf=fo[2]+min(z)
        cx,cy=(x0+x1)/2,(y0+y1)/2
        under=[s for s in slabs if s[1]<=cx<=s[2] and s[3]<=cy<=s[4]]
        sup=[s for s in under if abs(s[5]-zf)<=0.01]
        lower=[s for s in under if s[5] < zf-0.02 and s[5] > zf-0.6 and not s[0].startswith(("floor","ground"))]
        if sup and lower:
            print(sid, rn, "floor_z=%.3f"%zf, "on", sup[0][0], "over", sorted(lower,key=lambda s:-s[5])[0][0], "%.3f"%sorted(lower,key=lambda s:-s[5])[0][5])
