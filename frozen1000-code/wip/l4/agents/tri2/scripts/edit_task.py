"""edit_task.py <task.json> <ops.json>: apply recorded check edits.
ops: [{"op":"to_l2","index":i,"predicate":..,"clause":..,"why":..},
      {"op":"set_args","index":i,"set":{..},"del":[..],"why":..}]
Indices refer to the ORIGINAL success.checks order. Every edit is recorded in check_edits_tri2 (old check kept)."""
import json, sys, copy
p, ops = sys.argv[1], json.load(open(sys.argv[2]))
t = json.load(open(p))
orig = copy.deepcopy(t["success"]["checks"])
keep = list(range(len(orig)))
new = copy.deepcopy(orig)
rec = t.setdefault("check_edits_tri2", [])
for o in ops:
    i = o["index"]
    if o["op"] == "to_l2":
        c = copy.deepcopy(orig[i]); c["level2_tri2"] = o["why"]
        t.setdefault("level2_checks_tri2", []).append({"predicate": o["predicate"], "clause": o["clause"], "check": c,
            "note": "moved from Level 1 by tri2 2026-11-14 (held-clause precedent); certified at Level 2, never dropped"})
        keep.remove(i)
        rec.append({"op": "to_level2", "original_index": i, "check": orig[i], "why": o["why"]})
    elif o["op"] == "set_args":
        for k in o.get("del", []): new[i]["args"].pop(k, None)
        new[i]["args"].update(o.get("set", {}))
        for k, v in o.get("set_top", {}).items(): new[i][k] = v
        rec.append({"op": "edit_args", "original_index": i, "old": orig[i], "new": new[i], "why": o["why"]})
t["success"]["checks"] = [new[i] for i in keep]
json.dump(t, open(p, "w"), indent=2)
print("checks", len(orig), "->", len(t["success"]["checks"]), "l2", len(t.get("level2_checks_tri2", [])))
