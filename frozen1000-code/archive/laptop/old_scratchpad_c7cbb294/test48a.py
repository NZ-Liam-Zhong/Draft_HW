# Build the tissue scene on MuJoCo + tissue on VBD with the dev library, step it, report tissue particle motion.
import sys, importlib.util, numpy as np
sys.path.insert(0, "/home/rss/dev/t48a")
spec = importlib.util.spec_from_file_location("scene", "/home/rss/dev/t48a/scene.py"); mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
import robosimstudio; print("library:", robosimstudio.__file__)
sim = mod.scene.build(); print("BUILD OK")
def pq():
    for holder in (sim, getattr(sim, "pipeline", None)):
        if holder is None: continue
        for a in ("state", "state_0", "state0"):
            st = getattr(holder, a, None)
            if st is not None and getattr(st, "particle_q", None) is not None:
                return st.particle_q.numpy().copy()
    raise RuntimeError("no particle_q found")
p0 = pq(); print("particles", len(p0))
for k in range(5):
    sim.run(100)
    p = pq(); d = p - p0
    print(f"after {(k+1)*100} steps: max move {np.abs(d).max():.4f} m, lowest z change {d[:,2].min():+.4f} m, finite {np.isfinite(p).all()}")
