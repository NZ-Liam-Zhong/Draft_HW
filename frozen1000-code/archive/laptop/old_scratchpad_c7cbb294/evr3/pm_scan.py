import json,glob,os,sys
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for d in sys.argv[1:]:
    for f in glob.glob(d+"/*/twin/twin_info.json"):
        sid=f.split("/")[-3]
        try: i=json.load(open(f))
        except Exception: continue
        live=f"{W}/{sid}__level1/twin_info.json"
        try: L=json.load(open(live)); lpm=len(L.get("pose_map") or {}); lerr=bool(L.get("pose_map_error"))
        except Exception: lpm,lerr=-1,None
        if i.get("pose_map_error"):
            print("PMERR",os.uname()[1],d.split("/")[-1],sid,"live_pose_map",lpm,"live_err",lerr)
