import json, re
s_id = "reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370"
m = json.load(open(f"{s_id}/staged/isaac/manifest.json"))
js = m["joints"]; items = js.items() if isinstance(js, dict) else [(j.get("path"), j) for j in js]
for k, v in items:
    if "press_2" in str(k): print("joint", k, {x: v.get(x) for x in ("lower", "upper", "lower_limit", "upper_limit", "limits", "type")} if isinstance(v, dict) else v)
p = f"{s_id}/staged/twin/task.json"; s = open(p).read()
parts = re.split(r'(?=\{\s*"measure"\s*:)', s); out = []; n = 0
for part in parts:
    if re.match(r'\{\s*"measure"\s*:\s*"joint_position"', part) and '"press_2"' in part:
        new = re.sub(r'("value"\s*:\s*)-0\.00042', r'\g<1>-0.001', part, count=1); n += new != part; part = new
    out.append(part)
s2 = "".join(out); json.loads(s2); assert n == 3, n; open(p, "w").write(s2)
z = json.load(open(f"{s_id}/ZM_EDITS.json")); v = json.load(open(f"{s_id}/VERIFY.json"))
z["applied"] = [x for x in v.get("edits", []) if "->" in x] + ["task.json joint_position(speaker_1..3, press_2) <= -0.00042 -> <= -0.001 (spring sag at the start reads -0.0007; minor task tweak, coordinator-approved)"]
json.dump(z, open(f"{s_id}/ZM_EDITS.json", "w"), indent=1); print("edited", n)
