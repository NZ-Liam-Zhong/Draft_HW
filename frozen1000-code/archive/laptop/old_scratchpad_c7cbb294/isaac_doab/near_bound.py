"""near_bound.py: finished CHECK DEFECT twins whose failing rigid-origin containment has the origin within 1 mm of
the box (outside), from their doability/level1/level1_result.json."""
import glob, json, os
W = os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
for T in sorted(glob.glob(W + "/*__level1")):
    md, res = T + "/doability/DOABILITY_L1.md", T + "/doability/level1/level1_result.json"
    if not (os.path.exists(md) and os.path.exists(res)) or "CHECK DEFECT" not in open(md).read(300):
        continue
    try:
        r = json.load(open(res))
    except Exception:
        continue
    hits = []
    for c in r.get("checks", []):
        d = c.get("detail") or {}
        if c["check"].get("measure") != "containment" or c.get("pass") is not False or d.get("substrate") != "rigid_origin":
            continue
        o, lo, hi = d.get("origin"), d.get("box_lo"), d.get("box_hi")
        if not (o and lo and hi):
            continue
        out = max(max(l - x, x - h, 0.0) for x, l, h in zip(o, lo, hi))
        if out <= 1.5e-3:  # origins are rounded to 0.1 mm in detail
            hits.append((c["check"]["args"].get("a"), round(out, 5)))
    if hits:
        print(os.path.basename(T)[: -len("__level1")], hits[:6])
