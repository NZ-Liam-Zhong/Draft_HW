import json,sys,os
for s in sys.argv[1:]:
    f=f"{s}/ref1g/level1/level1_result.json"
    if not os.path.exists(f): print(s[:30],"NO_RESULT"); continue
    r=json.load(open(f)); fl=[c for c in r["checks"] if not c["pass"]]
    print(s[:30], "PASS" if r["pass"] else "FAIL", f"checks {len(r['checks'])-len(fl)}/{len(r['checks'])}", "stable",r["stable"], "dgo",r.get("deformable_goal_ok"),
      "| fail:",[(c["check"]["args"].get("a"),c["check"]["args"].get("b"),round(c["value"],3) if isinstance(c["value"],(int,float)) else str(c["value"])[:20]) for c in fl][:5],
      "| moved:",[(m["body"].split("/")[-1],round(m["m"]*1000)) for m in (r.get("worst_motion_after_settle") or [])[:3]] if not r["stable"] else "",
      "| drift:",{k:round(v["p95_m"]*1000) for k,v in (r.get("deformable_goal_drift") or {}).items()}, "pen:",r.get("deformable_goal_interpenetration"), "unm:",str(r.get("unmeasurable"))[:80])
