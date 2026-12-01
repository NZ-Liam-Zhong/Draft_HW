"""A re-sticking label (rss.stick restick=True): starts peeled away from the phone; carried over and pressed on it
sticks; at rest it holds and nothing moves; the phone lifted, the label rides it; peeled by its tab it lets go
bond by bond to 'peeled'; pressed back it sticks again; reset puts it back. Usage: test_restick.py [cuda]"""
import json, math, sys, time
from pathlib import Path
import numpy as np

DEV = sys.argv[1] if len(sys.argv) > 1 else "cuda"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_device_moving_lib as lib
results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **info}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=lambda v: round(float(v), 6) if np.isscalar(v) else str(v)))


ns = {"__name__": "scene"}
exec(compile((HERE / "restick/scene.py").read_text(), "scene.py", "exec"), ns)
t0 = time.time()
sim = ns["scene"].build(device=DEV)
print("built", round(time.time() - t0, 1), "s")
hz = int(sim.pipeline.control_hz)
M = sim.mechanisms
m = M["label_glue"]
labels = list(sim.model.body_label)
phone = labels.index("phone")
bridge = M.bridge_of("label")
pin = m.pins[0]
nodes = pin.nodes
nx, ny = 8, 4


def X():
    return sim.pipeline.state_0.particle_q.numpy()[nodes].astype(float)


def B():
    return sim.pipeline.state_0.body_q.numpy().astype(float)


x0, b0 = X(), B()
# 1. at rest, built peeled: nothing bonds, nothing moves
sim.run(2 * hz)
dx = float(np.abs(X() - x0).max()); db = float(np.linalg.norm(B()[:, :3] - b0[:, :3], axis=1).max())
check("rest_peeled_away", m.state == "peeled" and m.bonds == 0 and dx < 0.002 and db < 0.002,
      state=m.state, bonds=m.bonds, label_drift_mm=dx * 1e3, body_drift_mm=db * 1e3)


def carry(nodes_idx, offsets_fn, steps, stiffness=200.0):
    """A hand holding the label's nodes ``nodes_idx`` at ``offsets_fn(t)`` (world, per node), t in [0, 1]."""
    pid = bridge.pin_nodes("label", nodes[nodes_idx], offsets_fn(0.0), stiffness=stiffness)
    for k in range(1, steps + 1):
        bridge.set_pin_targets(pid, offsets_fn(k / steps))
        sim.run(1)
    return pid


# 2. carried over and pressed on the phone's top (z = 0.010), then let go
rest = X()
top = 0.010 + 0.002  # a contact radius over the top
centre_from, centre_to = rest.mean(axis=0), np.array([0.05, 0.0, top])
lift = np.array([0.0, 0.0, 0.05])
allk = np.arange(len(nodes))


def path(t):
    # up, across, down: a smooth carry over 1.5 s, the last third pressing down 1 mm past touch
    if t < 0.33:
        c = centre_from + lift * (t / 0.33)
    elif t < 0.66:
        c = centre_from + lift + (centre_to + lift - centre_from - lift) * ((t - 0.33) / 0.33)
    else:
        c = centre_to + lift * (1 - (t - 0.66) / 0.34) - np.array([0, 0, 0.001]) * ((t - 0.66) / 0.34)
    return rest - rest.mean(axis=0) + c


hand = carry(allk, path, int(1.5 * hz))
sim.run(int(0.2 * hz))
bridge.unpin(hand)
sim.run(hz)
check("presses_on_and_sticks", m.state == "stuck" and m.bonds >= 0.8 * len(nodes), state=m.state, bonds=m.bonds,
      of=len(nodes), stuck_on=m.sticks, events=m.events)
# 3. at rest stuck: label and phone still for 2 s
x1, b1 = X(), B()
sim.run(2 * hz)
dx = float(np.abs(X() - x1).max()); db = float(np.linalg.norm(B()[:, :3] - b1[:, :3], axis=1).max())
check("rest_stuck", m.state == "stuck" and dx < 0.001 and db < 0.002 and m.peeled == 0, label_drift_mm=dx * 1e3,
      body_drift_mm=db * 1e3, bonds=m.bonds, peak_force_n=m.peak_force)
# 4. the phone lifted 6 cm and turned 30 deg: the label rides it
kern = lib.make_hand(sim)
up = b1[phone, :3] + np.array([0, 0, 0.06]); qz = (0, 0, math.sin(math.pi / 12), math.cos(math.pi / 12))
forces = []
def lift_hand(state, dt):
    pass
for k in range(1, 3 * hz + 1):
    t = min(1.0, k / (2 * hz)); s_ = t * t * (3 - 2 * t)
    ang = s_ * math.pi / 12
    lib.run_hand(sim, kern, phone, b1[phone, :3] + np.array([0, 0, 0.06]) * s_, (0, 0, math.sin(ang), math.cos(ang)), 1, k=2000.0)
    forces.append(m.force)
print("lift forces (max per 0.2 s):", [round(max(forces[i:i + 10]), 4) for i in range(0, len(forces), 10)])
from robosimstudio.core.math import quat_to_mat
bq = B()[phone]
loc_now = (X() - bq[:3]) @ quat_to_mat(bq[3:7]); loc_before = (x1 - b1[phone, :3]) @ quat_to_mat(b1[phone, 3:7])
ride = float(np.linalg.norm(loc_now - loc_before, axis=1).max())
check("rides_lifted_phone", m.state == "stuck" and ride < 0.002 and float(np.linalg.norm(bq[:3] - b1[phone, :3])) > 0.05,
      label_offset_on_phone_mm=ride * 1e3, bonds=m.bonds)
lib.run_hand(sim, kern, phone, b1[phone, :3] + np.array([0, 0, 0.001]), (0, 0, 0, 1), 2 * hz, k=150.0)
sim.run(hz)
# 5. peeled by its tab (the first row of nodes along x = min end), drawn up and back over 2 s
xs = X()
tab = np.flatnonzero(xs[:, 0] < xs[:, 0].min() + 1e-4)
tab0 = xs[tab]
hold_phone = None
pid = bridge.pin_nodes("label", nodes[tab], tab0, stiffness=300.0)
steps = int(2 * hz)
trace = []
for k in range(1, steps + 1):
    t = k / steps
    bridge.set_pin_targets(pid, tab0 + np.array([0.06 * t, 0.0, 0.08 * t]))
    sim.run(1)
    trace.append(m.bonds)
check("peels_by_tab", m.state == "peeled" and m.bonds == 0 and m.peeled >= 0.8 * len(nodes) and trace[0] > 0,
      state=m.state, bonds_trace=trace[:: max(1, steps // 10)], peeled=m.peeled, peak_force_n=m.peak_force,
      breaks=m.breaks)
# 6. pressed back on: the hand takes the whole label (as it hangs), lays it back flat over the phone and lets go
bridge.unpin(pid)
hang = X()
target_c = np.array([0.05, 0.01, top])


def back(t):
    flat = rest - rest.mean(axis=0)
    c_hi = target_c + np.array([0, 0, 0.04])
    if t < 0.5:
        return hang + (flat + c_hi - hang) * (t / 0.5)
    return flat + c_hi + (target_c - np.array([0, 0, 0.001]) - c_hi) * ((t - 0.5) / 0.5)


hand = carry(allk, back, int(1.5 * hz))
sim.run(int(0.2 * hz))
bridge.unpin(hand)
sim.run(hz)
x2 = X()
sim.run(hz)
check("presses_back_and_sticks_again", m.state == "stuck" and m.bonds >= 0.8 * len(nodes) and m.snaps >= 2
      and float(np.abs(X() - x2).max()) < 0.001, state=m.state, bonds=m.bonds, sticks=m.sticks, snaps=m.snaps,
      events=m.events)
# 7. set_state and reset
M.set_state("label_glue", "peeled")
check("set_state_peeled", m.state == "peeled" and m.bonds == 0 and not m.bond_ids)
sim.run(hz)
check("does_not_restick_without_being_lifted", m.state == "peeled" and m.bonds == 0, bonds=m.bonds)
M.set_state("label_glue", "stuck")
check("set_state_stuck_bonds_where_it_lies", m.state == "stuck" and m.bonds >= 0.8 * len(nodes), bonds=m.bonds)
sim.reset()
sim.run(hz)
check("reset", m.state == "peeled" and m.bonds == 0 and m.sticks == 0 and float(np.abs(X() - x0).max()) < 0.003,
      state=m.state, bonds=m.bonds, label_from_start_mm=float(np.abs(X() - x0).max()) * 1e3)
check("finite", bool(sim.state_is_finite()))
print(json.dumps({"all_ok": all(r["ok"] for r in results.values())}))
(HERE / "restick_result.json").write_text(json.dumps(results, indent=1, default=str))
