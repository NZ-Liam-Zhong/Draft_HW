# hingewrap.py <out_json> <tk dir> <level1 args...>: runs level1.py unchanged; at the first film-vs-item test (end state)
# records every case hinge's angle (doab_eval.joint_position), its USD limits and authored start state, plus lid/base poses.
# Diagnostic only (tri4, fcf71 drooping-lid question); no physics or check change.
import sys, os, json, math, runpy
OUT = sys.argv[1]; TK = sys.argv[2]; sys.path.insert(0, TK)
import doab_eval
orig = doab_eval.Scene._film_inside_item
done = [False]
def wrapped(self, a, film):
    if not done[0]:
        done[0] = True
        rec = {}
        try:
            from pxr import UsdPhysics
            for p in self.stage.Traverse():
                s = str(p.GetPath())
                if p.IsA(UsdPhysics.RevoluteJoint) and s.startswith("/root/Robots/articulation") and s.endswith("/hinge"):
                    r = {}
                    try:
                        q, det = self.joint_position(None, s); r["angle_deg"] = math.degrees(q); r["det"] = det
                    except Exception as e: r["err"] = repr(e)
                    for k in ("physics:lowerLimit", "physics:upperLimit", "state:angular:physics:position"):
                        at = p.GetAttribute(k); r[k] = float(at.Get()) if at and at.Get() is not None else None
                    j = UsdPhysics.Joint(p)
                    for side, rel in (("body0", j.GetBody0Rel()), ("body1", j.GetBody1Rel())):
                        b = [str(x) for x in rel.GetTargets()]
                        if b:
                            pp, qq = self.pose(b[0]); r[side] = [b[0], list(map(float, pp)), list(map(float, qq))]
                    rec[s] = r
        except Exception as e:
            rec["error"] = repr(e)
        json.dump(rec, open(OUT, "w"), indent=1)
    return orig(self, a, film)
doab_eval.Scene._film_inside_item = wrapped
sys.argv = [os.path.join(TK, "level1.py")] + sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
