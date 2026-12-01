import json, sys
# rd.py RESULT_DIR... : pass/stable + per-check value/pass + worst motion
for d in sys.argv[1:]:
    r = json.load(open(d + "/level1_result.json"))
    print(d, "pass", r.get("pass"), "stable", r.get("stable"), "moved>20mm", [b.split("/")[2] for b in (r.get("bodies_moved_over_20mm_after_settle") or [])], "worst", (r.get("worst_motion_after_settle") or [None])[0])
    for c in r["checks"]: print("   ", c["check"].get("predicate"), c["check"]["pred_args"], c["check"]["measure"], round(c["value"], 4), c["pass"], (c.get("detail") or {}).get("origin"))
