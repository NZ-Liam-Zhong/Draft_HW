"""colinfo.py SCENE : per rigid body, collider summary from raw apiSchemas (fixer2e)"""
import sys
from collections import Counter
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1])
def api(p):
    m = p.GetMetadata("apiSchemas"); return list(m.GetAddedOrExplicitItems()) if m else []
def g(p, n):
    a = p.GetAttribute(n); return a.Get() if a and a.HasAuthoredValue() else None
bodies = {}; cur = None
for p in st.Traverse():
    a = api(p)
    if "PhysicsRigidBodyAPI" in a:
        cur = str(p.GetPath()); bodies[cur] = dict(kin=g(p,'physics:kinematicEnabled'), it=g(p,'physxRigidBody:solverPositionIterationCount'), mdv=g(p,'physxRigidBody:maxDepenetrationVelocity'), mass=g(p,'physics:mass'), c=Counter(), co=set(), n=0)
    if "PhysicsCollisionAPI" in a:
        b = next((k for k in bodies if str(p.GetPath()).startswith(k + "/")), None) or "STATIC:" + "/".join(str(p.GetPath()).split("/")[:3])
        d = bodies.setdefault(b, dict(kin=None, it=None, mdv=None, mass=None, c=Counter(), co=set(), n=0))
        d["n"] += 1; key = f"{g(p,'physics:approximation')}{'+SDFAPI' if 'PhysxSDFMeshCollisionAPI' in a else ''}{'/h%s' % g(p,'physxConvexDecompositionCollision:maxConvexHulls') if g(p,'physxConvexDecompositionCollision:maxConvexHulls') else ''}{'' if g(p,'physics:collisionEnabled') is not False else '(off)'}"
        d["c"][key] += 1; d["co"].add((g(p,'physxCollision:contactOffset'), g(p,'physxCollision:restOffset')))
for b, d in bodies.items():
    print(b.replace("/authored/base_link", ""), "kin", d["kin"], "it", d["it"], "mdv", d["mdv"], "n", d["n"], dict(d["c"]), "co/ro", d["co"])
