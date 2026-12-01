"""massscan.py PKG... : for each eval package dir, open scene.usda (composed) and report MassAPI attrs
(physics:centerOfMass / physics:diagonalInertia) whose resolved value is blocked, plus the layer holding the block.
Prints one JSON line per package. (fixer5, 2026-11-13)"""
import sys, json
from pxr import Usd, Sdf
for pkg in sys.argv[1:]:
    out = {"pkg": pkg, "blocked": []}
    try:
        st = Usd.Stage.Open(pkg.rstrip('/') + '/scene.usda')
        for p in st.Traverse():
            for n in ("physics:centerOfMass", "physics:diagonalInertia"):
                a = p.GetAttribute(n)
                if not a or not a.HasAuthoredValueOpinion() and not a.GetPropertyStack(): continue
                ri = a.GetResolveInfo()
                if ri.ValueIsBlocked() or (a.IsAuthored() and a.Get() is None):
                    lay = [s.layer.identifier.split('/')[-1] for s in a.GetPropertyStack() if s.default == Sdf.ValueBlock()] if hasattr(Sdf, 'ValueBlock') else []
                    out["blocked"].append([str(p.GetPath()), n, lay, bool(p.GetAttribute('physics:kinematicEnabled').Get())])
    except Exception as e:
        out["error"] = repr(e)[:200]
    print(json.dumps(out), flush=True)
