# seat_test.py <twin dir>: for every screw with a mated seat, rebuild the scene with that part placed AT its seat
# (state loose, no thread rows, so nothing holds it) and step 2 s. A right seat sits still (rests on its hole/neck);
# a seat in mid-air drops; a seat inside solid gets pushed out. Prints per screw: displacement and verdict.
import sys, os, math, importlib.util, dataclasses, numpy as np
twin = sys.argv[1]; os.chdir(twin); sys.path.insert(0, twin)
spec = importlib.util.spec_from_file_location("scene", twin + "/scene.py"); mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
import robosimstudio as rss
if not os.environ.get('KEEP_SCREW_FILTER'):  # 2026-11-06: library filters screw-host contact; a seat test needs it back
    import robosimstudio.scene.mechanisms as _M; _M._filter_screw_host = lambda *a, **k: None; print('screw/host contact filter disabled')
scene = mod.scene
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)
def qrot(q, v):
    x, y, z, w = q; u = np.array([x, y, z]); v = np.array(v, float)
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)
by_name = {getattr(s, "name", None): i for i, s in enumerate(scene._specs)}
# variant: move parts listed in ASIDE (comma list) 3 m away and drop their mechanisms, so a seat they occupy is free
for _p in [x for x in os.environ.get("ASIDE", "").split(",") if x]:
    _i = by_name[_p]; _sp = scene._specs[_i]; _ps = tuple(_sp.pose)
    scene._specs[_i] = dataclasses.replace(_sp, pose=(_ps[0] + 3.0, _ps[1], _ps[2]))
    scene.mechanisms[:] = [m for m in scene.mechanisms if m.b.split("/")[0] != _p and m.a.split("/")[0] != _p]
    print("moved aside", _p)
tests = []
for k, m in enumerate(scene.mechanisms):
    if getattr(m, "type", "") != "screw" or getattr(m, "mated", None) is None: continue
    part, into = m.b.split("/")[0], m.a.split("/")[0]
    if part not in by_name or into not in by_name: print(f"{m.name}: cannot resolve {part}/{into} specs"); continue
    si = scene._specs[by_name[into]]; pi = by_name[part]
    ip, iq = getattr(si, "pose", None), getattr(si, "quat", None) or (0, 0, 0, 1)
    if ip is None: print(f"{m.name}: into {into} has no pose field ({type(si).__name__})"); continue
    mt = m.mated; wp = np.array(ip[:3], float) + qrot(iq, mt[:3]); wq = qmul(iq, mt[3:7])
    sp = scene._specs[pi]
    try: scene._specs[pi] = dataclasses.replace(sp, pose=tuple(float(v) for v in wp), quat=tuple(float(v) for v in wq))
    except Exception as e: print(f"{m.name}: cannot move {part}: {e}"); continue
    scene.mechanisms[k] = dataclasses.replace(m, mated=None)          # loose, built at the seat: nothing holds it
    tests.append((m.name, part, wp))
if not tests: sys.exit(0)
sim = scene.build()
labels = [str(l) for l in sim.model.body_label]
def body(part): 
    c = [i for i, l in enumerate(labels) if l == part or l.endswith("/" + part) or l.split("/")[-1] == part]
    if c: return c[0]
    h = getattr(getattr(sim.scene, "handles", None), "objects", {}).get(part)  # cable deploy 2026-11-07: label != name
    if isinstance(h, (list, tuple)): h = h[0] if h else None
    return int(h) if isinstance(h, (int, np.integer)) else getattr(h, "body", None)
q0 = sim.pipeline.state_0.body_q.numpy().copy(); sim.run(120); q1 = sim.pipeline.state_0.body_q.numpy()
for name, part, wp in tests:
    b = body(part)
    if b is None: print(f"{name}: body {part} not found"); continue
    d = float(np.linalg.norm(q1[b][:3] - q0[b][:3])); dz = float(q1[b][2] - q0[b][2]); start = float(np.linalg.norm(q0[b][:3] - wp))
    verdict = "OK (rests at seat)" if d < 0.005 else ("FLOATING (drops)" if dz < -0.005 else "PUSHED OUT / UNSTABLE")
    print(f"{name}: {verdict} | moved {d*1000:.1f} mm (dz {dz*1000:+.1f}) in 2 s | built {start*1000:.1f} mm from seat")
