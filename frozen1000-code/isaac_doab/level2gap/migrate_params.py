"""One-off: rename tool parameters in authored graphs after the `name` -> object/mechanism/region rename
(2026-11-12; `name` collided with gap's NodeContext.tool(name, **kw)). Usage: migrate_params.py WORKFLOW.json ..."""
import json, sys
REN = {"sim.get_object_pose": {"name": "object"}, "sim.get_object_geometry": {"name": "object"},
       "sim.mechanism_state": {"name": "mechanism"}, "sim.region": {"name": "region"},
       "mech.snap": {"name": "mechanism"}, "mech.press": {"name": "mechanism"}}
for f in sys.argv[1:]:
    w = json.load(open(f)); n = 0
    for sg in (w.get("subgraphs") or {}).values():
        for d in (sg.get("nodes") or {}).values():
            m = REN.get(d.get("tool"))
            if m and d.get("inputs"):
                for o, nw in m.items():
                    if o in d["inputs"]:
                        d["inputs"][nw] = d["inputs"].pop(o); n += 1
    if n:
        w.setdefault("meta", {})["migrated"] = "param rename name->object/mechanism/region"
        json.dump(w, open(f, "w"), indent=1)
    print(f, n)
