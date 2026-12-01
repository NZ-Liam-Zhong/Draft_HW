import glob, json
print(open("/tmp/ctri/finished.txt").read().strip())
for d in sorted(glob.glob("/tmp/ctri/*/")):
    s = d.split("/")[3]
    for f in ("doab/measure_start.json", "l1/level1_result.json"):
        try:
            r = json.load(open(d + f))
        except Exception as e:
            print(s[:24], f[:4], "missing"); continue
        bad = [c for c in r["checks"] if (f.startswith("doab") and c.get("agrees_with_holds_at_start") is False)
               or (f.startswith("l1") and c["pass"] is not True)]
        print(s[:24], f[:4], "pass", r.get("pass"), "checks_pass", r.get("checks_pass"), "stable", r.get("stable"),
              "L2", r.get("needs_level2_history"), "n_bad", len(bad))
        for c in bad[:6]:
            dd = c.get("detail") or {}
            print("    ", c["check"]["measure"], json.dumps(c["check"]["args"])[:60], c["check"]["op"], c["check"]["value"], "->",
                  c["value"], c["pass"], (dd.get("box") or dd.get("mode") or dd.get("frame") or "")[:40], (c.get("unmeasurable") or "")[:60])
