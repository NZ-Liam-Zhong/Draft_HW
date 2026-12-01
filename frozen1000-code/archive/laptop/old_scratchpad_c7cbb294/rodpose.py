import sys, os, importlib.util, numpy as np
twin = sys.argv[1]; os.chdir(twin); sys.path.insert(0, twin); os.makedirs("run", exist_ok=True)
spec = importlib.util.spec_from_file_location("scene", twin + "/scene.py"); mod = importlib.util.module_from_spec(spec)
import types; sys.modules.setdefault("scene", types.ModuleType("scene"))
spec.loader.exec_module(mod)
sim = getattr(mod, "sim", None) or mod.scene.build()
labels = [str(l) for l in sim.model.body_label]
rod = [i for i, l in enumerate(labels) if "edge_body" in l]
built = sim.model.body_q.numpy()
def st(): return sim.pipeline.state_0.body_q.numpy()
print("rod bodies:", len(rod), "| islands:", [ (i.name, i.backend.solver) for i in getattr(getattr(sim, "pipeline", None), "program", None).islands ] if hasattr(getattr(sim,"pipeline",None),"program") else "?")
s0 = st(); print("before settle: max |state-built| over rod bodies = %.4f m" % np.abs(s0[rod,:3]-built[rod,:3]).max())
sim.run(100); sim.sync(); s1 = st()
d = np.linalg.norm(s1[rod,:3]-built[rod,:3], axis=1)
print("after 100 steps: max %.4f m, median %.4f m; first rod body state %s built %s" % (d.max(), np.median(d), s1[rod[0],:3].round(3), built[rod[0],:3].round(3)))
q = getattr(sim, "_body_q", None); q = q() if callable(q) else q
if q is not None:
    q = np.asarray(q); dq = np.linalg.norm(q[rod,:3]-built[rod,:3], axis=1); print("sim._body_q (what the exporter reads): max %.4f m, first %s" % (dq.max(), q[rod[0],:3].round(3)))
pq = None
for h in (sim, getattr(sim,"pipeline",None)):
    for a in ("particle_q",):
        pass
