import json,os,glob,socket
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for d in sorted(glob.glob("/tmp/rs_PM/*/")):
    s=d.rstrip("/").split("/")[-1]
    f=d+"l1/level1_result.json"
    if not os.path.exists(f): print(json.dumps({"vm":socket.gethostname(),"sid":s,"new":None})); continue
    r=json.load(open(f)); ti=json.load(open(d+"twin/twin_info.json"))
    old=None
    try: old=json.load(open(f"{W}/{s}__level1/doability/level1/level1_result.json")).get("pass")
    except Exception: pass
    print(json.dumps({"vm":socket.gethostname(),"sid":s,"new":r.get("pass"),"old_live":old,"pm_ok":not ti.get("pose_map_error"),
      "pm_n":len(ti.get("pose_map") or {}),"unm":len(r.get("unmeasurable") or []),"stable":r.get("stable"),
      "fail":[(c["check"]["measure"],c["check"]["args"].get("a"),str(c["value"])[:10]) for c in r["checks"] if c["pass"] is False][:3]}))
