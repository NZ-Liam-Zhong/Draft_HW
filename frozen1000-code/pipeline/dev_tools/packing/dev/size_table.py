import json,glob,sys,math
root=sys.argv[1]
print("sid\tplan\tbags\titems\tkinds\tfilm_node_spacing_mm\tsmallest_part_footprint_mm\tratio_min\tclass")
for d in sorted(glob.glob(root+"/*/out")):
    sid=d.split("/")[-2]
    try: v=open(d+"/verdict.txt").read().split("\t")[1]
    except Exception: v="?"
    try: p=json.load(open(d+"/plan.json"))
    except Exception: p={"bags":[]}
    if not p["bags"]:
        print(sid,v,0,0,"-","-","-","-","NO_FILM_PACK",sep="\t"); continue
    kinds={}; rmin=None; sp_=[]; fp=[]
    for b in p["bags"]:
        sp=math.sqrt(2*b["mouth_width_m"]*b["bag_depth_m"]/max(b["n_pts"],1))*1000; sp_.append(sp)
        for i in b["items"]:
            k=i["kind"]+("" if i["kind"]!="soft" else ("/cloth" if i.get("cloth") else "/volume")); kinds[k]=kinds.get(k,0)+1
            e=i.get("ext_sorted_m")
            if e and i["kind"] in ("rigid","multi"):
                w=e[1]*1000; fp.append(w); r=w/sp; rmin=r if rmin is None else min(rmin,r)
    n=sum(kinds.values())
    cls=("ABOVE(>=2x)" if rmin is not None and rmin>=2 else "BELOW(<2x)" if rmin is not None else "NO_RIGID_SIZE")
    print(sid,v,len(p["bags"]),n,json.dumps(kinds),"%.0f-%.0f"%(min(sp_),max(sp_)),("%.0f"%min(fp)) if fp else "-",("%.1f"%rmin) if rmin is not None else "-",cls,sep="\t")
