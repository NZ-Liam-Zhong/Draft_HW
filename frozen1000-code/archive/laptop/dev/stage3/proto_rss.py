"""Prototype measurements of rss.screw on MuJoCo (CPU or GPU): rest, crack, advance per turn, unthread, re-engage."""

import json
import math
import sys

import numpy as np
import warp as wp

import robosimstudio as rss


@wp.kernel
def _push(body: int, wrench: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    wp.atomic_add(body_f, body, wrench[0])


@wp.kernel
def _drive(body: int, params: wp.array[float], body_qd: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    # params: [active, target_w, gain, feedforward, max_torque] about world z
    if params[0] == 0.0:
        return
    w = wp.spatial_bottom(body_qd[body])[2]
    tau = params[3] + params[2] * (params[1] - w)
    tau = wp.clamp(tau, -params[4], params[4])
    wp.atomic_add(body_f, body, wp.spatial_vector(wp.vec3(0.0), wp.vec3(0.0, 0.0, tau)))


class Driver:
    """A nut runner about world z: speed-limited torque, ``tau = ff + gain (w_target - w)`` clamped to max."""

    def __init__(self, sim, body, inertia):
        self.sim, self.body = sim, body
        self.gain = 0.9 * inertia / sim.pipeline.sim_dt
        self.arr = wp.zeros(5, dtype=float, device=sim.model.device)
        sim.pipeline.hooks.rigid_force.append(self.hook)
        sim.pipeline.invalidate_graph()

    def hook(self, state, dt):
        wp.launch(_drive, 1, inputs=[self.body, self.arr, state.body_qd], outputs=[state.body_f], device=self.sim.model.device)

    def set(self, w_target=0.0, ff=0.0, max_torque=0.0, active=True):
        self.arr.assign(np.array([1.0 if active else 0.0, w_target, self.gain, ff, max_torque], dtype=np.float32))


class Wrench:
    """A constant world wrench on one body while active (a rigid_force hook)."""

    def __init__(self, sim, body):
        self.sim, self.body = sim, body
        self.arr = wp.zeros(1, dtype=wp.spatial_vector, device=sim.model.device)
        sim.pipeline.hooks.rigid_force.append(self.hook)
        sim.pipeline.invalidate_graph()

    def hook(self, state, dt):
        wp.launch(_push, 1, inputs=[self.body, self.arr], outputs=[state.body_f], device=self.sim.model.device)

    def set(self, force=(0, 0, 0), torque=(0, 0, 0)):
        self.arr.assign(np.array([[*force, *torque]], dtype=np.float32))


def build(device):
    scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
    scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
    scene.add(rss.box(name="block", half=(0.03, 0.03, 0.02), at=(0.0, 0.0, 0.02), mass=0.5))
    scene.add(rss.cylinder(name="bolt", radius=0.005, half_height=0.01, at=(0.0, 0.0, 0.05), mass=0.02))
    scene.add(rss.screw("bolt_screw", "bolt", "block", pitch=0.002, thread_len=0.008, crack_torque=0.02))
    return scene.build(device=device)


def main():
    device = sys.argv[1] if len(sys.argv) > 1 else "cpu"
    sim = build(device)
    hz = int(sim.pipeline.control_hz)
    labels = list(sim.model.body_label)
    bolt = labels.index("bolt")
    m = sim.mechanisms["bolt_screw"]
    out = {}
    w = Wrench(sim, bolt)
    q0 = sim.pipeline.state_0.body_q.numpy().copy()
    sim.run(2 * hz)
    q1 = sim.pipeline.state_0.body_q.numpy()
    out["rest"] = {"drift_m": float(np.linalg.norm(q1[:, :3] - q0[:, :3], axis=1).max()), "state": m.state}
    # torque below crack
    w.set(torque=(0, 0, 0.5 * 0.02))
    sim.run(hz // 2)
    out["below"] = {"state": m.state, "torque_read": m.torque, "peak": m.peak_torque}
    # above crack: a ramp to 1.5x, then a nut runner at 2 rev/s
    for k in range(25):
        w.set(torque=(0, 0, (0.5 + k / 24.0) * 0.02))
        sim.run(1)
        if m.state != "seated":
            break
    out["cracked_at_torque"] = (0.5 + k / 24.0) * 0.02
    w.set()
    inertia = float(np.asarray(sim.model.body_inertia.numpy()[bolt])[2, 2])
    drv = Driver(sim, bolt, inertia)
    fr = float(m.spec.thread_friction)
    drv.set(w_target=4 * math.pi, ff=fr, max_torque=1.5 * 0.02)
    trace = []
    for k in range(4 * hz):
        sim.run(1)
        trace.append((round(float(k + 1) / hz, 3), m.state, round(m.travel, 6), round(m.turn / (2 * math.pi), 4),
                      round(m.thread_travel, 6)))
        if m.state == "loose":
            break
    out["crack_and_turn"] = {"events": [list(e) for e in m.events], "trace_tail": trace[-5:], "trace_head": trace[:8]}
    thr = [t for t in trace if t[1] == "threaded"]
    if len(thr) > 4:
        a, b = thr[2], thr[-2]
        dturn = b[3] - a[3]
        out["advance"] = {"turns": dturn, "travel": b[2] - a[2], "per_turn": (b[2] - a[2]) / dturn if dturn else None}
    drv.set(w_target=0.0, ff=0.0, max_torque=1.5 * 0.02)  # a gripper holding it: no spin
    # lift it clear of the entry (arms it), let it drop back: it engages at the entry
    lift = 1.5 * 0.02 * 9.81
    for _ in range(3 * hz):
        w.set(force=(0, 0, lift))
        sim.run(1)
        if m.travel > m.spec.thread_len + m.spec.release_tol + 0.001:
            break
    w.set()
    out["lifted"] = {"travel": m.travel, "armed": m.armed, "state": m.state}
    for _ in range(hz):
        sim.run(1)
        if m.state == "threaded":
            break
    out["engaged"] = {"state": m.state, "travel": m.travel, "thread_travel": m.thread_travel}
    sim.run(hz // 2)
    out["hold_after_engage"] = {"state": m.state, "travel": m.travel, "turns": m.turn / (2 * math.pi)}
    drv.set(w_target=-4 * math.pi, ff=-fr, max_torque=1.5 * 0.02)
    t0, s0 = m.turn, m.travel
    for _ in range(4 * hz):
        sim.run(1)
        if m.state == "seated":
            break
    out["turned_in"] = {"state": m.state, "travel": m.travel, "turns": (m.turn - t0) / (2 * math.pi),
                        "travel_change": m.travel - s0, "events": [list(e) for e in m.events]}
    drv.set(active=False)
    q0 = sim.pipeline.state_0.body_q.numpy()[bolt].copy()
    sim.run(hz)
    q1 = sim.pipeline.state_0.body_q.numpy()[bolt]
    out["rest_after_seat"] = {"state": m.state, "drift_m": float(np.linalg.norm(q1[:3] - q0[:3]))}
    out["report"] = m.report()
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
