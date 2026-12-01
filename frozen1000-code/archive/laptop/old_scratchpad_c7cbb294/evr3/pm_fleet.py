import json, glob, os, socket, re
H = os.path.expanduser("~/rss")
pats = [H + "/robosimstudio/examples/live/twins/*__level1/twin_info.json",
        H + "/doab_level1/*/twin_info.json", H + "/doab_level1/*/*/twin_info.json",
        H + "/fixes*/*/twin_info.json", H + "/fixes*/*/*/twin_info.json", H + "/fixes*/*/*/*/twin_info.json",
        H + "/l1eval/*/*/twin_info.json"]
seen = set()
for pat in pats:
    for f in glob.glob(pat):
        if f in seen: continue
        seen.add(f)
        try: i = json.load(open(f))
        except Exception: continue
        e = i.get("pose_map_error")
        if not e: continue
        m = re.search(r"(egoinfinity__[^/]+?|openaoe__[^/]+?|caryx__[^/]+?|holoassist__[^/]+?|eval_\d+__[^/]+?)(?:__level1|__fixed__level1)?(?:/|$)", f)
        sid = m.group(1) if m else f
        sid = re.sub(r"__(level1|fixed)$", "", sid)
        d = os.path.dirname(f)
        l1 = [p for p in (d + "/doability/level1/level1_result.json",) if os.path.exists(p)]
        root = f.split("/staged/")[0] if "/staged/" in f else None
        verify = root and os.path.exists(root + "/VERIFY.json")
        print(json.dumps({"vm": socket.gethostname(), "sid": sid, "f": f, "err": e[:60], "retried": bool(i.get("pose_map_retried")),
                          "l1": bool(l1), "staged_verify": bool(verify), "mtime": int(os.path.getmtime(f))}))
