import json,sys
for d in sys.argv[1:]:
    try: r=json.load(open(d+"/pack_result.json"))
    except Exception as e: print("==",d,e); continue
    rs=r.get("release_settle") or {}; g=r.get("gate") or {}; l=r.get("level1") or {}
    sh=lambda k:"/".join(k.split("/")[-2:])
    print("==",d.split("__")[1][:8]+"/"+d.split("/")[-1], "err",r.get("error"), "settled",rs.get("settled"),rs.get("settle_s"),"usd_stale_max",rs.get("usd_vs_physx_before_release_max_m"))
    if rs.get("usd_vs_physx_gt_1mm"): print("  stale>1mm n=",len(rs["usd_vs_physx_gt_1mm"]), sorted(rs["usd_vs_physx_gt_1mm"].items(),key=lambda x:-x[1])[:4])
    print("  tilt>3",{sh(k):v for k,v in (rs.get("item_tilt_deg") or {}).items() if v>3})
    print("  drift>5mm",{sh(k):v for k,v in (rs.get("item_drift_m") or {}).items() if v>.005},"other>1cm",{sh(k):v for k,v in (rs.get("other_moved_bodies_gt_1mm_written_to_goal") or {}).items() if v>.01})
    print("  gate",g.get("pass"),g.get("film_points_inside_items"),[c["a"] for c in g.get("checks",[]) if not c["pass"]])
    print("  L1",l.get("pass"),"stable",l.get("stable"),l.get("failing"))
