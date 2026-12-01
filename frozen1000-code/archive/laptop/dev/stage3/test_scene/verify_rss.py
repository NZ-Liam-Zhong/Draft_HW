"""RSS-side checks of the stage-3 test scene (a bolt seated in a block): rest, crack, pitch, free, re-engage, seat.

    python verify_rss.py [out.json] [--device cpu|cuda:0]     (prints and writes JSON; exit 1 on a failed check)

1. rest 2 s seated: every body within 2 mm, still seated;
2. a loosening torque of 0.5x the crack torque for 0.5 s holds, the weld reading the torque;
3. a torque ramped from 0.5x up cracks it (seated -> threaded) at the crack torque;
4. a nut runner turns it out at 2 rev/s: travel per turn vs the pitch (from the bodies' poses, the turn
   unwrapped independently of the stepper), until it comes free (threaded -> loose) past thread_len;
5. held (no spin) and lifted clear of the entry, then let go: it drops back onto the axis and engages
   (loose -> threaded) at the thread entry; it holds there under its weight;
6. turned back in: it seats (threaded -> seated); rest 1 s.
"""

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import warp as wp

HERE = Path(__file__).resolve().parent


@wp.kernel
def _push(body: int, wrench: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    wp.atomic_add(body_f, body, wrench[0])


@wp.kernel
def _drive(body: int, params: wp.array[float], body_qd: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    # params: [active, target_w, gain, feedforward, max_torque], about world z
    if params[0] == 0.0:
        return
    w = wp.spatial_bottom(body_qd[body])[2]
    tau = wp.clamp(params[3] + params[2] * (params[1] - w), -params[4], params[4])
    wp.atomic_add(body_f, body, wp.spatial_vector(wp.vec3(0.0), wp.vec3(0.0, 0.0, tau)))


class Hooks:
    """A wrench and a nut runner on one body (``rigid_force`` hooks): ``wrench(force, torque)``, ``drive(...)``."""

    def __init__(self, sim, body: int, inertia: float):
        self.sim, self.body, dev = sim, body, sim.model.device
        self.w = wp.zeros(1, dtype=wp.spatial_vector, device=dev)
        self.d = wp.zeros(5, dtype=float, device=dev)
        self.gain = 0.9 * inertia / sim.pipeline.sim_dt
        sim.pipeline.hooks.rigid_force.append(self._hook)
        sim.pipeline.invalidate_graph()

    def _hook(self, state, dt):
        dev = self.sim.model.device
        wp.launch(_push, 1, inputs=[self.body, self.w], outputs=[state.body_f], device=dev)
        wp.launch(_drive, 1, inputs=[self.body, self.d, state.body_qd], outputs=[state.body_f], device=dev)

    def wrench(self, force=(0, 0, 0), torque=(0, 0, 0)):
        self.w.assign(np.array([[*force, *torque]], dtype=np.float32))

    def drive(self, w_target=0.0, ff=0.0, max_torque=0.0, active=True):
        self.d.assign(np.array([float(active), w_target, self.gain, ff, max_torque], dtype=np.float32))


def load_scene():
    spec = importlib.util.spec_from_file_location("stage3_scene", HERE / "scene.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.scene


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=str(HERE / "verify_rss.json"))
    ap.add_argument("--device", default=None)
    a = ap.parse_args()
    sim = load_scene().build(**({"device": a.device} if a.device else {}))
    hz = int(sim.pipeline.control_hz)
    labels = list(sim.model.body_label)
    bolt, block = labels.index("bolt"), labels.index("block")
    m = sim.mechanisms["bolt_screw"]
    spec = m.spec
    crack, pitch, thread_len = float(spec.crack_torque), float(spec.pitch), float(spec.thread_len)
    inertia = float(np.asarray(m.axis_b) @ np.asarray(sim.model.body_inertia.numpy()[bolt]) @ np.asarray(m.axis_b))
    hooks = Hooks(sim, bolt, inertia)
    out: dict = {"device": str(sim.model.device), "crack_torque_nm": crack, "pitch_m": pitch, "thread_len_m": thread_len}
    checks: dict = {}

    def q():
        return sim.pipeline.state_0.body_q.numpy()

    def yaw() -> float:
        x, y, z, w = q()[bolt][3:7]
        return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))

    # 1. rest
    q0 = q().copy()
    sim.run(2 * hz)
    drift = {labels[i]: float(np.linalg.norm(q()[i, :3] - q0[i, :3])) for i in range(len(labels))}
    out["rest"] = {"drift_m": drift, "state": m.state, "weld_force_n": m.force, "weld_torque_nm": m.torque}
    checks["rest_seated_drift_lt_2mm"] = max(drift.values()) < 0.002 and m.state == "seated"

    # 2. below the crack torque
    hooks.wrench(torque=(0, 0, 0.5 * crack))
    sim.run(hz // 2)
    out["below"] = {"applied_nm": 0.5 * crack, "state": m.state, "torque_read_nm": m.torque, "twist_rad": m.angle}
    checks["half_crack_torque_holds"] = m.state == "seated" and abs(m.torque - 0.5 * crack) < 0.05 * crack

    # 3. ramp until it cracks
    applied = 0.5 * crack
    for k in range(60):
        applied = (0.5 + k / 40.0) * crack
        hooks.wrench(torque=(0, 0, applied))
        sim.run(1)
        if m.state != "seated":
            break
    out["crack"] = {"applied_nm_at_crack": applied, "ratio": applied / crack, "state": m.state,
                    "peak_torque_read_nm": m.peak_torque}
    checks["cracks_at_crack_torque_10pct"] = m.state == "threaded" and abs(applied / crack - 1.0) < 0.1
    hooks.wrench()

    # 4. turn it out at 2 rev/s with a nut runner (feedforward = the thread friction)
    friction = float(spec.thread_friction)
    hooks.drive(w_target=4 * math.pi, ff=friction, max_torque=2.0 * crack)
    trace, turn, prev = [], 0.0, yaw()
    rel0 = None
    for _ in range(12 * hz):
        sim.run(1)
        y = yaw()
        turn += (y - prev + math.pi) % (2 * math.pi) - math.pi
        prev = y
        rel = float(q()[bolt][2] - q()[block][2])
        rel0 = rel if rel0 is None else rel0
        trace.append({"t": round(len(trace) / hz, 3), "state": m.state, "turns": turn / (2 * math.pi),
                      "rise_m": rel - rel0, "travel_m": m.travel, "helix_m": m.thread_travel})
        if m.state == "loose":
            break
    threaded = [r for r in trace if r["state"] == "threaded"]
    a0, a1 = threaded[2], threaded[-2]
    per_turn = (a1["rise_m"] - a0["rise_m"]) / (a1["turns"] - a0["turns"])
    out["turn_out"] = {
        "turns": a1["turns"] - a0["turns"],
        "rise_m": a1["rise_m"] - a0["rise_m"],
        "advance_per_turn_m": per_turn,
        "advance_error": per_turn / pitch - 1.0,
        "stepper_turns": m.turn / (2 * math.pi),
        "freed_at_travel_m": trace[-1]["travel_m"],
        "state": m.state,
        "trace_every_0.5s": trace[:: hz // 2],
    }
    checks["advance_per_turn_within_10pct"] = abs(per_turn / pitch - 1.0) < 0.1
    checks["free_after_thread_len"] = m.state == "loose" and trace[-1]["travel_m"] >= thread_len - 0.0005

    # 5. hold it (no spin), lift it clear of the entry, let go: it drops and engages
    hooks.drive(w_target=0.0, ff=0.0, max_torque=2.0 * crack)
    weight = float(sim.model.body_mass.numpy()[bolt]) * 9.81
    for _ in range(3 * hz):
        hooks.wrench(force=(0, 0, 1.5 * weight))
        sim.run(1)
        if m.travel > thread_len + float(spec.release_tol) + 0.001:
            break
    lifted = {"travel_m": m.travel, "armed": m.armed, "state": m.state}
    hooks.wrench()
    for _ in range(2 * hz):
        sim.run(1)
        if m.state == "threaded":
            break
    engaged = {"state": m.state, "travel_m": m.travel, "helix_m": m.thread_travel, "lateral_m": m.lateral, "tilt_rad": m.tilt}
    sim.run(hz)
    held = {"state": m.state, "travel_m": m.travel}
    out["reengage"] = {"lifted": lifted, "engaged": engaged, "held_1s": held}
    checks["reengages_at_entry"] = (engaged["state"] == "threaded" and m.engages == 1
                                    and abs(engaged["helix_m"] - thread_len) < 0.002)
    checks["threaded_holds_under_weight"] = held["state"] == "threaded" and abs(held["travel_m"] - engaged["helix_m"]) < 0.0005

    # 6. turn it back in until it seats; rest
    hooks.drive(w_target=-4 * math.pi, ff=-friction, max_torque=2.0 * crack)
    t0, s0 = m.turn, m.travel
    for _ in range(12 * hz):
        sim.run(1)
        if m.state == "seated":
            break
    hooks.drive(active=False)
    turned_in = {"state": m.state, "turns": (m.turn - t0) / (2 * math.pi), "travel_change_m": m.travel - s0}
    qa = q()[bolt].copy()
    sim.run(hz)
    turned_in["rest_drift_after_seat_m"] = float(np.linalg.norm(q()[bolt][:3] - qa[:3]))
    turned_in["state_after_rest"] = m.state
    out["turn_in"] = turned_in
    checks["seats_when_turned_in"] = m.state == "seated" and m.seats == 1
    checks["rest_after_seat_lt_2mm"] = turned_in["rest_drift_after_seat_m"] < 0.002

    out["events"] = [list(e) for e in m.events]
    out["report"] = m.report()
    out["checks"] = checks
    out["ok"] = all(checks.values())
    text = json.dumps(out, indent=2, default=float)
    print(text)
    Path(a.out).write_text(text)
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
