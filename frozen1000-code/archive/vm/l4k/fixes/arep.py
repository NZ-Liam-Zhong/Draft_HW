import json, sys
for s in sys.argv[1:]:
    out = []
    for f in ("before/isaac_check.json", "rep2_isaac_check.json", "rep3_isaac_check.json"):
        try:
            c = json.load(open(f"{s}/{f}"))
            w = max([(v.get("max_point_motion_m") or 0) for v in c["deformables"]] or [0])
            out.append(("S" if c["strict_ok"] else ("R" if c["ok"] else "F")) + "%.0fmm" % (w * 1000))
        except Exception as e:
            out.append("ERR " + type(e).__name__)
    print(s[:55], out)
