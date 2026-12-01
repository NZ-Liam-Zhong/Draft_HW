import sys, importlib.util, numpy as np
sys.path.insert(0, "/home/rss/dev/t48a")
spec = importlib.util.spec_from_file_location("scene", "/home/rss/dev/t48a/scene.py"); mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
import robosimstudio as rss; print("library:", rss.__file__)
mod.scene.add(rss.snap('back_cover_snap', 'back_cover', 'phone_chassis', break_force=15.))
mod.scene.add(rss.snap('battery_snap', 'battery', 'phone_chassis', break_force=6.))
sim = mod.scene.build(); print("BUILD OK with snaps")
m = sim.mechanisms
def states():
    try: return {n: m.state(n) for n in ("back_cover_snap", "battery_snap")}
    except Exception as e:
        try: return m.states()
        except Exception as e2: return f"(state read: {e2})"
print("t=0", states())
sim.run(500); print("after 500 steps", states())
