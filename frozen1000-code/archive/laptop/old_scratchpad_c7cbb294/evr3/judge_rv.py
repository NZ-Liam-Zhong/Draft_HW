import json,os,sys,glob
F=os.path.expanduser("~/rss/fixes")
for d in sorted(glob.glob(sys.argv[1]+"/*/")):
    s=d.rstrip("/").split("/")[-1]
    st=d+"start/measure_start.json"; l1=d+"l1/level1_result.json"
    if not os.path.exists(st): continue
    v=json.load(open(os.path.join(F,s,"VERIFY.json")))
    claim_goal = str(v.get("goal_valid_after"))=="True" or "GOAL VALID" in str(v.get("level1",""))
    S=json.load(open(st)); dis=[r for r in S["checks"] if r.get("agrees_with_holds_at_start") is False]
    ti=json.load(open(d+"twin/twin_info.json")); pm=len(ti.get("pose_map") or {}); pme=ti.get("pose_map_error")
    out={"sid":s,"pose_map":pm,"pose_map_error":(pme or "")[:50],"start_stable":S.get("stable"),"start_disagree":len(dis),
         "start_disagree_list":[(r["check"]["measure"],r["check"]["args"].get("a")) for r in dis][:4],"claimed_goal_valid":claim_goal}
    if os.path.exists(l1):
        L=json.load(open(l1)); out.update(l1_pass=L["pass"], l1_unm=len(L.get("unmeasurable") or []),
            l1_fail=[(c["check"]["measure"],c["check"]["args"].get("a"),str(c["value"])[:10]) for c in L["checks"] if c["pass"] is False][:4])
    ok = out["start_stable"] and out["start_disagree"]==0 and (not claim_goal or out.get("l1_pass") is True)
    out["VERDICT"]="PASS" if ok else "FAIL"
    print("RV",json.dumps(out))
