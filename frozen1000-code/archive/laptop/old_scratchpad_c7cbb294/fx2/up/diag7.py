import json, sys
from pathlib import Path
for s in sys.argv[1:]:
    D = Path.home() / "rss/fixes2/E" / s
    t = json.load(open(D / "staged/task_definition.json")); r = json.load(open(D / "after/start/measure_start.json"))
    print("=====", s); print("TASK:", t["task"][:220]); print("FINAL:", " ; ".join(t.get("original_final_success_conditions") or [])[:500])
    b = t["native_object_bindings"]
    for c in r["checks"]:
        ck = c["check"]; d = c.get("detail") or {}
        print("  ", c.get("pass"), ck.get("predicate"), ck.get("pred_args"), ck["measure"], ck.get("op"), ck.get("value"), "->", c.get("value"),
              {k: d.get(k) for k in ("box_lo", "box_hi", "origin", "vertex_fraction", "n_points", "substrate") if k in d})
    for k in set(a for c in r["checks"] for a in (c["check"].get("pred_args") or [])):
        if k in b: print("     obj", k, (b[k].get("source_description") or "")[:110], b[k].get("source_physics_type"), b[k].get("dynamic"))
