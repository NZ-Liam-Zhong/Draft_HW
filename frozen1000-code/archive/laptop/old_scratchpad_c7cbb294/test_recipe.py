# usage: test_recipe.py <twin dir> "<mechanism python expr>" <mech name>
import sys, importlib.util, numpy as np
d, expr, name = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, d)
spec = importlib.util.spec_from_file_location("scene", d + "/scene.py"); mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
import robosimstudio as rss; print("library:", rss.__file__, flush=True)
mod.scene.add(eval(expr, {"rss": rss}))
sim = mod.scene.build(); print("BUILD OK", flush=True)
def pq():
    for holder in (sim, getattr(sim, "pipeline", None)):
        for a in ("state", "state_0"):
            st = getattr(holder, a, None) if holder is not None else None
            if st is not None and getattr(st, "particle_q", None) is not None: return st.particle_q.numpy().copy()
p0 = pq(); m = sim.mechanisms
print("t=0", m.state(name), flush=True)
sim.run(500); p = pq()
print("after 500 steps", m.state(name), "| particles", 0 if p0 is None else len(p0),
      "max move %.4f m" % (0 if p0 is None else np.abs(p - p0).max()), "finite", True if p is None else bool(np.isfinite(p).all()), flush=True)
