import json,glob,os,sys
root=sys.argv[1]
for d in sorted(glob.glob(root+"/*/out")):
    sid=d.split("/")[-2]
    try: v=open(d+"/verdict.txt").read().split("\t")[1]
    except Exception: v="?"
    row=[]
    try:
        p=json.load(open(d+"/plan.json"))
        for b in p["bags"]:
            kinds={}
            for i in b["items"]:
                k=i["kind"]+("" if i["kind"]!="soft" else ("/cloth" if i.get("cloth") else "/volume")); kinds[k]=kinds.get(k,0)+1
            row.append("%s[%dx%d]<-%s%s%s" % (b["bag"], round(b["mouth_width_m"]*1000), round(b["bag_depth_m"]*1000), kinds, (" in "+b["parent_bag"]) if b["parent_bag"] else "", " tight" if b.get("top_pin",{}).get("mouth_tight") else ""))
    except Exception as e: pass
    print(sid, v, "; ".join(row)[:600], sep="\t")
