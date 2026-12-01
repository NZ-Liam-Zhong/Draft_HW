import json, sys, pathlib
d = pathlib.Path(sys.argv[1])
r = json.load(open(d / "level2" / "level2_result.json"))
ch = r.get("checks", [])
k = sum(c["pass"] is True for c in ch); n = len(ch)
valid = r.get("valid")
if r.get("pass") and valid is not False and k == n and n:
    v = f"DOABLE {k}/{n}"
elif k and valid is not False:
    v = f"PARTIAL {k}/{n}"
else:
    v = f"NOT SHOWN {k}/{n}" + ("" if valid is not False else " (invalid: " + "; ".join(r.get("invalid_reasons", []))[:200] + ")")
line = f"{d.name}: {v} | valid={valid} finger_peak={r.get('finger_force_peak_n')}N palm_steps={(r.get('palm_contacts') or {}).get('count_steps')} sim={r.get('sim_s')}s wall={r.get('wall_s')}s"
(d / "level2" / "verdict.txt").write_text(line + "\n")
print(line)
