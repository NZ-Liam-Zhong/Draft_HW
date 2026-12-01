# limit_scan.py USD...: joints whose exported state position or drive target lies outside [lower, upper] (what 6b's clamp changes)
import sys
from pxr import Usd, UsdPhysics
for f in sys.argv[1:]:
    st = Usd.Stage.Open(f); hits = []
    for p in st.Traverse():
        if not (p.IsA(UsdPhysics.RevoluteJoint) or p.IsA(UsdPhysics.PrismaticJoint)): continue
        lo, hi = p.GetAttribute("physics:lowerLimit").Get(), p.GetAttribute("physics:upperLimit").Get()
        if lo is None or hi is None or lo > hi: continue
        for tok in ("angular", "linear"):
            for a in (f"state:{tok}:physics:position", f"drive:{tok}:physics:targetPosition"):
                v = p.GetAttribute(a).Get() if p.GetAttribute(a) else None
                if v is not None and (v < lo or v > hi): hits.append((str(p.GetPath()), a.split(":")[-1], v, lo, hi))
    print(f.split("/")[-5] if "/cmp2/" in f else f, len(hits), hits[:4], flush=True)
