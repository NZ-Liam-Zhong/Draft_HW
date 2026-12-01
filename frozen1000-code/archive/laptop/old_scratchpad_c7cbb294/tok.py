import json, glob, sys
tot = {"input": 0, "cached": 0, "output": 0, "sessions": 0}
for f in glob.glob(sys.argv[1]):
    best = None
    for line in open(f, errors="replace"):
        if '"usage"' not in line:
            continue
        try:
            j = json.loads(line)
        except Exception:
            continue
        u = j.get("usage") or (j.get("msg") or {}).get("usage") or {}
        if u:
            tot["input"] += u.get("input_tokens", 0); tot["cached"] += u.get("cached_input_tokens", 0); tot["output"] += u.get("output_tokens", 0)
            best = 1
    tot["sessions"] += 1 if best else 0
print(json.dumps(tot))
