import sys, json
sys.path.insert(0, sys.argv[1])  # dir holding op_start.py + l2op_common
import l2op_common as C
def groups(twin, bundle):
    task = json.load(open(twin + "/task.json"))["success"]["checks"]
    gs = {}
    for i, c in enumerate(task):
        a = c.get("args") or {}
        gs.setdefault((c["measure"], c.get("op"), json.dumps(c.get("value")), json.dumps(a.get("b")), str(a.get("a")), str(a.get("joint"))), []).append(i)
    return list(gs.values()), task
C.groups = groups
import importlib.util as _u
_sp = _u.spec_from_file_location("op_start", sys.argv[1] + "/op_start.py"); op_start = _u.module_from_spec(_sp); sys.modules["op_start"] = op_start; _sp.loader.exec_module(op_start)
print("FILE", op_start.__file__, file=sys.stderr); op_start.main(sys.argv[2:])
