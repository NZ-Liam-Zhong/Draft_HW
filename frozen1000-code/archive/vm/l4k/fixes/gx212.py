import json, re
p = "egoinfinity__GX011212_d29fc8bb7779/staged/twin/task.json"; s = open(p).read(); t = json.loads(s)
# drop the winding_reel check (text-level, keeps formatting)
m = re.search(r',\s*\{\s*"measure"\s*:\s*"joint_position"[^{}]*"winding_reel"[^{}]*\}[^{}]*\}', s) or \
    re.search(r'\{\s*"measure"\s*:\s*"joint_position"[^{}]*\{[^{}]*"winding_reel"[^{}]*\}[^{}]*\}\s*,', s)
assert m, "check not found"
s2 = s[:m.start()] + s[m.end():]
t2 = json.loads(s2); assert len(t2["success"]["checks"]) == len(t["success"]["checks"]) - 1
assert not any(c.get("args", {}).get("joint") == "winding_reel" for c in t2["success"]["checks"])
add = (" FIX 2026-11-12: joint_position(tape_measure, winding_reel) <= -17 rad removed: a revolute angle read from poses wraps"
       " to +-2pi (cannot express 2.7 turns), and -17 rad exceeds what the 0.320 m band allows before the pin reaches the"
       " latch ears (~0.266 m wound, ~15 rad). The retraction is still scored by distance(latch_pin, tape_measure) <= 0.07"
       " (the latched pin sits 0.050 m from the case origin).")
mm = re.search(r'("notes":\s*)("(?:[^"\\]|\\.)*")', s2); assert mm
s2 = s2[:mm.start(2)] + json.dumps(json.loads(mm.group(2)) + add) + s2[mm.end(2):]
json.loads(s2); open(p, "w").write(s2); print("ok")
