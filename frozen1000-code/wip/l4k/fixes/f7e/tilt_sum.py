import json, sys
for f in sys.argv[1:]:
    try: r = json.load(open(f))
    except Exception as e: print(f, "n/a", e); continue
    b = r["rows"][-1]["bodies"]; t = r["rows"][-1]["t"]
    print(f, t, {k: (v["dx_mm"], v["v_mps"]) for k, v in b.items()})
