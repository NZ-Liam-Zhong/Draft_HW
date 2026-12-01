import glob, json
for d in sorted(glob.glob("/tmp/chist/*/")):
    for f in ("doab/measure_start.json", "l1/level1_result.json"):
        try:
            r = json.load(open(d + f))
        except Exception as e:
            print(d.split("/")[3][:24], f[:6], "missing", type(e).__name__); continue
        print("==", d.split("/")[3][:24], f[:6], "pass", r.get("pass"), "stable", r.get("stable"), r.get("error"))
        for c in r["checks"]:
            print("  ", c["check"]["measure"], json.dumps(c["check"]["args"])[:60], c["check"]["op"], c["check"]["value"], "->",
                  c["value"], c["pass"], c.get("agrees_with_holds_at_start", ""), (c.get("unmeasurable") or "")[:90])
print(open("/tmp/chist/finished.txt").read())
