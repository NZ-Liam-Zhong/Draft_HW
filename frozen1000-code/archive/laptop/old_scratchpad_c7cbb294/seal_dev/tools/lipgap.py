import sys, json, numpy as np
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1]); man = json.load(open(sys.argv[2]))
for d in man["mechanisms"]:
    if d["type"] != "seal": continue
    bag = st.GetPrimAtPath(d["params"]["bag"])
    P = np.array(bag.GetAttribute("points").Get()); R = np.array(bag.GetAttribute("omniphysics:restShapePoints").Get())
    out = []
    for k in range(len(d["params"]["points"])):
        v = {s: np.array(st.GetPrimAtPath(f"/root/Mechanisms/{d[chr(110)+chr(97)+chr(109)+chr(101)]}/{s}_{k}_attachment").GetAttribute("omniphysics:vtxIndicesSrc0").Get()) for s in ("top", "bottom")}
        now = np.linalg.norm(P[v["top"]] - P[v["bottom"]], axis=1); rest = np.linalg.norm(R[v["top"]] - R[v["bottom"]], axis=1)
        out.append(f"p{k}: now {now.mean()*1e3:.1f} rest {rest.mean()*1e3:.1f}mm")
    print(d["name"], d["initial_state"], " | ".join(out))
