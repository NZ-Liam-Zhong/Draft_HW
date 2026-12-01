# seat2.py <twin dir> [opts]: variant of seat_test.py (handfix 2026-11-05).
# Each screw with a mated seat is built loose AT its seat, the scene stepped 2 s; prints displacement + tilt.
# opts:
#   --place NAME=HOST:x,y,z,qx,qy,qz,qw[:static]  also build part NAME at that pose in HOST's frame (e.g. a cover seated)
#   --nofilter                                   runtime-only: skip the screw/host contact filter (pre-2026-11-05 behaviour)
#   --body MECH=LABEL                            body label to track for MECH's screw (part names differing from labels)
#   --steps N                                    steps (default 120 = 2 s)
import sys, os, importlib.util, dataclasses, numpy as np
twin = sys.argv[1]; args = sys.argv[2:]
places, bodies, nofilter, steps, sets, poses, fixes, snapped = [], {}, False, 120, [], [], [], []
i = 0
while i < len(args):
    a = args[i]
    if a == "--place": places.append(args[i + 1]); i += 2
    elif a == "--body": k, v = args[i + 1].split("="); bodies[k] = v; i += 2
    elif a == "--nofilter": nofilter = True; i += 1
    elif a == "--steps": steps = int(args[i + 1]); i += 2
    elif a == "--set": sets.append(args[i + 1]); i += 2
    elif a == "--pose": poses.append(args[i + 1]); i += 2      # NAME=x,y,z,qx,qy,qz,qw world pose override
    elif a == "--fix": fixes.append(args[i + 1]); i += 2       # NAME: static / fixed_base
    elif a == "--snapped": snapped.append(args[i + 1]); i += 2  # MECH: build this snap/join engaged (parts placed at mated via --place)
    else: raise SystemExit(f"bad arg {a}")
os.chdir(twin); sys.path.insert(0, twin)
spec = importlib.util.spec_from_file_location("scene", twin + "/scene.py"); mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
import robosimstudio as rss
if nofilter:
    import robosimstudio.scene.mechanisms as _m
    _m._filter_screw_host = lambda *a, **k: None
scene = mod.scene
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)
def qrot(q, v):
    x, y, z, w = q; u = np.array([x, y, z]); v = np.array(v, float)
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)
by_name = {getattr(s, "name", None): i for i, s in enumerate(scene._specs)}
def host_pose(into):
    si = scene._specs[by_name[into]]
    return np.array(si.pose[:3], float), tuple(getattr(si, "quat", None) or (0, 0, 0, 1))
def put(name, into, mt, static=None):
    ip, iq = host_pose(into)
    wp = ip + qrot(iq, mt[:3]); wq = qmul(iq, mt[3:7]); k = by_name[name]
    kw = dict(pose=tuple(float(v) for v in wp), quat=tuple(float(v) for v in wq))
    if static is not None: kw["static"] = static
    scene._specs[k] = dataclasses.replace(scene._specs[k], **kw)
    return wp, np.array(wq)
track = []
for s_ in poses:
    n_, v_ = s_.split("="); v_ = [float(x) for x in v_.split(",")]; j_ = by_name[n_]
    scene._specs[j_] = dataclasses.replace(scene._specs[j_], pose=tuple(v_[:3]), quat=tuple(v_[3:7]))
for n_ in fixes:
    j_ = by_name[n_]; f_ = "fixed_base" if hasattr(scene._specs[j_], "fixed_base") else "static"
    scene._specs[j_] = dataclasses.replace(scene._specs[j_], **{f_: True})
for s_ in sets:   # --set NAME.field=value : test-only spec override (e.g. screw mass)
    k_, v_ = s_.split("="); n_, f_ = k_.split("."); j_ = by_name[n_]
    scene._specs[j_] = dataclasses.replace(scene._specs[j_], **{f_: type(getattr(scene._specs[j_], f_))(eval(v_))})
for p in places:
    parts = p.split(":"); name, into = parts[0].split("=")[0], parts[0].split("=")[1]
    mt = [float(v) for v in parts[1].split(",")]
    if len(mt) == 3: mt += [0, 0, 0, 1]
    wp, wq = put(name, into, mt, True if (len(parts) > 2 and parts[2] == "static") else None)
    track.append(("[placed] " + name, name, wp, wq))
for k, m in enumerate(scene.mechanisms):
    if getattr(m, "name", None) in snapped:
        scene.mechanisms[k] = dataclasses.replace(m, mated=None, initial_state="snapped"); print(f"[test] {m.name} built snapped")
for k, m in enumerate(scene.mechanisms):
    if getattr(m, "type", "") != "screw" or getattr(m, "mated", None) is None: continue
    part, into = m.b.split("/")[0], m.a.split("/")[0]
    if part not in by_name or into not in by_name: print(f"{m.name}: cannot resolve {part}/{into} specs"); continue
    wp, wq = put(part, into, m.mated)
    scene.mechanisms[k] = dataclasses.replace(m, mated=None)
    track.append((m.name, bodies.get(m.name, part), wp, wq))
if not track: sys.exit(0)
sim = scene.build()
labels = [str(l) for l in sim.model.body_label]
def body(part):
    c = [i for i, l in enumerate(labels) if l == part or l.endswith("/" + part) or l.split("/")[-1] == part]
    c = c or [i for i, l in enumerate(labels) if l.startswith(part + "/") or ("/" + part + "/") in l]
    return c[0] if c else None
q0 = sim.pipeline.state_0.body_q.numpy().copy(); sim.run(steps); q1 = sim.pipeline.state_0.body_q.numpy()
def ang(qa, qb):
    return float(np.degrees(2 * np.arccos(min(1.0, abs(float(np.dot(qa, qb)))))))
for name, part, wp, wq in track:
    b = body(part)
    if b is None:   # labels not unique (e.g. every USD screw is '/Asset/screw'): the body built at this pose
        dd = np.linalg.norm(q0[:, :3] - wp, axis=1); k_ = int(np.argmin(dd))
        if dd[k_] < 1e-3: b = k_; print(f"{name}: body by position -> {labels[k_]} #{k_}")
    if b is None: print(f"{name}: body {part} not found; labels with screw: {[l for l in labels if 'screw' in l.lower()][:12]}"); continue
    d = float(np.linalg.norm(q1[b][:3] - q0[b][:3])); dz = float(q1[b][2] - q0[b][2]); start = float(np.linalg.norm(q0[b][:3] - wp))
    rot = ang(q0[b][3:7], q1[b][3:7])
    verdict = "OK (rests at seat)" if d < 0.005 else ("FLOATING (drops)" if dz < -0.005 else "PUSHED OUT / UNSTABLE")
    print(f"{name}: {verdict} | moved {d*1000:.1f} mm (dz {dz*1000:+.1f}) rot {rot:.1f} deg in {steps/60:.1f} s | built {start*1000:.1f} mm from seat | end {np.round(q1[b][:3],4).tolist()}")
