import json,sys,os
for s in sys.argv[2:]:
    f=f"{sys.argv[1]}/{s}/l1/level1_result.json"
    if not os.path.exists(f): print("WHY",s,"no result"); continue
    d=json.load(open(f))
    bad=[]
    for c in d["checks"]:
        if c["pass"] is False:
            det=c.get("detail") or {}
            k=[x for x in ("box","film_points_inside_item","film_supports_item","mode","unsupported_above_rim","bag_test_point") if x in det]
            bad.append(f'{c["check"]["measure"]}({c["check"]["args"].get("a")},{str(c["check"]["args"].get("b"))[:20]})={str(c["value"])[:10]} '+";".join(f"{x}={str(det[x])[:40]}" for x in k))
    print("WHY",s,"stable",d.get("stable"),"breaks",len(d.get("joint_breaks") or []),"unm",len(d.get("unmeasurable") or []),"|"," || ".join(bad)[:900])
