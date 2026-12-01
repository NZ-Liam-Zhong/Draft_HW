import json, sys
from pathlib import Path
for f in sys.argv[1:]:
    p = Path(f); r = json.load(open(p))
    if "/twins/" in f:
        tw = p.parents[2]; t = json.load(open(tw / "task.json")); instr = t.get("instruction") or t.get("task"); extra = ""
    else:
        pk = [q for q in p.parents if q.parent.name == "E_pkgs"][0]; t = json.load(open(pk / "task_definition.json")); instr = t.get("task")
        extra = " | final: " + " ; ".join(t.get("original_final_success_conditions") or [])[:900]
        extra += " | objs: " + json.dumps({k: (v.get("source_description","")[:70], v.get("manifest_role")) for k, v in (t.get("native_object_bindings") or {}).items()})[:1500]
        extra += " | init_check: " + json.dumps(t.get("initial_goal_check"))[:300]
    print("=====", f.split("/twins/")[-1].split("/")[0] if "/twins/" in f else pk.name)
    print("INSTR:", instr, extra[:3200])
    for c in r["checks"]:
        ck = c["check"]; a = ck.get("args") or {}
        aa = {k: (v.split("/")[-2] if isinstance(v, str) and v.startswith("/World") else (v if not isinstance(v, dict) else "{region}")) for k, v in a.items()}
        print("  %-5s %s %s %s %s %s -> %s  hs=%s" % (c.get("pass"), ck["measure"], ck.get("predicate",""), ck.get("pred_args",""), json.dumps(aa)[:100], ck.get("op"), c.get("value"), ck.get("holds_at_start")))
