"""Isaac-side check of the exported screw: PhysX's threaded joints and the rss_mechanisms controller, end to end.

    OMNI_KIT_ACCEPT_EULA=YES PYTHONPATH=<dir with rss_mechanisms> <isaac python> isaac_screw.py <out_dir> [--gpu 0]

The exported stage (scene.usda: the bolt seated in the block) is attached to PhysX and stepped at the manifest's
rate; ``rss_mechanisms.Controller`` with the ``IsaacAdapter`` ticks every 8 steps (62.5 Hz), as an evaluation
loop would. The bolt is driven by a torque about its axis (two opposite tangential forces, re-applied every
step), and lifted by a force:

1. rest 1 s: seated, the bolt within 2 mm;
2. a torque ramped from 0.5x the crack torque: PhysX breaks the seated FixedJoint (breakTorque) and the
   controller goes seated -> threaded;
3. a constant loosening torque: the bolt turns and rises; the rise per turn against the pitch (from PhysX's
   poses, turns unwrapped here), until the controller frees it past thread_len (threaded -> loose);
4. lifted clear of the thread entry and let go: it drops onto the hole's axis and the controller engages it
   (loose -> threaded); held 1 s under its weight;
5. a tightening torque: it turns in, and the controller seats it (threaded -> seated); rest 1 s.

Writes isaac_screw.json; exit 1 on a failed check.
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_dir")
    ap.add_argument("--gpu", type=int, default=None)
    a = ap.parse_args()
    out = Path(a.out_dir).resolve()
    manifest = json.loads((out / "manifest.json").read_text())
    config = {"headless": True}
    if a.gpu is not None:
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
    from isaacsim import SimulationApp

    app = SimulationApp(config)
    report: dict = {}
    checks: dict = {}
    try:
        from omni.physx import get_physx_simulation_interface
        from pxr import PhysicsSchemaTools, Usd, UsdPhysics, UsdUtils
        from rss_mechanisms import Controller
        from rss_mechanisms.adapters.isaac import IsaacAdapter
        from rss_mechanisms.poses import q_rotate, relative

        sim = get_physx_simulation_interface()
        desc = next(d for d in manifest["mechanisms"] if d["type"] == "screw")
        name = desc["name"]
        block, bolt = desc["bodies"]
        p = desc["params"]
        pitch, thread_len = float(p["pitch_m"]), float(p["thread_len_m"])
        crack = float(desc["break"]["torque"])
        release = float(desc["triggers"]["thread"]["release_pos_tol_m"])
        seat_p = p["rel_pose"]["p"]
        axis_a = p["axis"]
        report.update(screw=name, pitch_m=pitch, thread_len_m=thread_len, crack_torque_nm=crack,
                      gear_ratio_deg_per_m=p["isaac"]["gear_ratio_deg_per_m"],
                      turn_damping=p["isaac"]["turn_damping_nm_s_per_deg"])

        stage = Usd.Stage.Open(str(out / manifest["stage"]))
        mass = float(UsdPhysics.MassAPI(stage.GetPrimAtPath(bolt)).GetMassAttr().Get())
        sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
        sim.attach_stage(sid)
        body = PhysicsSchemaTools.sdfPathToInt(bolt)
        hz = float(manifest.get("physics_hz") or 500)
        dt = 1.0 / hz
        clock = {"t": 0.0}
        adapter = IsaacAdapter(stage, time_fn=lambda: clock["t"])
        ctl = Controller.from_stage(stage, adapter)
        machine = ctl.machines[name]
        load = {"torque": 0.0, "lift": 0.0}
        R = 0.01  # lever arm of the couple [m]

        def poses():
            pa = adapter.body_pose(block)
            pb = adapter.body_pose(bolt)
            return pa, pb

        def apply_load():
            pa, pb = poses()
            axis = q_rotate(pa[1], axis_a)
            e1 = (1.0, 0.0, 0.0) if abs(axis[0]) < 0.9 else (0.0, 1.0, 0.0)
            e1 = [e1[i] - sum(e1[k] * axis[k] for k in range(3)) * axis[i] for i in range(3)]
            n = math.sqrt(sum(v * v for v in e1))
            e1 = [v / n for v in e1]
            e2 = [axis[1] * e1[2] - axis[2] * e1[1], axis[2] * e1[0] - axis[0] * e1[2], axis[0] * e1[1] - axis[1] * e1[0]]
            c = pb[0]
            if load["torque"]:
                f = load["torque"] / (2 * R)
                for sgn in (1.0, -1.0):
                    pos = tuple(c[i] + sgn * R * e1[i] for i in range(3))
                    sim.apply_force_at_pos(sid, body, tuple(sgn * f * e2[i] for i in range(3)), pos)
            if load["lift"]:
                sim.apply_force_at_pos(sid, body, tuple(load["lift"] * axis[i] for i in range(3)), tuple(c))

        state = {"step": 0, "turn": 0.0, "prev": None}

        def coords():
            pa, pb = poses()
            rel = relative(pa, pb)
            travel = sum((rel[0][i] - seat_p[i]) * axis_a[i] for i in range(3))
            return travel, machine.twist

        def step(n=1):
            events = []
            for _ in range(n):
                apply_load()
                sim.simulate(dt, clock["t"])
                sim.fetch_results()
                clock["t"] += dt
                state["step"] += 1
                if state["step"] % 8 == 0:
                    events += ctl.step()
                    tw = machine.twist
                    if state["prev"] is not None:
                        state["turn"] += (tw - state["prev"] + math.pi) % (2 * math.pi) - math.pi
                    state["prev"] = tw
            return events

        # 1. rest
        step(8)
        _, b0 = poses()
        step(int(hz))
        _, b1 = poses()
        drift = math.dist(b0[0], b1[0])
        report["rest"] = {"state": ctl.state(name), "bolt_drift_m": drift, "enabled": ctl.enabled_joints(name)}
        checks["rest_seated_drift_lt_2mm"] = ctl.state(name) == "seated" and drift < 0.002

        # 2. ramp the loosening torque until the seated joint breaks
        cracked_at = None
        for k in range(150):
            load["torque"] = (0.5 + k / 100.0) * crack
            step(8)
            if ctl.state(name) != "seated":
                cracked_at = load["torque"]
                break
        report["crack"] = {"applied_nm": cracked_at, "ratio": None if cracked_at is None else cracked_at / crack,
                           "state": ctl.state(name), "break_source": dict(adapter.break_source),
                           "events": ctl.event_log()}
        checks["cracks_near_crack_torque"] = cracked_at is not None and 0.85 <= cracked_at / crack <= 1.25

        # 3. turn it out with a constant torque until the controller frees it
        load["torque"] = 0.01
        trace = []
        state["turn"], state["prev"] = 0.0, machine.twist
        s_start = coords()[0]
        for _ in range(int(20 * hz / 8)):
            step(8)
            s, _ = coords()
            trace.append({"t": round(clock["t"], 3), "state": ctl.state(name), "travel_m": round(s, 6),
                          "turns": round(state["turn"] / (2 * math.pi), 5)})
            if ctl.state(name) == "loose":
                break
        threaded = [r for r in trace if r["state"] == "threaded"]
        a0, a1 = threaded[5], threaded[-2]
        per_turn = (a1["travel_m"] - a0["travel_m"]) / (a1["turns"] - a0["turns"])
        report["turn_out"] = {
            "torque_nm": load["torque"],
            "turns": a1["turns"] - a0["turns"],
            "rise_m": a1["travel_m"] - a0["travel_m"],
            "advance_per_turn_m": per_turn,
            "advance_error": per_turn / pitch - 1.0,
            "turn_rate_rev_s": (a1["turns"] - a0["turns"]) / (a1["t"] - a0["t"]),
            "start_travel_m": s_start,
            "freed_at_travel_m": trace[-1]["travel_m"],
            "state": ctl.state(name),
            "trace_every_0.5s": trace[:: max(1, int(hz / 16))],
        }
        checks["advance_per_turn_within_10pct"] = abs(per_turn / pitch - 1.0) < 0.1
        checks["free_after_thread_len"] = ctl.state(name) == "loose" and trace[-1]["travel_m"] >= thread_len - 0.0005

        # 4. lift it clear of the entry, let go: it drops back onto the axis and engages
        load["torque"] = 0.0
        load["lift"] = 1.5 * mass * 9.81
        for _ in range(int(3 * hz / 8)):
            step(8)
            if coords()[0] > thread_len + release + 0.001:
                break
        lifted = {"travel_m": coords()[0], "state": ctl.state(name), "armed": machine.armed}
        load["lift"] = 0.0
        for _ in range(int(2 * hz / 8)):
            step(8)
            if ctl.state(name) == "threaded":
                break
        engaged = {"state": ctl.state(name), "travel_m": coords()[0], "lateral_m": machine.lateral, "tilt_rad": machine.tilt}
        step(int(hz))
        held = {"state": ctl.state(name), "travel_m": coords()[0]}
        report["reengage"] = {"lifted": lifted, "engaged": engaged, "held_1s": held}
        checks["reengages_at_entry"] = engaged["state"] == "threaded" and abs(engaged["travel_m"] - thread_len) < 0.003
        checks["threaded_holds_under_weight"] = held["state"] == "threaded" and abs(held["travel_m"] - engaged["travel_m"]) < 0.001

        # 5. turn it in until it seats; rest
        load["torque"] = -0.01
        state["turn"], state["prev"] = 0.0, machine.twist
        for _ in range(int(20 * hz / 8)):
            step(8)
            if ctl.state(name) == "seated":
                break
        load["torque"] = 0.0
        turned_in = {"state": ctl.state(name), "turns": state["turn"] / (2 * math.pi), "travel_m": coords()[0]}
        _, b0 = poses()
        step(int(hz))
        _, b1 = poses()
        turned_in.update(rest_drift_m=math.dist(b0[0], b1[0]), state_after_rest=ctl.state(name),
                         travel_after_rest_m=coords()[0])
        report["turn_in"] = turned_in
        checks["seats_when_turned_in"] = turned_in["state_after_rest"] == "seated"
        checks["rest_after_seat_lt_2mm"] = turned_in["rest_drift_m"] < 0.002

        report["events"] = ctl.event_log()
        transitions = [(e["from_state"], e["to_state"]) for e in report["events"]]
        checks["controller_transitions"] = transitions == [("seated", "threaded"), ("threaded", "loose"),
                                                           ("loose", "threaded"), ("threaded", "seated")]
        sim.detach_stage()
    except Exception:  # noqa: BLE001
        import traceback

        report["error"] = traceback.format_exc()
    report["checks"] = checks
    report["ok"] = bool(checks) and all(checks.values()) and "error" not in report
    (out / "isaac_screw.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2), flush=True)
    app.close()
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
