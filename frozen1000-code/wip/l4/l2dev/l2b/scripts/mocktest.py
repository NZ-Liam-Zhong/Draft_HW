import math, sys, numpy as np
src = open(sys.argv[1]).read().split("\n_placed = 0\n")[0]
ns = {"PLAN": {"steps": []}, "math": math, "log": lambda *a: print("LOG", *a), "__name__": "pp"}
# obstacles as point clouds
ring = np.array([(0.042*math.cos(t), 0.042*math.sin(t), 0.912+dz) for t in np.linspace(0, 2*math.pi, 400) for dz in (-0.0035, 0, 0.0035)])
ring2 = ring - (0, 0, 0.105)
floor = np.array([(x, y, 0.70) for x in np.linspace(-0.2, 0.2, 81) for y in np.linspace(-0.2, 0.2, 81)])
class Scene:
    info = {"regions": {}, "bodies": {}}
    deformables = {}
    surface = (0, 0, 0.7)
    def __init__(s, w): s.w = w
    def box(s, b): return s.w.boxes[b]
    def region_frame(s, reg):
        if not reg or "ranges" not in reg: return None
        xy = reg["ranges"]; z = reg["z_range"]
        return np.array([xy[0], xy[1], z[0]]), np.array([xy[2], xy[3], z[1]]), np.array(s.w.frames[reg["frame"]]), np.array((0, 0, 0, 1.0))
    def origin(s, n): return s.w.p
    def deformable_of(s, n): return None
    def points(s, n, full=True): return s.w.L @ ns["Rm"](s.w.q).T + s.w.p
    def prim_of(s, n): return "/o/" + n
class World:
    paths = {}
    def __init__(s, L, p, obst, boxes, frames={}):
        s.L, s.p, s.q, s.obst, s.boxes, s.frames = L, np.array(p), (0, 0, 0, 1.0), obst, boxes, frames
        s.scene = Scene(s)
    def pose(s, n): return tuple(s.p), s.q
    def overlap(s, c, h, q=None, ignore=()):
        c = np.asarray(c); h = np.asarray(h)
        if q is not None:
            R = ns["Rm"](q); d = (s.obst - c) @ R
        else: d = s.obst - c
        return ["/obst"] if np.any(np.all(np.abs(d) <= h, axis=1)) else []
exec(compile(src, "pp", "exec"), ns)
# cup: cone radius 0.026 (bottom) -> 0.041 (top), height 0.105, origin at centre
cup = np.array([((0.026 + 0.015*(z+0.0525)/0.105)*math.cos(t), (0.026 + 0.015*(z+0.0525)/0.105)*math.sin(t), z)
                for z in np.linspace(-0.0525, 0.0525, 30) for t in np.linspace(0, 2*math.pi, 50)])
cup = np.vstack([cup, [(r*math.cos(t), r*math.sin(t), -0.0525) for r in (0.01, 0.02) for t in np.linspace(0, 6.28, 20)]])
w = World(cup, (0.3, 0.0, 0.76), np.vstack([ring, ring2, floor]), {"slot": (np.array([-0.045, -0.045, 0.832]), np.array([0.045, 0.045, 0.952]), "region")})
ns["world"] = w; ns["_PTS"]["cup"] = cup
print("CUP", ns["derive_goal"]("cup", {"measure": "containment", "args": {"a": "cup", "b": "slot"}, "op": ">=", "value": 0.8}))
# pencil along y into a box region along x (frame at z 0.78), full_object
pen = np.array([(dx, y, dz) for y in np.linspace(-0.0925, 0.0925, 200) for dx in (-0.003, 0.003) for dz in (-0.003, 0.003)])
fl2 = np.array([(x, y, 0.770) for x in np.linspace(-0.2, 0.2, 81) for y in np.linspace(-0.2, 0.2, 81)])
w2 = World(pen, (0.3, 0.3, 0.80), fl2, {"pb": (np.array([-0.11, -0.03, 0.765]), np.array([0.11, 0.03, 0.80]), "aabb")}, {"pb": (0.0, 0.0, 0.7775)})
ns["world"] = w2; ns["_PTS"]["pen"] = pen; ns["_PTS"].pop("cup")
print("PEN", ns["derive_goal"]("pen", {"measure": "containment", "args": {"a": "pen", "b": "pb", "mode": "full_object", "region": {"ranges": [-0.1, -0.0235, 0.1, 0.0235], "z_range": [-0.0075, 0.0075]}}, "op": ">=", "value": 1.0}))
