"""A real twin copy with a soft join added: builds, stands still, the mechanism works, reset.
usage: real_test.py <twin dir> cord|oring"""
import json, math, sys, time
from pathlib import Path
import numpy as np
tw = Path(sys.argv[1]).resolve(); mode = sys.argv[2]
base_mm = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0  # the unedited scene's own rest drift of the soft part
sys.path.insert(0, str(tw)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import test_device_moving_lib as lib
from robosimstudio.core.math import quat_to_mat
results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **info}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=lambda v: round(float(v), 6) if np.isscalar(v) else str(v)), flush=True)


ns = {"__name__": "scene", "__file__": str(tw / "scene.py")}
exec(compile((tw / "scene.py").read_text(), str(tw / "scene.py"), "exec"), ns)
t0 = time.time(); sim = ns["scene"].build(device="cuda"); print("built", round(time.time() - t0, 1), "s", flush=True)
hz = int(sim.pipeline.control_hz)
M = sim.mechanisms
name = {"cord": "handset_cord_plug", "oring": "o_ring_1_seat"}[mode]
m = M[name]
pin = m.pins[0]
labels = list(sim.model.body_label)
body = m.soft_body
bridge = M.bridge_of(m.deformable)
free = [i for i, l in enumerate(labels) if "yam" not in l and "robot" not in l]


def P():
    return sim.pipeline.state_0.particle_q.numpy().astype(float)


def B():
    return sim.pipeline.state_0.body_q.numpy().astype(float)


def local():
    q, bq = P()[pin.nodes], B()[body]
    return (q - bq[:3]) @ quat_to_mat(bq[3:7])


check("forms_at_build", m.state == m.spec.initial_state and m.report()["held"] == (m.state == m.spec.joined_state),
      state=m.state, patch_nodes=len(pin.nodes), body=labels[body])
p0, b0 = P(), B()
sim.run(100)  # the gate's 100 control steps
soft_parts = np.asarray(sim.scene.handles.deformables[m.deformable].particles)
dsoft = float(np.linalg.norm(P()[soft_parts] - p0[soft_parts], axis=1).max())
dall = float(np.linalg.norm(P() - p0, axis=1).max()) if len(p0) else 0.0
db = np.linalg.norm(B()[free, :3] - b0[free, :3], axis=1)
dpatch = float(np.linalg.norm(P()[pin.nodes] - p0[pin.nodes], axis=1).max())
check("rest_still", dsoft * 1e3 <= max(2.0, base_mm + 0.1) and dpatch < 0.001 and float(db.max()) < 0.002 and m.breaks == 0 and m.state == m.spec.initial_state
      and bool(sim.state_is_finite()), soft_part_drift_mm=dsoft * 1e3, all_particles_drift_mm=dall * 1e3,
      patch_drift_mm=dpatch * 1e3, unedited_scene_soft_drift_mm=base_mm, worst_body_drift_mm=float(db.max()) * 1e3, worst_body=labels[free[int(np.argmax(db))]], partner_drift_mm=float(np.linalg.norm(B()[body, :3] - b0[body, :3])) * 1e3,
      peak_force_n=m.peak_force, state=m.state)

if mode == "cord":
    # the base steadied by a hand, the cord's plug end pulled up 4 cm over 1 s: it unplugs past 8 N
    kern = lib.make_hand(sim)
    bq0 = B()[body]
    end0 = P()[pin.nodes]
    pid = bridge.pin_nodes(m.deformable, pin.nodes, end0, stiffness=600.0)
    for k in range(1, hz + 1):
        bridge.set_pin_targets(pid, end0 + np.array([0, 0, 0.04 * k / hz]))
        lib.run_hand(sim, kern, body, bq0[:3], bq0[3:7], 1, k=4000.0)
    check("unplugs_past_break", m.state == "unplugged" and m.breaks == 1, peak_force_n=m.peak_force, events=m.events,
          base_moved_mm=float(np.linalg.norm(B()[body, :3] - bq0[:3])) * 1e3)
    # pushed home again (the end carried back to where it was plugged): plugged
    up = P()[pin.nodes]
    for k in range(1, hz + 1):
        bridge.set_pin_targets(pid, up + (end0 - up) * (k / hz))
        lib.run_hand(sim, kern, body, bq0[:3], bq0[3:7], 1, k=4000.0)
    bridge.unpin(pid)
    sim.run(hz)
    check("replugs_when_pushed_home", m.state == "plugged" and m.snaps == 1, state=m.state, gap_mm=m.gap * 1e3,
          events=m.events)
else:
    # a hand carries the ring from the tray, stretches it over the spigot and lets go there: it seats and holds
    ring = np.asarray(sim.scene.handles.deformables[m.deformable].particles)
    r0 = P()[ring]
    c0 = r0.mean(axis=0)
    bq = B()[body]
    goal = bq[:3] + quat_to_mat(bq[3:7]) @ np.array([0.0, 0.0, 0.016])
    up = np.array([0.0, 0.0, 0.03])

    def path(t):
        if t < 0.25:
            c, s_ = c0 + up * (t / 0.25), 1.0 + 0.16 * (t / 0.25)
        elif t < 0.6:
            c, s_ = c0 + up + (goal - c0) * ((t - 0.25) / 0.35), 1.16
        else:
            c, s_ = goal + up * (1 - (t - 0.6) / 0.4), 1.16
        off = r0 - c0
        return c + np.c_[off[:, :2] * s_, off[:, 2:]]

    hand = bridge.pin_nodes(m.deformable, ring, path(0.0), stiffness=300.0)
    for k in range(1, int(2 * hz) + 1):
        bridge.set_pin_targets(hand, path(k / (2 * hz)))
        sim.run(1)
    sim.run(int(0.3 * hz))
    bridge.unpin(hand)
    sim.run(int(1.5 * hz))
    l1 = local()
    sim.run(hz)
    held = float(np.linalg.norm(local() - l1, axis=1).max())
    r = np.hypot(l1[:, 0], l1[:, 1])
    check("seats_on_spigot_and_holds", m.state == "snapped" and held < 0.001 and m.breaks == 0,
          state=m.state, drift_on_connector_mm=held * 1e3, ring_radius_mm=[float(r.min()) * 1e3, float(r.max()) * 1e3],
          ring_z_mm=float(l1[:, 2].mean()) * 1e3, peak_force_n=m.peak_force, gap_mm=m.gap * 1e3, events=m.events,
          force_now_n=m.force, hold_n_per_m=m.patch_hold)
    # pulled off by a hand on half the ring: it lets go past 2 N (the connector steadied)
    kern = lib.make_hand(sim)
    bq0 = B()[body]
    x0 = P()[pin.nodes]
    pid = bridge.pin_nodes(m.deformable, pin.nodes[: len(pin.nodes) // 2], x0[: len(pin.nodes) // 2], stiffness=600.0)
    for k in range(1, hz + 1):
        bridge.set_pin_targets(pid, x0[: len(pin.nodes) // 2] + np.array([0, 0, 0.04 * k / hz]))
        lib.run_hand(sim, kern, body, bq0[:3], bq0[3:7], 1, k=4000.0)
    bridge.unpin(pid)
    check("pulls_off_past_break", m.state == "separate" and m.breaks == 1, peak_force_n=m.peak_force, events=m.events)

sim.reset()
sim.run(hz)
x2 = P()
sim.run(hz)
check("reset", m.state == m.spec.initial_state and m.report()["held"] == (m.state == m.spec.joined_state)
      and m.breaks == 0 and float(np.abs(P()[soft_parts] - x2[soft_parts]).max()) < 0.002
      and float(np.abs(P()[soft_parts] - p0[soft_parts]).max()) < 0.005, state=m.state,
      soft_from_start_mm=float(np.abs(P()[soft_parts] - p0[soft_parts]).max()) * 1e3)
check("finite", bool(sim.state_is_finite()))
print(json.dumps({"all_ok": all(r["ok"] for r in results.values()), "failed": [k for k, r in results.items() if not r["ok"]]}))
(tw.parent / f"real_{mode}_result.json").write_text(json.dumps(results, indent=1, default=str))
