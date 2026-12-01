# ribbon_sdx_test.py <twin dir> <variant: vbdsdx|seal|orig> [steps]: build the scene with the ribbons on SuperDex, step,
# report SuperDex divergence and the drift of ribbons (particles) and rigid bodies.
import sys, os, importlib.util, numpy as np, logging
twin, variant = sys.argv[1], sys.argv[2]; steps = int(sys.argv[3]) if len(sys.argv) > 3 else 100
os.chdir(twin); sys.path.insert(0, twin)
spec = importlib.util.spec_from_file_location("scene", twin + "/scene.py"); mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
import robosimstudio as rss
from robosimstudio.domains.capabilities import host_bridge
scene = mod.scene
if variant == "vbdsdx":
    scene.physics = scene.physics.with_backend("cloth", rss.backend("superdex", substeps=2))
elif variant == "seal":
    scene.physics = rss.SEAL_500HZ
if os.environ.get("PLUG"):
    m = rss.plug("pickup_ribbon_plug", "pickup_ribbon", "laser_pickup", break_force=2.0, insert_axis=(-1.0, 0.0, 0.0))
    scene.add(m); print("added", m.name, "mechs:", [x.name for x in scene.mechanisms])
print("physics backends:", [(d, getattr(b, "name", b)) for d, b in scene.physics.backends])
sim = scene.build()
p = sim.pipeline
br = host_bridge(p, "pickup_ribbon")
print("bridge:", type(br).__name__ if br else None)
labels = [str(l) for l in sim.model.body_label]
q0 = p.state_0.body_q.numpy().copy(); x0 = p.state_0.particle_q.numpy().copy() if p.state_0.particle_q is not None else None
div = 0; first = None
for k in range(steps):
    sim.run(1)
    if br is not None and br.diverged_worlds:
        div += 1; first = k if first is None else first
q1 = p.state_0.body_q.numpy(); x1 = p.state_0.particle_q.numpy() if x0 is not None else None
if br is not None:
    try: st = br.solver_stats(); print("solver_stats:", st)
    except Exception as e: print("solver_stats err", e)
print(f"diverged steps: {div}/{steps} (first {first})")
d = np.linalg.norm(q1[:, :3] - q0[:, :3], axis=1)
for i in np.argsort(-d)[:6]: print(f"  body {labels[i]}: {d[i]*1000:.2f} mm")
if x0 is not None and len(x0):
    dx = np.linalg.norm(x1 - x0, axis=1); print(f"particles n={len(x0)} max {dx.max()*1000:.2f} mm mean {dx.mean()*1000:.2f} mm finite {np.isfinite(x1).all()}")
for attr in ("mechanism_states", "mechanisms_state", "states"):
    f = getattr(sim, attr, None)
    if callable(f):
        try: print(attr, f())
        except Exception as e: print(attr, "err", e)
print("sim attrs with mech:", [a for a in dir(sim) if "mech" in a.lower()], [a for a in dir(p) if "mech" in a.lower()])
# per-entity particle drift if the pipeline exposes ranges
for nm in ("pickup_ribbon", "board_ribbon"):
    try:
        ent = [e for e in getattr(p, "entities", []) if getattr(getattr(e, "spec", None), "name", None) == nm]
        if ent:
            o = ent[0].observe(p.state_0); print(nm, "observe:", {k: round(v, 5) for k, v in list(o.items())[:8]})
    except Exception as e: print(nm, "observe err", type(e).__name__, e)
