import sys, json, re
sys.path.insert(0, sys.path[0])
from pxr import Usd
import soft_friction
st = Usd.Stage.Open(sys.argv[1])
pat = sys.argv[2] if len(sys.argv) > 2 else None
if pat:
    for p in list(st.Traverse()):
        sp = str(p.GetPath())
        if sp.startswith("/root/Deformables/") and sp.count("/") == 3 and p.GetTypeName() == "TetMesh" and not re.fullmatch(pat, p.GetName()):
            p.SetActive(False)
d, rep = soft_friction.plan(st, write=False)
print(json.dumps({k: v for k, v in rep.items() if k != "pairs"}))
for p in rep["pairs"]: print(p)
