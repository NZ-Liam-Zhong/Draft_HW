"""RSS-side checks of the stage-4 test scene: a sealed bag with a note inside, and a label on a phone.

    python verify_rss.py [out.json] [--device cpu|cuda:0]     (prints and writes JSON; exit 1 on a failed check)

"Hands" here are SuperDex node pins driven to moving targets: a pinch on a patch of cloth, its pull read off the
pins' stretch.

1. rest 2 s: the seal stays closed (every point), the mouth shut, the note between the bag's layers; the label
   keeps every bond and stays put on the phone within 1 mm;
2. lifted by its lip: the bag hangs from its top lip 60 mm up for 1 s: the seal holds, the note stays inside;
3. pulled open: the bag's bottom held to the table, its top lip drawn up 4 mm/s: the seal peels open point by
   point, each when its pull passes the break force, the grip's pull at the first break ~ the points' pulls
   summed, and drawn on the mouth opens;
4. pressed shut: the top lip's mouth rows pressed back down onto the bottom ones: every point closes again
   (open -> closed), and the seal holds 1 s with the hands off;
5. the label peeled: its edge gripped and drawn up and back; bonds let go row by row until it is peeled;
6. a reset puts everything back: closed, every bond made.
"""

import argparse
import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def load_scene():
    spec = importlib.util.spec_from_file_location("stage4_scene", HERE / "scene.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.scene


class Grip:
    """A pinch on some nodes: pinned to targets, moved by ``aim(offset)``, its pull [N] read by ``pull()``."""

    def __init__(self, sim, bridge, entity, nodes, stiffness=3000.0):
        self.sim, self.bridge, self.nodes, self.k = sim, bridge, np.asarray(nodes, np.int64), float(stiffness)
        self.base = self.points().copy()
        self.target = self.base.copy()
        self.pin = bridge.pin_nodes(entity, self.nodes, self.base, stiffness=self.k)

    def points(self):
        return self.sim.pipeline.state_0.particle_q.numpy().astype(np.float64)[self.nodes]

    def aim(self, offset=None, targets=None):
        self.target = self.base + np.asarray(offset) if targets is None else np.asarray(targets, np.float64)
        self.bridge.set_pin_targets(self.pin, self.target)

    def pull(self) -> np.ndarray:
        """What the grip pulls the cloth with [N, world]: stiffness times the targets' lead, summed."""
        return self.k * (self.target - self.points()).sum(axis=0)

    def release(self):
        self.bridge.unpin(self.pin)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=str(HERE / "verify_rss.json"))
    ap.add_argument("--device", default=None)
    a = ap.parse_args()
    import robosimstudio as rss
    from robosimstudio.core.math import quat_to_mat
    from robosimstudio.domains.capabilities import host_bridge
    from robosimstudio_materials.bag import mouth_opening

    print("robosimstudio from", rss.__file__, flush=True)
    t0 = time.time()
    sim = load_scene().build(**({"device": a.device} if a.device else {}))
    out: dict = {"device": str(sim.model.device), "build_s": round(time.time() - t0, 1)}
    hz = int(sim.pipeline.control_hz)
    labels = list(sim.model.body_label)
    seal, glue = sim.mechanisms["zip"], sim.mechanisms["label_glue"]
    phone = labels.index("phone")
    ent = {e.name: e for e in sim.scene.entities if getattr(e, "name", "")}
    bag, label, note = ent["bag"], ent["label"], ent["note"]
    bridge = host_bridge(sim.pipeline, "bag")
    start = int(np.asarray(bag.particles).min())
    nx = int(bag.spec.cells[0])
    bf = float(seal.spec.break_force)
    checks: dict = {}

    def q():
        return sim.pipeline.state_0.body_q.numpy().astype(np.float64)

    def pq():
        return sim.pipeline.state_0.particle_q.numpy().astype(np.float64)

    def mouth():
        return {k: round(v, 5) for k, v in mouth_opening(pq()[bag.particles], bag).items()}

    def label_on_phone():
        pose = q()[phone]
        return (pq()[label.particles] - pose[:3]) @ quat_to_mat(pose[3:7])

    def note_inside():
        """The note's height against the bag's layers over and under it [m]: inside if bottom < note < top."""
        mid = pq()[note.particles].mean(axis=0)
        lo = pq()[start + bag.bottom[1:-1, 1:-1]].reshape(-1, 3)
        hi = pq()[start + bag.top[1:nx, 1:-1]].reshape(-1, 3)

        def near(p):
            return p[np.hypot(p[:, 0] - mid[0], p[:, 1] - mid[1]) < 0.015]

        return {"note_z": float(mid[2]), "bottom_z": float(near(lo)[:, 2].mean()), "top_z": float(near(hi)[:, 2].mean())}

    def inside(n):
        return n["bottom_z"] < n["note_z"] < n["top_z"]

    def points():
        return [{"closed": bool(p.joined), "force_n": round(p.force, 4), "gap_m": round(p.gap, 5)} for p in seal.points]

    out["built"] = {"label_bonds": glue.bonds, "mouth": mouth(), "seal_points": len(seal.points),
                    "pairs_per_point": [len(p.a_nodes) for p in seal.points]}
    print("built", json.dumps(out["built"]), flush=True)

    # 1. rest
    l0, t0 = label_on_phone(), time.time()
    sim.run(2 * hz)
    step_ms = (time.time() - t0) / (2 * hz) * 1000
    label_drift = float(np.linalg.norm(label_on_phone() - l0, axis=1).max())
    out["rest"] = {
        "step_ms": round(step_ms, 1),
        "seal_state": seal.state,
        "points": points(),
        "mouth": mouth(),
        "note": note_inside(),
        "label_state": glue.state,
        "label_bonds": glue.bonds,
        "label_peak_bond_force_n": round(glue.peak_force, 6),
        "label_drift_on_phone_m": label_drift,
    }
    print("rest", json.dumps(out["rest"], default=float), flush=True)
    checks["rest_seal_closed"] = seal.state == "closed" and all(p.joined for p in seal.points)
    checks["rest_mouth_shut_lt_12mm"] = out["rest"]["mouth"]["height"] < 0.012
    checks["rest_note_inside"] = inside(out["rest"]["note"])
    checks["rest_label_stuck"] = glue.state == "stuck" and glue.bonds == out["built"]["label_bonds"] > 0
    checks["rest_label_drift_lt_1mm"] = label_drift < 0.001

    # 2. lift the bag by its top lip 60 mm (a smooth 2 s move), hold 1 s, set it down again
    def smooth(t):
        t = min(max(t, 0.0), 1.0)
        return 0.5 - 0.5 * math.cos(math.pi * t)

    lip = start + bag.top[nx + 1 :, 1:-1].reshape(-1)
    grip = Grip(sim, bridge, "bag", lip)
    for k in range(2 * hz):
        grip.aim((0.0, 0.0, 0.06 * smooth(k / (2 * hz))))
        sim.run(1)
    sim.run(hz)
    out["lifted"] = {"seal_state": seal.state, "points": points(), "grip_pull_n": grip.pull().round(4).tolist(),
                     "lip_rise_m": float(grip.points()[:, 2].mean() - grip.base[:, 2].mean()),
                     "mouth_bottom_rise_m": float(pq()[np.concatenate([p.b_nodes for p in seal.points])][:, 2].mean()
                                                  - 0.0009), "note": note_inside()}
    print("lifted", json.dumps(out["lifted"], default=float), flush=True)
    checks["lifted_by_lip_stays_closed"] = seal.state == "closed" and out["lifted"]["mouth_bottom_rise_m"] > 0.03
    checks["lifted_note_inside"] = inside(out["lifted"]["note"])
    for k in range(2 * hz):  # back down
        grip.aim((0.0, 0.0, 0.06 * (1.0 - smooth(k / (2 * hz)))))
        sim.run(1)
    grip.release()
    sim.run(hz)

    # 3. pull it open: the bottom layer held down near the mouth, the top lip drawn up 4 mm/s
    hold = Grip(sim, bridge, "bag", start + bag.bottom[nx - 4 : nx - 1, 1:-1].reshape(-1))
    grip = Grip(sim, bridge, "bag", lip)
    trace, first = [], None
    lift = 0.0
    for k in range(int(12 * hz)):
        lift = min(0.05, 0.004 * k / hz)
        grip.aim((0.0, 0.0, lift))
        sim.run(1)
        row = {"lift_m": round(lift, 4), "grip_pull_z_n": round(float(grip.pull()[2]), 4), "points": points()}
        trace.append(row)
        if first is None and any(not p.joined for p in seal.points):
            prev = trace[-2] if len(trace) > 1 else row
            first = {"lift_m": row["lift_m"], "grip_pull_z_n": prev["grip_pull_z_n"],
                     "points_sum_n": round(sum(p["force_n"] for p in prev["points"]), 4),
                     "peaks_n": [round(p.peak_force, 4) for p in seal.points]}
        if all(not p.joined and p.armed for p in seal.points):
            break
    opened = {"mouth": mouth(), "points_armed": [bool(p.armed) for p in seal.points]}
    out["pull"] = {
        "break_force_n": bf,
        "first_break": first,
        "peaks_n": [round(p.peak_force, 4) for p in seal.points],
        "breaks": [p.breaks for p in seal.points],
        "seal_state": seal.state,
        "opened": opened,
        "events": [list(e) for e in seal.events],
        "trace_every_5": trace[::5],
    }
    print("pull", json.dumps({k: v for k, v in out["pull"].items() if k != "trace_every_5"}, default=float), flush=True)
    checks["pull_opens_every_point"] = seal.state == "open" and all(p.breaks >= 1 for p in seal.points)
    checks["each_point_peels_at_break_force_25pct"] = all(bf <= p.peak_force < 1.25 * bf for p in seal.points)
    checks["pull_mouth_opens_gt_15mm"] = opened["mouth"]["height"] > 0.015

    # 4. press it shut: the top lip's mouth rows (the seal's top nodes) pressed back onto the bottom ones over 1 s,
    # 0.5 mm past closed, by a soft pad; both hands let go as it closes
    grip.release()
    tops = np.concatenate([p.a_nodes for p in seal.points])
    press = Grip(sim, bridge, "bag", tops, stiffness=300.0)  # a soft pad, not a vice
    start_pts = press.points()
    closed_at = None
    for k in range(int(2.5 * hz)):
        f = smooth(k / hz)
        goal = []
        for p in seal.points:
            delta, held = bridge.tie_stretch("bag", p.a_nodes, p.b_nodes, p.offsets, p.rest, p.frames, turned=True)
            b_now = pq()[p.b_nodes]
            goal.append(b_now + held * (1.0 - 0.0005 / np.linalg.norm(held, axis=1, keepdims=True)))
        goal = np.concatenate(goal)
        press.aim(targets=(1.0 - f) * start_pts + f * goal)
        sim.run(1)
        if seal.state == "closed":
            closed_at = {"t": round(k / hz, 3), "fraction": round(f, 3), "closes": [p.closes for p in seal.points],
                         "press_pull_n": press.pull().round(4).tolist()}
            break
    press.release()
    hold.release()
    sim.run(hz)
    out["reclose"] = {"closed_at": closed_at, "after_1s_hands_off": seal.state, "points": points(), "mouth": mouth(),
                      "armed": [bool(p.armed) for p in seal.points], "closes": [p.closes for p in seal.points],
                      "events": [list(e) for e in seal.events]}
    print("reclose", json.dumps(out["reclose"], default=float), flush=True)
    checks["press_recloses"] = closed_at is not None and all(c >= 1 for c in closed_at["closes"])
    checks["reclosed_holds_1s"] = seal.state == "closed"

    # 5. peel the label: grip its -x edge row, draw it up and back over the label at 20 mm/s
    lp = np.asarray(label.particles, np.int64)
    pts = pq()[lp]
    edge = lp[pts[:, 0] < pts[:, 0].min() + 1e-4]
    peel = Grip(sim, bridge, "label", edge, stiffness=500.0)
    bonds0, peel_trace = glue.bonds, []
    for k in range(6 * hz):
        d = 0.02 * k / hz
        peel.aim((0.7 * d, 0.0, d))
        sim.run(1)
        peel_trace.append({"t": round(k / hz, 3), "drawn_m": round(d * math.sqrt(1.49), 4),
                           "pull_n": round(float(np.linalg.norm(peel.pull())), 4), "bonds": glue.bonds})
        if glue.state == "peeled":
            break
    peel.release()
    first_peel = next((r for r in peel_trace if r["bonds"] < bonds0), None)
    out["peel"] = {
        "bond_break_force_n": glue.spec.break_force,
        "bonds_before": bonds0,
        "bonds_after": glue.bonds,
        "label_state": glue.state,
        "peak_pull_n": max(r["pull_n"] for r in peel_trace),
        "first_break": first_peel,
        "phone_moved_m": float(np.linalg.norm(q()[phone, :3] - sim.model.body_q.numpy()[phone, :3])),
        "trace_every_10": peel_trace[::10],
        "events": [list(e) for e in glue.events],
    }
    print("peel", json.dumps({k: v for k, v in out["peel"].items() if k != "trace_every_10"}, default=float), flush=True)
    checks["label_holds_until_pulled"] = first_peel is not None and first_peel["pull_n"] > float(glue.spec.break_force)
    checks["label_peels_off"] = glue.state == "peeled" and glue.bonds == 0

    # 6. reset
    sim.reset()
    sim.run(hz // 2)
    out["reset"] = {"seal_state": seal.state, "points": points(), "label_state": glue.state,
                    "label_bonds": glue.bonds, "mouth": mouth()}
    print("reset", json.dumps(out["reset"], default=float), flush=True)
    checks["reset_restores"] = (seal.state == "closed" and glue.state == "stuck"
                                and glue.bonds == out["built"]["label_bonds"])

    out["seal_report"] = seal.report()
    out["label_report"] = glue.report()
    out["diverged"] = list(bridge.diverged_worlds)
    checks["never_diverged"] = not out["diverged"]
    out["checks"] = checks
    out["ok"] = all(checks.values())
    Path(a.out).write_text(json.dumps(out, indent=2, default=float))
    print("checks", json.dumps(checks), "ok", out["ok"], flush=True)
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
