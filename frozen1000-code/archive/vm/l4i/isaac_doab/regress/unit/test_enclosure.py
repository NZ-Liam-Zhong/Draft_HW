import sys, types, numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
I = np.array([0, 0, 0, 1.0])
def qz(a): return np.array([np.sin(a/2), 0, 0, np.cos(a/2)])  # about x
class S: pass
s = S(); s.parts_of = lambda a: ["/base"]  # Release P: _film_inside_item goes through _collider_convex (boxes as before)
if hasattr(de.Scene, "_collider_convex"):
    s._collider_convex = lambda a: de.Scene._collider_convex(s, a)
s.deformable_of = lambda a: None; s.body_of = lambda a: "/base"; s.prim_of = lambda a: "/base"; s.pose = lambda b: (np.zeros(3), I)
W = 0.002
tray = [(np.array([-.027,-.027,0]), np.array([.027,.027,W])), (np.array([-.027,-.027,0]), np.array([-.025,.027,.013])),
        (np.array([.025,-.027,0]), np.array([.027,.027,.013])), (np.array([-.027,-.027,0]), np.array([.027,-.025,.013])),
        (np.array([-.027,.025,0]), np.array([.027,.027,.013]))]
lid_closed = (np.array([-.027,-.027,.013]), np.array([.027,.027,.015]), np.zeros(3), I)
lid_open = (np.array([-.027,0,0]), np.array([.027,.054,.002]), np.array([0,.027,.013]), qz(np.pi/2))  # hinged up at +y edge
hollow = np.array([[0,0,.006],[.01,-.01,.009]]); through_wall = np.array([[.026,0,.006]]); outside = np.array([[0,0,.03],[.05,0,.005]])
def run(obbs, pts):
    s._collider_obbs = lambda a: [(lo,hi,np.zeros(3),I) if len(o)==2 else o for o in obbs for lo,hi in [o[:2]]]
    return de.Scene._film_inside_item(s, "x", pts)
r = {"open tray, film in hollow": run(tray, hollow), "open tray+lid open, hollow": run(tray+[lid_open], hollow),
     "closed case, film in hollow": run(tray+[lid_closed], hollow), "solid case, film through it": run([(np.array([-.03,-.03,0]),np.array([.03,.03,.02]))], hollow),
     "outside points": run(tray+[lid_closed], outside)}
exp = [0, 0, 2, 2, 0]
for (k, v), e in zip(r.items(), exp): print("ENCTEST", k, v, "PASS" if v == e else f"FAIL (want {e})")
