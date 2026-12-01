"""atterr.py stage manifest: per seal strip, the t=0 attachment error |strip pose * localPos - bag point| (mm)."""
import sys, json, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); man = json.load(open(sys.argv[2])); cache = UsdGeom.XformCache(0)
for d in man["mechanisms"]:
    if d["type"] != "seal": continue
    bag = st.GetPrimAtPath(d["params"]["bag"]); P = np.array(bag.GetAttribute("points").Get()); row = []
    for a in d["params"]["attachments"]:
        att = st.GetPrimAtPath(a); body = att.GetRelationship("omniphysics:src1").GetTargets()[0]
        M = np.array(cache.GetLocalToWorldTransform(st.GetPrimAtPath(body)))
        L = np.array(att.GetAttribute("omniphysics:localPositionsSrc1").Get()); v = np.array(att.GetAttribute("omniphysics:vtxIndicesSrc0").Get())
        W = np.c_[L, np.ones(len(L))] @ M; e = np.linalg.norm(W[:, :3] - P[v], axis=1)
        row.append(f"{a.rsplit(chr(47),1)[1].replace(chr(95)+chr(97)+chr(116)+chr(116)+chr(97)+chr(99)+chr(104)+chr(109)+chr(101)+chr(110)+chr(116),chr(32)).strip()}:{e.max()*1e3:.3f}")
    print(d["name"], " ".join(row))
