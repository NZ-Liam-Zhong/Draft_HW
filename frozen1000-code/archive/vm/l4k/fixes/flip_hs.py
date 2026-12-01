# flip_hs.py SID MEASURE NAME... : holds_at_start false -> true (text-level) on the MEASURE checks whose args.a is a NAME
import json, re, sys
sid, meas, names = sys.argv[1], sys.argv[2], set(sys.argv[3:])
p = f"{sid}/staged/twin/task.json"; s = open(p).read()
parts = re.split(r'(?=\{\s*"measure"\s*:)', s); out = []; n = 0
for part in parts:
    m = re.match(r'\{\s*"measure"\s*:\s*"' + re.escape(meas) + '"', part)
    a = re.search(r'"a"\s*:\s*"([^"]+)"', part)
    if m and a and a.group(1) in names:
        new = re.sub(r'"holds_at_start"\s*:\s*false', '"holds_at_start": true', part, count=1); n += new != part; part = new
    out.append(part)
s2 = "".join(out); json.loads(s2); assert n == len(names), n; open(p, "w").write(s2)
z = json.load(open(f"{sid}/ZM_EDITS.json"))
z["applied"] = [x for x in z["applied"] if "->" in x] + [f"task.json {meas}({', '.join(sorted(names))}): holds_at_start false -> true (measured true at the start; minor task tweak)"]
json.dump(z, open(f"{sid}/ZM_EDITS.json", "w"), indent=1); print(sid, "flipped", n)
