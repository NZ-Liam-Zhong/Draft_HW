"""Rest probe for the stage-4 scene: FEED=0 clears pin feedback; prints strip motion / divergence per 0.1 s."""

import importlib.util
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.expanduser("~/rss/dev/stage4/test_scene"))
spec = importlib.util.spec_from_file_location("s", os.path.expanduser("~/rss/dev/stage4/test_scene/scene.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
from robosimstudio.domains.capabilities import host_bridge  # noqa: E402

scene = mod.scene
if os.environ.get("NOLABEL") == "1":
    scene.remove("label_glue")
    scene.remove("label")
if os.environ.get("NOCARD") == "1":
    scene.remove("note")
if os.environ.get("NOSEAL") == "1":
    scene.remove("zip")
t0 = time.time()
sim = scene.build()
print("build", round(time.time() - t0, 1), flush=True)
bridge = host_bridge(sim.pipeline, "bag")
print("feedback_enabled", bridge.feedback_enabled, "fed", sorted(bridge._fed), "riders", len(bridge._riders), flush=True)
print("mirrors", [(m.shape, m.body, m.two_way) for m in bridge.mirrors], flush=True)
if os.environ.get("FEED") == "0":
    bridge._fed.clear()
labels = list(sim.model.body_label)
q0 = sim.pipeline.state_0.body_q.numpy().copy()
print("after build", {labels[b]: q0[b, :3].round(4).tolist() for b in range(len(labels))}, flush=True)
N = int(os.environ.get("EVERY", "5"))
for k in range(20):
    sim.run(N)
    q = sim.pipeline.state_0.body_q.numpy()
    qd = sim.pipeline.state_0.body_qd.numpy()
    d = {labels[b]: round(float(np.linalg.norm(q[b, :3] - q0[b, :3])) * 1000, 3) for b in range(len(labels))}
    v = float(np.abs(qd[:, :3]).max())
    print(k, "drift_mm", d, "vmax", round(v, 4), "div", bridge.diverged_worlds, {n: m.state for n, m in (sim.scene.mechanisms.items.items() if sim.scene.mechanisms else [])},
          flush=True)
    if bridge.diverged_worlds:
        break
bag = next(e for e in sim.scene.entities if getattr(e, "name", "") == "bag")
pq = sim.pipeline.state_0.particle_q.numpy()
start = int(np.asarray(bag.particles).min())
print("bottom layer z mm: min/median", (pq[start + bag.bottom[1:-1, 1:-1]][..., 2].min() * 1000).round(3),
      np.median(pq[start + bag.bottom[1:-1, 1:-1]][..., 2]) * 1000, "top median", np.median(pq[start + bag.top[1:-4, 1:-1]][..., 2]) * 1000)
for n, m in (sim.scene.mechanisms.items.items() if sim.scene.mechanisms else []):
    r = m.report()
    print(n, {k: r[k] for k in r if k in ("state", "force_n", "points_closed", "bonds", "peak_force_n")})
sp = next((e for e in sim.scene.entities if getattr(e, "name", "") in ("sponge", "note")), None)
if sp is not None:
    sq = pq[np.asarray(sp.particles)]
    c = sq.mean(0)
    pts = pq[start + bag.bottom[1:-1, 1:-1]].reshape(-1, 3)
    under = pts[(np.abs(pts[:, 0] - c[0]) < 0.01) & (np.abs(pts[:, 1] - c[1]) < 0.01)]
    tp = pq[start + bag.top[1:-4, 1:-1]].reshape(-1, 3)
    over = tp[(np.abs(tp[:, 0] - c[0]) < 0.01) & (np.abs(tp[:, 1] - c[1]) < 0.01)]
    print("sponge z mm min/max", (sq[:, 2].min() * 1000).round(2), (sq[:, 2].max() * 1000).round(2), "centre", (c * 1000).round(1).tolist(),
          "bottom under", (under[:, 2] * 1000).round(2).tolist(), "top over", (over[:, 2] * 1000).round(2).tolist())
