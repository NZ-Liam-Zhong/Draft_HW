import json,sys
for f in sys.argv[1:]:
    try: r=json.load(open(f))
    except Exception as e: print(f, "ERR", e); continue
    fails=[(c["check"]["measure"], "/".join(str(v) for v in c["check"]["args"].values()), c.get("value"), (c.get("detail") or {}).get("film_points_inside_item")) for c in r["checks"] if not c.get("pass")]
    print(f.split("/")[-4:-1], "pass", r.get("pass"), "checks", sum(1 for c in r["checks"] if c.get("pass")), "/", len(r["checks"]), "stable", r.get("stable"), "breaks", len(r.get("joint_breaks") or []), "worst", json.dumps(r.get("worst_motion_after_settle"))[:150], "FAILS", fails)
