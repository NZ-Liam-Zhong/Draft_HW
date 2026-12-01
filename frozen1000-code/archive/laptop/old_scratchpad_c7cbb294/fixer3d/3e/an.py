import json,sys
for d in sys.argv[1:]:
    r=json.load(open(d+"/level1_result.json"))
    print("==",d,"pass",r["pass"],"stable",r["stable"],"dgok",r.get("deformable_goal_ok"))
    print(" moved",json.dumps(r.get("bodies_moved_over_20mm_after_settle"))[:600])
    print(" worst",json.dumps(r.get("worst_motion_after_settle"))[:300])
    print(" breaks",json.dumps(r.get("joint_breaks"))[:300])
    for k in ("deformable_goal_shape","deformable_goal_drift","deformable_goal_vs_written","deformable_goal_interpenetration"):
        print(" ",k,json.dumps(r.get(k))[:500])
    print(" strips",json.dumps(r.get("seal_strip_motion_after_settle"))[:300])
    for c in r["checks"]:
        if not c["pass"]: print(" FAIL",c["check"]["args"],c.get("value"),json.dumps(c.get("detail"))[:700])
