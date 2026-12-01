import sys, types, numpy as np
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import doab_eval as de
class S: pass
def run(traj, dt=0.05):
    s = S(); s.last = None; s.prev = None; s._windowed_speed = lambda k, c: de.Scene._windowed_speed(s, k, c)
    pos = {}
    s.origin = lambda n: pos["x"]
    out = []
    for i, p in enumerate(traj):
        de.Scene.sample(s, i * dt); pos["x"] = np.array(p, float)
        v, _ = de.Scene._speed(s, "x"); out.append(v)
    return out
jit = [[0, 0, 0]] * 10 + [[0.00125, 0, 0]] + [[0, 0, 0]] * 10   # one-frame 1.25 mm spike = 0.025 m/s single-sample
slide = [[0.03 * 0.05 * i, 0, 0] for i in range(21)]
vj = [v for v in run(jit) if v is not None]; vs = [v for v in run(slide) if v is not None]
ok1 = max(vj) < 0.02; ok2 = min(vs[4:]) > 0.02
print("SPEEDTEST jitter max", round(max(vj), 4), "PASS" if ok1 else "FAIL")
print("SPEEDTEST slide min(after window)", round(min(vs[4:]), 4), "PASS" if ok2 else "FAIL")
