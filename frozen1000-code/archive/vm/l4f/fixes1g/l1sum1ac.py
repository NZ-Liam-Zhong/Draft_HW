import json,sys
for d in sys.argv[1:]:
    try: r=json.load(open(d+"/level1/level1_result.json"))
    except Exception as e: print(d,e); continue
    print("==",d.split("__")[1][:8],d.split("/")[-1],"pass",r.get("pass"),"checks",r.get("checks_pass"),"stable",r.get("stable"),"dgok",r.get("deformable_goal_ok"))
    print("  fail",[c[:3] for c in r.get("checks",[]) if (c.get("pass") if isinstance(c,dict) else c[-1]) is not True][:8] if False else "")
    for k in ("bodies_moved_over_20mm_after_settle","worst_motion_after_settle","deformable_goal_drift","deformable_goal_interpenetration","seal_strip_motion_after_settle","joint_breaks"):
        print("  ",k, json.dumps(r.get(k))[:600])
