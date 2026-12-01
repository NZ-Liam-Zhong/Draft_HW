import json,glob,sys
for f in sorted(glob.glob(sys.argv[1]+"/*/l1/level1_result.json")):
    d=json.load(open(f)); sid=f.split("/")[-3]
    print("==",sid,"pass",d["pass"],"checks",d["checks_pass"],"unm",[u.get("why","")[:80] for u in d.get("unmeasurable") or []])
    for c in d["checks"]:
        a=c["check"].get("args") or {}
        if c["check"]["measure"] in ("containment","mechanism_state") or not c["pass"]:
            det=c.get("detail") or {}
            print("  ","OK " if c["pass"] else "BAD",c["check"]["measure"],a.get("a"),a.get("b"),c["value"],{k:det.get(k) for k in ("film_points_inside_item","pocket","mode","box") if k in det})
