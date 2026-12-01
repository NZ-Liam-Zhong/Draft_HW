"""Drive a real printer scene's latch: rest, press the key (a hand's push on the key, then let go), wake, press
again, sleep; the screen's colour and a render each time; reading(); reset. Usage:
python latch_scene_test.py <twin dir> <latch name> [key=<body label>] [key2=<second key body label>] [push=x,y,z (world N)]
[at=x,y,z (key body frame)] [probe]
(latch lane copy, 2026-11-06: the history check follows the latch's initial state)"""
import json, math, os, sys, time
from pathlib import Path
import numpy as np

twin = Path(sys.argv[1]).resolve()
LATCH = sys.argv[2]
opts = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)
PROBE = "probe" in sys.argv[3:]
OUT = Path(os.environ.get("OUT", "/home/rss/rss/dev/latch/out")) / twin.parent.name
OUT.mkdir(parents=True, exist_ok=True)
results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **info}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=str)[:900], flush=True)


sys.path.insert(0, str(twin)); os.chdir(twin)
import types
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots
_paths._candidate_roots = lambda: [twin, *_roots()]
(twin / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
import warp as wp

t0 = time.time()
sim = run_scene_file(twin / "scene.py").sim
print("built in", round(time.time() - t0, 1), "s", flush=True)
M = sim.mechanisms
m = M[LATCH]
spec = m.spec
hz = int(sim.pipeline.control_hz)
labels = list(sim.model.body_label)
cam = opts.get("camera", sim.request.cameras[0].name if getattr(sim.request, "cameras", None) else None)


def colours():
    c = sim.model.shape_color.numpy()
    return [list(map(lambda v: round(float(v), 3), c[s][:3])) for s in m.screen_shapes[:3]]


def want(state):
    look = spec.look.get(state)
    return m.base_colors if look is None else np.tile(np.asarray(look, np.float32), (len(m.screen_shapes), 1))


def look_ok(state):
    return bool(np.allclose(sim.model.shape_color.numpy()[m.screen_shapes, :3], want(state), atol=1e-5))


def screen_camera():
    """A close-up of the latch's screen: 30 cm in front of and above its shapes' centre."""
    from robosimstudio.core.math import quat_to_mat
    bq = sim.pipeline.state_0.body_q.numpy()
    pts = []
    for s in m.screen_shapes:
        b = int(sb[s])
        p = np.asarray(xf[s][:3], float)
        if b >= 0:
            p = quat_to_mat(np.asarray(bq[b][3:7], float)) @ p + bq[b][:3]
        pts.append(p)
    c = np.mean(pts, axis=0)
    return rss.CameraSpec(name="latch_closeup", width=640, height=360, fov_y=40,
                          eye=tuple(float(v) for v in c + np.array([0.0, -0.28, 0.32])), look_at=tuple(float(v) for v in c))


def still(tag):
    try:
        import imageio.v3 as iio
        img = sim.render(close)["rgb"]
        iio.imwrite(OUT / f"{tag}.png", img)
        return img
    except Exception as e:  # noqa: BLE001
        print("render failed", type(e).__name__, e, flush=True)
        return None


# the key's body (the latch's body_b), where a fingertip pushes: its visible shapes' centre
key = m.body_b if "key" not in opts else labels.index(opts["key"])
sb = sim.model.shape_body.numpy()
xf = sim.model.shape_transform.numpy()
key_shapes = [s for s in range(sim.model.shape_count) if int(sb[s]) == key]
centre_local = np.mean([xf[s][:3] for s in key_shapes], axis=0) if key_shapes else np.zeros(3)
src = list(getattr(sim.model, "shape_source", []) or [])
pts = []
for s in key_shapes:
    v = getattr(src[s], "vertices", None) if s < len(src) else None
    if v is not None and len(v):
        from robosimstudio.core.math import quat_to_mat
        R = quat_to_mat(np.asarray(xf[s][3:7], float))
        pts.append((np.asarray(v, float) * np.asarray(sim.model.shape_scale.numpy()[s], float)) @ R.T + xf[s][:3])
if pts:
    centre_local = np.concatenate(pts).mean(axis=0)
if pts:
    allp = np.concatenate(pts)
    print("key bbox (body frame)", allp.min(0).round(4).tolist(), allp.max(0).round(4).tolist(), flush=True)
if "at" in opts:  # where the fingertip pushes, in the key body's frame (an edge of a rocker key)
    centre_local = np.array([float(v) for v in opts["at"].split(",")])
com = sim.model.body_com.numpy()[key]
print("key body", labels[key], "shapes", len(key_shapes), "centre (body frame)", centre_local.round(4).tolist(), flush=True)


@wp.kernel
def push_k(p: wp.array[float], body_q: wp.array[wp.transform], body_f: wp.array[wp.spatial_vector]):
    b = int(p[0])
    X = body_q[b]
    q = wp.transform_get_rotation(X)
    at = wp.transform_point(X, wp.vec3(p[1], p[2], p[3]))
    c = wp.transform_point(X, wp.vec3(p[7], p[8], p[9]))
    f = wp.vec3(p[4], p[5], p[6])
    wp.atomic_add(body_f, b, wp.spatial_vector(f, wp.cross(at - c, f)))


def push(force, steps):
    """A fingertip's push on the key's centre, ``force`` in world [N], for ``steps`` control steps."""
    vals = [float(key), *map(float, centre_local), *map(float, force), *map(float, com)]
    p = wp.array(vals, dtype=float, device=sim.model.device)

    def fn(state, dt):
        wp.launch(push_k, 1, inputs=[p, state.body_q], outputs=[state.body_f], device=sim.model.device)

    sim.pipeline.hooks.rigid_force.append(fn)
    sim.pipeline.invalidate_graph()
    try:
        trace = []
        for _ in range(steps):
            sim.run(1)
            trace.append(float(m.q))
        return trace
    finally:
        sim.pipeline.hooks.rigid_force.remove(fn)
        sim.pipeline.invalidate_graph()


if "push" in opts:
    F = np.array([float(v) for v in opts["push"].split(",")])
else:  # into the key: minus the key body's z axis as built, 5 N
    from robosimstudio.core.math import quat_to_mat
    bq = sim.pipeline.state_0.body_q.numpy()[key]
    F = -5.0 * quat_to_mat(np.asarray(bq[3:7], float))[:, 2]
print("push (world N)", F.round(3).tolist(), flush=True)

if PROBE:
    sim.reset(); sim.run(hz // 2)
    tr = push(F, hz // 4)
    print(json.dumps({"q_rest": tr[0], "q_pushed": tr[-1], "min": min(tr), "max": max(tr)}))
    sys.exit(0)

import robosimstudio as rss
close = screen_camera() if len(m.screen_shapes) else cam
# 1. rest
sim.reset()
sim.run(hz)
check("rest_initial_state_and_look", m.state == spec.initial_state and m.presses == 0 and look_ok(m.state),
      state=m.state, q=float(m.q), colours=colours())
img0 = still("0_asleep")
# 2. press and let go: wakes
tr1 = push(F, hz // 5)
d1 = float(m.q)
st_pressed = m.state
tr1b = push(np.zeros(3), hz)
check("press_wakes_and_look_swaps", st_pressed == spec.next_state(spec.initial_state) and m.state == st_pressed
      and m.presses == 1 and look_ok(m.state), state=m.state, presses=m.presses, depth_pushed=d1, q_released=float(m.q),
      colours=colours(), events=m.events)
img1 = still("1_awake")
# 3. held down for longer does not toggle twice; press again (the second key, for separate wake/sleep keys): asleep
if "key2" in opts:
    key = labels.index(opts["key2"]) if opts["key2"] in labels else next(i for i, l in enumerate(labels) if l.endswith(opts["key2"]))
    centre_local = np.mean([xf[s][:3] for s in range(sim.model.shape_count) if int(sb[s]) == key], axis=0)
    com = sim.model.body_com.numpy()[key]
    from robosimstudio.core.math import quat_to_mat
    F = -5.0 * quat_to_mat(np.asarray(sim.pipeline.state_0.body_q.numpy()[key][3:7], float))[:, 2]
    print("second key", labels[key], flush=True)
tr2 = push(F, hz // 2)
held_state = m.state
push(np.zeros(3), hz)
check("second_press_sleeps", held_state == spec.initial_state and m.state == spec.initial_state and m.presses == 2
      and look_ok(m.state), state=m.state, presses=m.presses, colours=colours(), events=m.events)
img2 = still("2_asleep_again")
# latch lane: the cycle from the latch's own initial state (asleep -> awake -> asleep, or the reverse if built awake)
_seq = (spec.next_state(spec.initial_state), spec.initial_state)
r = m.reading(sequence=_seq, min_presses=2)
check("history_reading", r == spec.initial_state, reading=r, sequence=_seq, events=m.events)
if img0 is not None and img1 is not None:
    diff = np.abs(img1.astype(int) - img0.astype(int)).sum(axis=2)
    changed = int((diff > 30).sum())
    back = int((np.abs(img2.astype(int) - img0.astype(int)).sum(axis=2) > 30).sum()) if img2 is not None else -1
    ys, xs = np.nonzero(diff > 30)
    box = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    check("render_screen_changes", changed > 200 and back < changed // 4, pixels_changed_awake=changed,
          pixels_differ_asleep_again_vs_start=back, changed_box_xyxy=box, camera="latch_closeup")
# 4. reset
sim.reset()
sim.run(2)
check("reset", m.state == spec.initial_state and m.presses == 0 and not m.events and look_ok(m.state),
      state=m.state, colours=colours())
sim.run(hz)
check("finite_and_still_initial", bool(sim.state_is_finite()) and m.state == spec.initial_state, state=m.state)
check("report", M.report()[LATCH]["type"] == "latch", report=M.report()[LATCH])
ok = all(r["ok"] for r in results.values())
(OUT / "latch_test.json").write_text(json.dumps({"all_ok": ok, "results": results}, indent=1, default=str))
print(json.dumps({"scene": twin.parent.name, "all_ok": ok, "n": len(results)}))
sys.exit(0 if ok else 1)
