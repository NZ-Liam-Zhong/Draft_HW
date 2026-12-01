import json,glob,os
W=os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for m in sorted(glob.glob(W+"/*__isaac/manifest.json")):
    try: d=json.load(open(m))
    except Exception: continue
    for x in d.get("mechanisms") or []:
        if x.get("type") in ("seal","stick"):
            p=x.get("params") or {}
            print(os.path.basename(os.path.dirname(m))[:-7], x["type"], x["name"], "att" if p.get("attachments") else "-", "soft" if (p.get("soft") or {}).get("attachment") else "-", "rp" if p.get("rel_pose") else "-", len(x.get("bodies") or []), {s:len(i.get("joints") or []) for s,i in (x.get("states") or {}).items()}, (x.get("break") or {}).get("from_state"))
