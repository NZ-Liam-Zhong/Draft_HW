import json, glob, os, sys
H = os.path.expanduser("~/rss")
for t in sys.argv[1:]:
    d = f"{H}/robosimstudio/examples/live/twins/{t}"; r = f"{H}/results/{t}"
    print("########", t)
    l = json.load(open(f"{d}/lint.json"))
    f = l.get("findings") or []
    print("lint findings:", len(f), [ (x.get("level") or x.get("severity"), x.get("code") or x.get("kind"), str(x.get("msg") or x.get("message") or "")[:90]) for x in f][:8])
    i = json.load(open(f"{r}/isaac/isaac_check.json"))
    print("isaac keys:", [k for k in i if k not in ("deformables","rigids","bodies","stage")])
    for k in ("ok","strict_ok","mode","verdict","rigid_bodies","n_rigid","settle_steps","max_rigid_motion_m","rigid_ok","deformables_ok","penetration_ok"):
        if k in i: print("  ", k, "=", i[k])
    rb = i.get("rigids") or i.get("bodies") or []
    if isinstance(rb, list): print("  rigid entries:", len(rb), "max motion", max([b.get("max_motion_m", b.get("max_point_motion_m", 0)) or 0 for b in rb], default=None))
    for dd in i.get("deformables", []): print("  def", dd["prim"].split("/")[-1], dd["points"], "max_motion_mm", round(dd["max_point_motion_m"]*1000,1))
    task = json.load(open(f"{d}/task.json"))
    print("success:", json.dumps(task.get("success") or task.get("conditions") or task.get("goal"))[:900])
    print("cmp rounds:", len(glob.glob(f"{d}/run/cmp_*_beside.png")))
    # token usage from stream-json
    tin = tout = tc = 0; turns = 0; last = None
    for p in glob.glob(f"{H}/runner/logs/{t}/*.jsonl"):
        for line in open(p, errors="ignore"):
            try: e = json.loads(line)
            except Exception: continue
            if e.get("type") == "result": last = e.get("stats") or e.get("usage")
            if e.get("type") in ("tool_use",): turns += 1
    print("tool calls:", turns, "result stats:", json.dumps(last)[:500] if last else None)
    s = json.load(open(f"{r}/status.json"))
    print("status:", {k: s.get(k) for k in ("outcome","total_seconds","agent_seconds","model","attempts")})
