"""fixer 7e (898c69ae): redo an export's soft inset on the USD alone, for an Isaac test before a re-export.
Undo the shrink exactly (manifest soft_overlap_inset.bodies[name] = delta per side, about the centroid along the
shrunk body's principal axes: half -> half + delta), then apply soft_inset.inset_local to points and rest, and refit the
restOffset like the exporter (0.25 x clearance, floor 2.5e-5, contactOffset reduced by 2 x the change).
usage: python reinset_usd.py ISAAC_DIR IN_USDA OUT_USDA  (PYTHONPATH must find the private soft_inset.py)"""
import json, sys
import numpy as np
from pxr import Usd, Vt
import soft_inset as si

d, inp, outp = sys.argv[1:4]
man = json.load(open(f"{d}/manifest.json"))
deltas = man["soft_overlap_inset"]["bodies"]
st = Usd.Stage.Open(inp)
prims = {p.GetName(): p for p in st.Traverse() if p.GetTypeName() == "TetMesh"}

def unshrink(p, delta):
    c = p.mean(0); _, _, vt = np.linalg.svd(p - c, full_matrices=False)
    loc = (p - c) @ vt.T; half = np.abs(loc).max(0)
    return c + (loc * ((half + delta) / half)) @ vt

bodies, rests = {}, {}
for n, p in prims.items():
    P = np.asarray(p.GetAttribute("points").Get(), float); R = np.asarray(p.GetAttribute("omniphysics:restShapePoints").Get(), float)
    T = np.asarray(p.GetAttribute("tetVertexIndices").Get(), int)
    if n in deltas:
        P, R = unshrink(P, deltas[n]), unshrink(R, deltas[n])
    bodies[n] = (P, T); rests[n] = R
moved, moved_rest, rep = si.inset_local(bodies, 4e-4, rests)
print(json.dumps({k: rep[k] for k in ("pairs", "max_overlap_m", "too_deep", "merged")}), "moved", len(moved))
final = {n: (moved.get(n, bodies[n][0]), bodies[n][1]) for n in bodies}
clr = si.clearances(final)
for n, p in prims.items():
    P = final[n][0]; R = moved_rest.get(n, rests[n])
    p.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(P.astype(np.float32)))
    p.GetAttribute("omniphysics:restShapePoints").Set(Vt.Vec3fArray.FromNumpy(R.astype(np.float32)))
    if np.isfinite(clr.get(n, np.inf)):
        ra, ca = p.GetAttribute("physxCollision:restOffset"), p.GetAttribute("physxCollision:contactOffset")
        cur_r, cur_c = float(ra.Get()), float(ca.Get())
        new_r = max(2.5e-5, 0.25 * max(clr[n], 0.0))
        # the exporter fits down from the un-fitted offset; reconstruct it: c0 = c + 2 (r0 - r) with r0 unknown -> keep
        # contact - rest gap constant (contact = cur_c + (new_r - cur_r))
        ra.Set(new_r); ca.Set(cur_c + (new_r - cur_r))
st.GetRootLayer().Export(outp)
print("clearance_mm", {n: round(v * 1e3, 3) for n, v in clr.items() if np.isfinite(v)})
