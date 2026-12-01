import json, glob, os
os.chdir("/home/rss/retro/results")
for f in sorted(glob.glob("*/status.json")):
    j = json.load(open(f)); v = j.get("verdict") or {}
    if v.get("class") == "pass" or not j.get("changed_lines"):
        continue
    d = os.path.dirname(f)
    try: m = json.load(open(d + "/isaac/manifest.json")).get("mechanisms") or []
    except Exception: m = []
    try: ic = json.load(open(d + "/isaac/isaac_check.json"))
    except Exception: ic = {}
    st = sorted(set(str(x.get("initial_state")) for x in m))
    worst = (ic.get("rest_failures") or [{}])[0]
    mb = set(b.split("/")[-1] for x in m for b in (x.get("bodies") or []))
    wb = str(worst.get("body", "")).split("/")[-1]
    tag = "JOINED" if wb and wb in mb else ""
    print("%-38s | %-55s | mechs %d %s | worst %s %s" % (j["scene_id"][:38], str(v.get("why"))[:55], len(m), st, wb[:22], tag))
