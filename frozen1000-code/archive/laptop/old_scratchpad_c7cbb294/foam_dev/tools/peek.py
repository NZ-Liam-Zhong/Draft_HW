import json, os, re, sys
root = sys.argv[1]
for s in sorted(os.listdir(root)):
    d = os.path.join(root, s)
    try:
        sp = open(os.path.join(d, "scene.py")).read()
    except Exception:
        continue
    nsp = len(re.findall(r"sponge\(", sp))
    stacky = bool(re.search(r"stack|pile|layer", sp, re.I))
    try:
        j = json.load(open(os.path.join(d, "isaac_check.json")))
    except Exception:
        print(f"{s[:60]:60s} no isaac_check"); continue
    try:
        m = json.load(open(os.path.join(d, "manifest.json")))
        nvol = m.get("counts", {}).get("deformables_volume", 0)
    except Exception:
        nvol = "?"
    # soft names from scene.py: name=... inside sponge(
    defs = j.get("deformables", []) or []
    worst = sorted(defs, key=lambda x: -(x.get("max_point_motion_m") or 0))[:1]
    w = f"{worst[0]['prim'].split('/')[-1]} {worst[0].get('max_point_motion_m')}" if worst else ""
    print(f"{s[:62]:62s} sp={nsp} vol={nvol} stack={int(stacky)} ok={j.get('ok')} tol={j.get('tolerance')} worst={w}")
