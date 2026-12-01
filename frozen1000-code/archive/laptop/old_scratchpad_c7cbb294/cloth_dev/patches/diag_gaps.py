"""diag_gaps.py <out_dir> [isaac_check.json]: each exported deformable's clearance to its nearest soft neighbour vs the
rest offsets written (pair rest distance = sum of both restOffsets), joined with the Isaac check's motion."""
import json
import sys
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom

sys.path.insert(0, str(Path(__file__).resolve().parent))
from soft_gap import soft_clearances  # noqa: E402

out = Path(sys.argv[1])
man = json.loads((out / "manifest.json").read_text())
stage = Usd.Stage.Open(str(out / man["stage"]))
pieces, ro = {}, {}
def api(p):
    lo = p.GetMetadata("apiSchemas")
    return set(lo.GetAddedOrExplicitItems()) if lo else set()


for p in stage.Traverse():
    if "OmniPhysicsDeformableBodyAPI" not in api(p):
        continue
    q = p if p.GetAttribute("points") else next((c for c in p.GetChildren() if c.GetAttribute("points")), p)
    pts = np.asarray(q.GetAttribute("points").Get(), float)
    tri = None
    if q.IsA(UsdGeom.Mesh):
        tri = np.asarray(UsdGeom.Mesh(q).GetFaceVertexIndicesAttr().Get(), np.int64).reshape(-1, 3)
    elif q.GetAttribute("surfaceFaceVertexIndices"):
        tri = np.asarray(q.GetAttribute("surfaceFaceVertexIndices").Get(), np.int64).reshape(-1, 3)
    name = str(q.GetPath())
    pieces[name] = (pts, tri)
    a = q.GetAttribute("physxCollision:restOffset")
    ro[name] = float(a.Get()) if a and a.Get() is not None else float("nan")
gaps = soft_clearances(pieces)
mot = {}
chk = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else out / "isaac_check.json"
if chk.exists():
    for d in json.loads(chk.read_text()).get("deformables", []):
        mot[d["prim"]] = d
rows = []
for n, (g, nb) in gaps.items():
    pair = ro[n] + ro.get(nb, ro[n]) if nb else float("nan")
    d = mot.get(n, {})
    rows.append((d.get("max_point_motion_m", float("nan")), n.rsplit("/", 1)[-1], g, nb.rsplit("/", 1)[-1] if nb else "-",
                 ro[n], pair))
rows.sort(key=lambda r: -(r[0] if r[0] == r[0] else 1e9))
over = sum(1 for r in rows if r[2] < r[5])
print(f"{len(rows)} deformables; {over} start closer to a soft neighbour than their pair rest distance")
print(f"{'motion_m':>9} {'piece':28} {'gap_mm':>7} {'nearest':28} {'rest_mm':>7} {'pair_mm':>7}")
for r in rows[: int(sys.argv[3]) if len(sys.argv) > 3 else 40]:
    print(f"{r[0]:9.4f} {r[1][:28]:28} {r[2]*1e3:7.3f} {r[3][:28]:28} {r[4]*1e3:7.3f} {r[5]*1e3:7.3f}")
