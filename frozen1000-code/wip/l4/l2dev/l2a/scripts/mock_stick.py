import sys, types, numpy as np
sys.path.insert(0, sys.argv[1])
prim = types.ModuleType("primitives")
class RT:
    def __init__(s): s.sticks = {"lab": SK()}
    def state(s, n): return s.sticks[n].state
class SK:
    sheet = "/root/Deformables/label"; body = "/root/Objects/device"; joined_state = "stuck"; restick = True; state = "peeled"; last = {}
    def report(s): return {"bonds": 0}
class W:
    t = 0.0; paths = {"device": "/root/Objects/device", "label": "/root/Deformables/label"}; mechanisms = RT()
    def points(s, n):
        if n == "label": return np.array([[0.54+0.004*i, 0.145+0.005*j, 0.7685] for i in range(9) for j in range(5)])
        return np.array([[0.53+x, y, 0.7745+z] for x in (-.037,.037) for y in (-.017,.017) for z in (-.006,.006)])
    def pose(s, b): return ((0.53, 0.0, 0.7745), (0, 0, 0, 1))
    def wait(s, t): pass
prim._runtime = lambda w: w.mechanisms
prim._res = lambda w, t0, st, why, **k: {"status": st, "reason": why, **k}
class G:
    def close(s, **k): pass
    def tcp(s): return ((0.5, 0, 0.9), (0, 1, 0, 0))
    def press(s, *a, **k): return 5.0
    def stop(s): pass
    def move_to(s, *a, **k): pass
class Guard:
    def __init__(s, *a): pass
    def check(s): return None
prim._Guard = Guard; prim._travel = lambda *a, **k: True
sys.modules["primitives"] = prim; sys.modules["gripper"] = types.ModuleType("gripper")
import mech_prims as MP
L = W().points("device") - np.array([0.53, 0, 0.7745])
logs = []
ns = {"log": logs.append, "local_points": lambda n: L, "Rm": lambda q: np.eye(3), "goal_object_pose": lambda *a, **k: None}
class OP:
    world = W(); ns = ns
    def _pick_place(s, *a): logs.append(f"pick_place {a[:2]}"); return {"status": "placed"}
    def _g(s, g): return G()
print(MP.stick_lay(OP(), "lab")); print("\n".join(logs))
