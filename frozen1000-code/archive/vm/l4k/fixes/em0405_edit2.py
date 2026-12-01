import json, re
src = "caryx__EM1-0405/shipped/twin/task.json"; dst = "caryx__EM1-0405/staged/twin/task.json"
s = open(src).read()
assert s.count('"holds_at_start": false') == 2
s = s.replace('"holds_at_start": false', '"holds_at_start": true')
add = (" FIX 2026-11-12: holds_at_start is true for both checks: spatially the task is a no-op (the camera ends lens-up"
       " in return_zone where it starts, hands clear), so both hold at the start under a spatial evaluator; completion"
       " is only the ordered right-hand contact sequence in args.after_contact_sequence, which an evaluator must"
       " implement to score this task (doab_eval and level1 do not).")
m = re.search(r'("notes":\s*)("(?:[^"\\]|\\.)*")', s); assert m
old = json.loads(m.group(2)); new = json.dumps(old + add)
s = s[:m.start(2)] + new + s[m.end(2):]
json.loads(s); open(dst, "w").write(s); print("ok")
