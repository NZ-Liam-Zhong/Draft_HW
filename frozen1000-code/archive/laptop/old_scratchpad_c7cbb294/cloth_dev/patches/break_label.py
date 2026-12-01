"""break_label.py <out_dir> <prim>: negative control for the 'in PhysX' test -- make one deformable unparseable for
PhysX (rest shape with the wrong number of points) in an export copy."""
import json, sys
from pathlib import Path
from pxr import Sdf, Usd, Vt
out = Path(sys.argv[1]); man = json.loads((out / "manifest.json").read_text())
st = Usd.Stage.Open(str(out / man["stage"]))
p = st.GetPrimAtPath(sys.argv[2])
a = p.GetAttribute("omniphysics:restShapePoints")
pts = list(a.Get()); a.Set(Vt.Vec3fArray(pts[:-3]))
st.GetRootLayer().Save(); print("broke", sys.argv[2], len(pts), "->", len(pts) - 3)
