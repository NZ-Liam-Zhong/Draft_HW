"""usd_gaps.py <scene.usda> [prefix...]: per volume deformable (TetMesh) z-extent and, for stacks
(names <stem>_NN), the vertical gap between consecutive layers (bottom of k+1 minus top of k, over the
overlapping xy footprint), plus restShapePoints thickness."""
import sys, re, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1])
pref = sys.argv[2:]
pads = {}
for p in st.Traverse():
    if p.GetTypeName() != "TetMesh": continue
    n = p.GetName()
    if pref and not any(n.startswith(x) for x in pref): continue
    pts = np.asarray(UsdGeom.TetMesh(p).GetPointsAttr().Get(), float)
    rest = p.GetAttribute("omniphysics:restShapePoints").Get()
    rest = np.asarray(rest, float) if rest else None
    pads[n] = (pts, rest)
stacks = {}
for n in pads:
    m = re.match(r"(.*)_(\d+)$", n)
    if m: stacks.setdefault(m.group(1), []).append((int(m.group(2)), n))
for stem, items in sorted(stacks.items()):
    items.sort()
    print(f"== {stem}: {len(items)}")
    prev = None
    for k, n in items:
        pts, rest = pads[n]
        th = pts[:, 2].max() - pts[:, 2].min()
        rth = (rest[:, 2].max() - rest[:, 2].min()) if rest is not None else float("nan")
        zc = pts[:, 2].mean()
        line = f"  {n:28s} zmin {pts[:,2].min()*1e3:8.3f} zmax {pts[:,2].max()*1e3:8.3f} thick {th*1e3:6.3f} (rest {rth*1e3:6.3f}) zc {zc*1e3:8.3f}"
        if prev is not None:
            line += f"  pitch {(zc-prev[0])*1e3:6.3f}  gap {(pts[:,2].min()-prev[1])*1e3:7.3f}"
        print(line)
        prev = (zc, pts[:, 2].max())
