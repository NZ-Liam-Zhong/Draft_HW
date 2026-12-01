"""Prototype: a bag on SuperDex, two rigid strips on MuJoCo welded by a snap, lip nodes riding the strips.

PYTHONPATH=~/rss/dev/stage4/robosimstudio python proto_seal.py [out.json]
"""

import json
import sys
import time

import numpy as np
import warp as wp

import robosimstudio as rss
from robosimstudio.core.math import quat_to_mat
from robosimstudio.domains.capabilities import host_bridge
from robosimstudio_materials.bag import bag_mesh, mouth_opening

print("rss from", rss.__file__, flush=True)
OUT = sys.argv[1] if len(sys.argv) > 1 else "proto_seal.json"
SIZE, CELLS, Z = (0.16, 0.12), (16, 12), 0.005
R = 0.004
physics = rss.MUJOCO_500HZ.with_backend("bag", rss.backend("superdex", substeps=2, feedback_dv_max=20.0))

# where the mouth rows are, in the bag frame (centred on the footprint)
verts, tris, top, bot = bag_mesh(SIZE[0], SIZE[1], CELLS, 3, 2 * R, 1.3)
verts = verts - np.array([SIZE[0] / 2, SIZE[1] / 2, 0.0])
nx, ny = CELLS
cols = np.arange(1, ny)
rows = [nx - 1, nx]
tn = top[np.ix_(rows, cols)].reshape(-1)
bn = bot[np.ix_(rows, cols)].reshape(-1)
tc, bc = verts[tn].mean(0), verts[bn].mean(0)
dx, dy = SIZE[0] / nx, SIZE[1] / ny
half = (0.5 * dx + 0.002, 0.5 * (ny - 1) * dy, 0.0015)

scene = rss.Scene(cell="void", name="proto_seal", physics=physics)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.bag(name="bag", size=SIZE, cells=CELLS, at=(0.0, 0.0, Z), settle_frames=30))
scene.add(rss.box(name="strip_top", half=half, at=tuple(tc + [0, 0, Z]), mass=0.004))
scene.add(rss.box(name="strip_bot", half=half, at=tuple(bc + [0, 0, Z]), mass=0.004))
scene.add(rss.snap("seal", "strip_bot", "strip_top", break_force=2.0, pos_tol=0.003, rot_tol=0.3))
t0 = time.time()
sim = scene.build()
print("built", time.time() - t0, sim.model.device, flush=True)
labels = list(sim.model.body_label)
bt, bb = labels.index("strip_top"), labels.index("strip_bot")
bridge = host_bridge(sim.pipeline, "bag")
print("bridge", type(bridge).__name__, "feedback", bridge.feedback_enabled, flush=True)
print("mirrors", [(m.shape, m.body, m.two_way, m.moving) for m in bridge.mirrors], flush=True)
ent = next(e for e in sim.scene.entities if getattr(e, "name", "") == "bag")
start = int(np.asarray(ent.particles).min())
print("bag particles", start, len(ent.particles), "top grid", ent.top.shape, flush=True)
m = sim.mechanisms["seal"]
out = {"events": []}

# disable bag <-> strip contact in superdex
import superdex.physics as sdx

entry = bridge._entry("bag")
scene0 = bridge.scene_of(0)
for mir in bridge.mirrors:
    if mir.body in (bt, bb):
        h = mir.actor.get_handle() if hasattr(mir.actor, "get_handle") else mir.actor
        scene0.enable_actor_contact_symmetric(entry["actor"].get_handle(), h, False, sdx.IncludeNestedActors.NO)
        print("contact off with mirror of body", mir.body, flush=True)

K = 2000.0


def pin_all():
    pq = sim.pipeline.state_0.particle_q.numpy()
    bq = sim.pipeline.state_0.body_q.numpy()
    pins = []
    for body, nodes in ((bt, ent.top[np.ix_(rows, cols)].reshape(-1)), (bb, ent.bottom[np.ix_(rows, cols)].reshape(-1))):
        g = start + nodes
        x = pq[g].astype(float)
        pose = bq[body].astype(float)
        local = (x - pose[:3]) @ quat_to_mat(pose[3:7])
        pin = bridge.pin_nodes("bag", g, x, stiffness=K, damping=10.0)
        bridge.ride(pin, body, local)
        pins.append((pin, body, g, local))
    return pins


def reaction(pins):
    pq = sim.pipeline.state_0.particle_q.numpy()
    bq = sim.pipeline.state_0.body_q.numpy()
    res = {}
    for pin, body, g, local in pins:
        pose = bq[body].astype(float)
        tgt = pose[:3] + local @ quat_to_mat(pose[3:7]).T
        res[int(body)] = (K * (pq[g] - tgt).sum(0)).round(5).tolist()
    return res


@wp.kernel
def _push(body: int, wrench: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    wp.atomic_add(body_f, body, wrench[0])


W = wp.zeros(1, dtype=wp.spatial_vector, device=sim.model.device)


def hook(state, dt):
    wp.launch(_push, 1, inputs=[bt, W], outputs=[state.body_f], device=sim.model.device)


sim.pipeline.hooks.rigid_force.append(hook)
sim.pipeline.invalidate_graph()


def q():
    return sim.pipeline.state_0.body_q.numpy()


def mouth():
    return mouth_opening(sim.pipeline.state_0.particle_q.numpy()[ent.particles], ent)


hz = int(sim.pipeline.control_hz)
pins = pin_all()
q0 = q().copy()
t0 = time.time()
sim.run(2 * hz)
out["rest"] = {
    "drift_top_m": float(np.linalg.norm(q()[bt, :3] - q0[bt, :3])),
    "drift_bot_m": float(np.linalg.norm(q()[bb, :3] - q0[bb, :3])),
    "state": m.state,
    "force": m.force,
    "mouth": mouth(),
    "reaction": reaction(pins),
    "ms_per_step": (time.time() - t0) / (2 * hz) * 1000,
}
print("rest", out["rest"], flush=True)
# pull the top strip up, ramp
applied = 0.0
for k in range(150):
    applied = 0.05 * k
    W.assign(np.array([[0, 0, applied, 0, 0, 0]], np.float32))
    sim.run(1)
    if m.state != "snapped":
        break
out["pull"] = {"applied_n": applied, "state": m.state, "peak": m.peak_force, "reaction": reaction(pins)}
print("pull", out["pull"], flush=True)
W.assign(np.array([[0, 0, 0.06, 0, 0, 0]], np.float32))  # just above its weight: drift up slowly
for _ in range(hz // 2):
    sim.run(1)
out["opened"] = {"gap": m.gap, "mouth": mouth(), "armed": m.armed, "z_top": float(q()[bt, 2]), "reaction": reaction(pins)}
print("opened", out["opened"], flush=True)
# press it back down
for _ in range(2 * hz):
    W.assign(np.array([[0, 0, -0.3, 0, 0, 0]], np.float32))
    sim.run(1)
    if m.state == "snapped":
        break
W.assign(np.zeros((1, 6), np.float32))
sim.run(hz)
out["reclosed"] = {"state": m.state, "gap": m.gap, "mouth": mouth(), "snaps": m.snaps}
print("reclosed", out["reclosed"], flush=True)
out["events"] = [list(e) for e in m.events]
# reset: pins?
sim.reset()
out["after_reset"] = {"has_pins": [bridge.has_pin(p[0]) for p in pins], "state": m.state}
pins = pin_all()
sim.run(hz)
out["after_reset"]["drift_top"] = float(np.linalg.norm(q()[bt, :3] - q0[bt, :3]))
out["after_reset"]["mouth"] = mouth()
print("reset", out["after_reset"], flush=True)
json.dump(out, open(OUT, "w"), indent=1, default=float)
