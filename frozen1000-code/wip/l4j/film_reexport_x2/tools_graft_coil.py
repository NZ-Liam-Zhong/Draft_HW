"""Graft the coil-candidate spring_cord physics (joint drives/limits, collider radius, mass/inertia, filtered pairs)
from a candidate export onto a shipped bundle (poses kept). DIAGNOSTIC only (019ff5d7 is held), for tri6's pack test.
usage: graft.py <shipped scene.usda> <candidate scene.usda> <out scene.usda> [rod_root=/root/Rods/spring_cord]"""
import sys, json
from pxr import Usd, Sdf
src, cand, out = sys.argv[1:4]; root = sys.argv[4] if len(sys.argv) > 4 else "/root/Rods/spring_cord"
KEEP = ("xformOp:", "physics:localPos", "physics:localRot", "physics:velocity", "physics:angularVelocity")
s = Usd.Stage.Open(src); c = Usd.Stage.Open(cand)
log = {"changed": 0, "added": 0, "removed": 0, "schemas": 0}
for cp in Usd.PrimRange(c.GetPrimAtPath(root)):
    sp = s.GetPrimAtPath(cp.GetPath())
    if not sp: log.setdefault("missing", []).append(str(cp.GetPath())); continue
    cs = cp.GetMetadata("apiSchemas"); ss = sp.GetMetadata("apiSchemas")
    if cs != ss: sp.SetMetadata("apiSchemas", cs); log["schemas"] += 1
    cn = {a.GetName() for a in cp.GetAuthoredAttributes()}
    for a in sp.GetAuthoredAttributes():
        n = a.GetName()
        if n not in cn and not n.startswith(KEEP): sp.RemoveProperty(n); log["removed"] += 1
    for a in cp.GetAuthoredAttributes():
        n = a.GetName()
        if n.startswith(KEEP): continue
        v = a.Get(); sa = sp.GetAttribute(n)
        if not sa: sa = sp.CreateAttribute(n, a.GetTypeName(), custom=a.IsCustom(), variability=a.GetVariability()); log["added"] += 1
        if sa.Get() != v: sa.Set(v); log["changed"] += 1
    for r in cp.GetAuthoredRelationships():
        if r.GetName().startswith("physics:body"): continue
        sp.CreateRelationship(r.GetName()).SetTargets(r.GetTargets())
# rod mechanism descriptor on the parent (if the candidate authored one)
par = c.GetPrimAtPath(root).GetParent()
for a in par.GetAuthoredAttributes():
    if a.GetName() == "mechanism": s.GetPrimAtPath(par.GetPath()).GetAttribute("mechanism").Set(a.Get())
s.GetRootLayer().Export(out); print(json.dumps(log))
