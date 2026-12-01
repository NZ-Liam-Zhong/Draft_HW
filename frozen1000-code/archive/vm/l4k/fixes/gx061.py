import json, re
p = "egoinfinity__GX011061_67f069ed545e/staged/twin/task.json"; s = open(p).read(); t = json.loads(s)
idx = [i for i, c in enumerate(t["success"]["checks"]) if c["measure"] == "upright" and c["args"].get("a") == "product_box"]
assert len(idx) == 1
parts = re.split(r'(?=\{\s*"measure"\s*:)', s); out = []; n = 0
for part in parts:
    if re.match(r'\{\s*"measure"\s*:\s*"upright"', part) and '"product_box"' in part:
        new = re.sub(r'"holds_at_start"\s*:\s*false', '"holds_at_start": true', part, count=1); n += new != part; part = new
    out.append(part)
s2 = "".join(out); json.loads(s2); assert n == 1; open(p, "w").write(s2)
z = json.load(open("egoinfinity__GX011061_67f069ed545e/ZM_EDITS.json"))
z["applied"].append("task.json upright(product_box, concrete_floor): holds_at_start false -> true (it holds at the start: the box starts upright and must stay upright; minor task tweak)")
json.dump(z, open("egoinfinity__GX011061_67f069ed545e/ZM_EDITS.json", "w"), indent=1); print("ok")
