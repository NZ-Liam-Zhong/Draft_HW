import json
p = "caryx__EM1-0405/staged/twin/task.json"; raw = open(p).read(); t = json.loads(raw)
for c in t["success"]["checks"]:
    assert c["holds_at_start"] is False; c["holds_at_start"] = True
t["notes"] += (" FIX 2026-11-12: holds_at_start is true for both checks: spatially the task is a no-op (the camera ends lens-up"
               " in return_zone where it starts, hands clear), so both hold at the start under a spatial evaluator; completion"
               " is only the ordered right-hand contact sequence in args.after_contact_sequence, which an evaluator must"
               " implement to score this task (doab_eval and level1 do not).")
ind = 2 if raw.startswith("{\n  ") else 1
open(p, "w").write(json.dumps(t, indent=ind) + ("\n" if raw.endswith("\n") else ""))
print("ok")
