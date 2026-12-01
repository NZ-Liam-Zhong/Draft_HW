"""Integration on a delivered twin (reka b29e3f7c, read-only copy): a test key (rss.button) added on breaker_01, a
free articulated breaker (housing + its own revolute toggle). Builds the original and the variant; the variant's
key joins the breaker's articulation; at rest nothing moves; the breaker picked up and carried, the key rides it;
pressed in the hand it presses, let go it releases; reset. Usage: test_real_breaker.py <twin dir> [cpu|cuda]"""
import json, math, os, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
TWIN = Path(sys.argv[1]).resolve()
DEV = sys.argv[2] if len(sys.argv) > 2 else "cuda"
sys.path.insert(0, str(TWIN)); os.chdir(TWIN)
import types; sys.modules.setdefault("scene", types.ModuleType("scene"))
from robosimstudio_real2sim_agent.scenefile import run_scene_file
import importlib.util
spec = importlib.util.spec_from_file_location("tdm", Path(__file__).resolve().parent / "test_device_moving_lib.py")
results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **info}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=lambda v: round(float(v), 6)))


VARIANT = '''
# --- test only: a key on breaker_01's housing (a moving, articulated device) ---
scene.add(rss.box(name="test_key", half=(0.004, 0.004, 0.002), at=(-0.108, 0.32, 0.0212), mass=0.002))
scene.add(rss.button("b01_test_key", "test_key", on="breaker_01", travel=0.002, press_force=3.0))
'''
src = (TWIN / "scene.py").read_text()
(TWIN / "scene_button.py").write_text(src + VARIANT)

t = time.time(); base = run_scene_file(TWIN / "scene.py"); sim0 = base.sim
check("original_builds", True, seconds=time.time() - t, bodies=int(sim0.model.body_count))
hz = int(sim0.pipeline.control_hz)
q0 = sim0.pipeline.state_0.body_q.numpy().copy(); sim0.run(2 * hz)
d0 = float(np.nanmax(np.linalg.norm(sim0.pipeline.state_0.body_q.numpy()[:, :3] - q0[:, :3], axis=1)))
check("original_rest", True, max_drift_mm=d0 * 1e3)
del sim0, base

t = time.time(); var = run_scene_file(TWIN / "scene_button.py"); sim = var.sim
labels = list(sim.model.body_label)
key, brk = labels.index("test_key"), labels.index("breaker_01")
m = sim.mechanisms["b01_test_key"]
jp, ja = sim.model.joint_parent.numpy(), sim.model.joint_articulation.numpy()
toggle_joint = next(j for j, c in enumerate(sim.model.joint_child.numpy()) if labels[c] == "breaker_01_toggle")
check("variant_builds_key_on_breaker_articulation", jp[m.joint] == brk and ja[m.joint] == ja[toggle_joint] >= 0,
      seconds=time.time() - t, key_parent=labels[int(jp[m.joint])], articulation=int(ja[m.joint]))
sim.reset()
q0 = sim.pipeline.state_0.body_q.numpy().copy(); sim.run(2 * hz)
q1 = sim.pipeline.state_0.body_q.numpy()
d1 = float(np.nanmax(np.linalg.norm(q1[:, :3] - q0[:, :3], axis=1)))
check("variant_rest", d1 < max(0.002, 1.5 * d0) and m.state == "released" and abs(m.q) < 2e-4,
      max_drift_mm=d1 * 1e3, original_drift_mm=d0 * 1e3, state=m.state, depth_mm=m.q * 1e3)

import warp as wp
import test_device_moving_lib as lib
hand = lib.make_hand(sim)
up = q0[brk, :3] + np.array([0.0, 0.0, 0.15])
lib.run_hand(sim, hand, brk, up, q0[brk, 3:7], 2 * hz)
from robosimstudio.core.mechanisms import relative_pose, pose_error
bq = sim.pipeline.state_0.body_q.numpy()
gap, ang = pose_error(relative_pose(bq[brk], bq[key]), m.rel_pose)
check("key_rides_carried_breaker", float(np.linalg.norm(bq[brk, :3] - q0[brk, :3])) > 0.12 and gap < 5e-4 and m.state == "released",
      breaker_moved_m=float(np.linalg.norm(bq[brk, :3] - q0[brk, :3])), key_offset_mm=gap * 1e3)
pressed_at = None
for step in range(30):
    f = (0.7 + 0.02 * step) * 3.0
    lib.run_hand(sim, hand, brk, up, q0[brk, 3:7], 5, extra=[(key, (0, 0, -f, 0, 0, 0)), (brk, (0, 0, f, 0, 0, 0))])
    if m.state == "pressed":
        pressed_at = f; break
check("key_presses_in_hand", pressed_at is not None and abs(pressed_at / 3.0 - 1) < 0.15, pressed_at_n=pressed_at, depth_mm=m.q * 1e3)
lib.run_hand(sim, hand, brk, up, q0[brk, 3:7], hz)
check("key_releases", m.state == "released" and m.presses == 1, state=m.state, presses=m.presses)
sim.reset()
check("reset", m.state == "released" and m.presses == 0 and
      float(np.linalg.norm(sim.pipeline.state_0.body_q.numpy()[key, :3] - q0[key, :3])) < 1e-4)
print(json.dumps({"all_ok": all(r["ok"] for r in results.values())}))
