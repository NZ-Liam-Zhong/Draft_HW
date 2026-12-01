"""Isaac-side check of the exported seal and label: PhysX's strips, attachments and joints, and the rss_mechanisms
controller, end to end.

    OMNI_KIT_ACCEPT_EULA=YES PYTHONPATH=<dir with rss_mechanisms> <isaac python> isaac_seal.py <out_dir> [--gpu 0]

The exported stage (scene.usda) is attached to PhysX and stepped at the manifest's rate; ``rss_mechanisms.Controller``
with the ``IsaacAdapter`` ticks every 8 steps, as an evaluation loop would. Forces on the seal's strips stand in
for a hand:

1. rest 1 s: the seal stays closed (every point's joint on, its strips within 2 mm of each other's closed pose),
   the bag's and the label's points finite, the label within 2 mm of where it was on the phone;
2. pulled apart: equal and opposite forces on every top and bottom strip, ramped 0.5 N/s: PhysX breaks the
   points' joints (breakForce) and the controller goes closed -> open; then each top strip held 8 mm over its
   closed place (a capped PD pinch), past release, so every point is armed;
3. pressed back: each top strip brought down onto its closed place over 1 s, the bottoms held, each point let go
   as it clicks shut: the controller closes every point (open -> closed); hands off, it holds 1 s;
4. the label: ``set_state("peeled")`` switches its attachment off (the controller's peel), and it is back on with
   ``set_state("stuck")``.

Writes isaac_seal.json; exit 1 on a failed check.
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
        from pxr import PhysicsSchemaTools, Usd, UsdUtils
        from rss_mechanisms import Controller
        from rss_mechanisms.adapters.isaac import IsaacAdapter
        from rss_mechanisms.poses import compose, inverse, pose_error, q_rotate, relative

        sim = get_physx_simulation_interface()
        seal = next(d for d in manifest["mechanisms"] if d["type"] == "seal")
        stick = next(d for d in manifest["mechanisms"] if d["type"] == "stick")
        name = seal["name"]
        points = seal["params"]["points"]
        bf = float(seal["break"]["force"])
        release = float(seal["triggers"]["close"]["release_pos_tol_m"])
        report.update(seal=name, points=len(points), break_force_n=bf, stick=stick["name"])

        stage = Usd.Stage.Open(str(out / manifest["stage"]))
        sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
        sim.attach_stage(sid)
        hz = float(manifest.get("physics_hz") or 500)
        dt = 1.0 / hz
        clock = {"t": 0.0}
        adapter = IsaacAdapter(stage, time_fn=lambda: clock["t"])
        log: list = []
        ctl = Controller.from_stage(stage, adapter, on_event=lambda e: log.append(e.to_dict()))
        machine = ctl.machines[name]
        ints = {p: PhysicsSchemaTools.sdfPathToInt(p) for pt in points for p in pt["bodies"]}
        # each strip's "hand": a constant force, or a capped PD hold toward a target position (a pinch on the strip)
        hands: dict = {}  # path -> {"force": (fx,fy,fz)} or {"target": (x,y,z), "kp", "cap"}
        prev: dict = {}
        label = stick["params"]["sheet"]
        phone = stick["bodies"][1]

        GRIP = ((0.004, 0.0, 0.0), (-0.004, 0.0, 0.0), (0.0, 0.012, 0.0), (0.0, -0.012, 0.0))  # a pinch (strip frame)

        def apply_load():
            for path, h in hands.items():
                now = adapter.body_pose(path)
                if "target" in h:
                    # a rigid pinch: a capped PD pull at three points of the strip toward the target pose's
                    for i, local in enumerate(GRIP):
                        x = compose(now, (local, (0.0, 0.0, 0.0, 1.0)))[0]
                        want = compose(h["target"], (local, (0.0, 0.0, 0.0, 1.0)))[0]
                        key = (path, i)
                        v = [(x[j] - prev.get(key, x)[j]) / dt for j in range(3)]
                        prev[key] = x
                        kp = h["kp"] / len(GRIP)
                        kd = 2.0 * math.sqrt(kp * 0.002 / len(GRIP))
                        f = [kp * (want[j] - x[j]) - kd * v[j] for j in range(3)]
                        n = math.sqrt(sum(c * c for c in f))
                        if n > h["cap"]:
                            f = [c * h["cap"] / n for c in f]
                        sim.apply_force_at_pos(sid, ints[path], tuple(f), tuple(x))
                else:
                    sim.apply_force_at_pos(sid, ints[path], tuple(h["force"]), tuple(now[0]))

        def push(f_top, f_bottom):
            hands.clear()
            for pt in points:
                hands[pt["bodies"][1]] = {"force": (0.0, 0.0, f_top)}
                hands[pt["bodies"][0]] = {"force": (0.0, 0.0, f_bottom)}

        def hold(targets: dict, kp=300.0, cap=2.0):
            """Pinch each strip and hold it at a target pose ``((x, y, z), (qx, qy, qz, qw))``."""
            hands.clear()
            for path, t in targets.items():
                hands[path] = {"target": t, "kp": kp, "cap": cap}

        def rels():
            out_ = []
            for pt in points:
                pa, pb = adapter.body_pose(pt["bodies"][0]), adapter.body_pose(pt["bodies"][1])
                rel = relative(pa, pb)
                want = (tuple(pt["rel_pose"]["p"]), tuple(pt["rel_pose"]["q"]))
                out_.append(pose_error(rel, want))
            return out_

        def label_in_phone():
            pts = stage.GetPrimAtPath(label).GetAttribute("points").Get()
            ph = adapter.body_pose(phone)
            inv = inverse(ph)
            return [compose(inv, ((float(v[0]), float(v[1]), float(v[2])), (0, 0, 0, 1)))[0] for v in pts]

        state = {"step": 0}

        def step(n=1):
            new = []
            for _ in range(n):
                apply_load()
                sim.simulate(dt, clock["t"])
                sim.fetch_results()
                clock["t"] += dt
                state["step"] += 1
                if state["step"] % 8 == 0:
                    new += ctl.step()
            return new

        def finite_points(path):
            pts = stage.GetPrimAtPath(path).GetAttribute("points").Get()
            return all(math.isfinite(c) for v in pts for c in v)

        # 1. rest
        step(8)
        l0 = label_in_phone()
        e0 = rels()
        step(int(hz))
        e1 = rels()
        l1 = label_in_phone()
        label_drift = max(math.dist(p, q) for p, q in zip(l0, l1))
        report["rest"] = {"state": ctl.state(name), "enabled": ctl.enabled_joints(name),
                          "strip_rel_error_m": [round(e[0], 6) for e in e1],
                          "strip_rel_motion_m": [round(abs(b[0] - a_[0]), 6) for a_, b in zip(e0, e1)],
                          "label_drift_on_phone_m": round(label_drift, 6),
                          "bag_finite": finite_points(seal["params"]["bag"]), "label_finite": finite_points(label)}
        checks["rest_closed_every_joint_on"] = ctl.state(name) == "closed" and len(ctl.enabled_joints(name)) == len(points)
        checks["rest_strips_held_2mm"] = all(e[0] < 0.002 for e in e1)
        checks["rest_label_stays_2mm"] = label_drift < 0.002
        checks["rest_finite"] = report["rest"]["bag_finite"] and report["rest"]["label_finite"]

        # 2. pull apart: ramp +F on the tops, -F on the bottoms, 0.5 N/s, until every point broke
        broke_at = {}
        f = 0.0
        for k in range(int(8 * hz / 8)):
            f = 0.5 * k * 8 / hz
            push(f, -f)
            step(8)
            for i, s in enumerate(machine.points):
                if not s.joined and i not in broke_at:
                    broke_at[i] = round(f, 4)
            if len(broke_at) == len(points):
                break
        opened_state = ctl.state(name)
        # then held: each bottom strip where it is, each top strip drawn to 12 mm over its closed place (armed)
        def closed_target(k, over=0.0):
            """Top strip k's closed pose on its bottom strip as it is now, ``over`` [m] up."""
            pt = points[k]
            pb = adapter.body_pose(pt["bodies"][0])
            want = compose(pb, (tuple(pt["rel_pose"]["p"]), tuple(pt["rel_pose"]["q"])))
            return ((want[0][0], want[0][1], want[0][2] + over), want[1])

        bottoms = {pt["bodies"][0]: adapter.body_pose(pt["bodies"][0]) for pt in points}
        prev.clear()
        for _ in range(int(1.5 * hz / 8)):
            hold({**bottoms, **{pt["bodies"][1]: closed_target(k, 0.008) for k, pt in enumerate(points)}})
            step(8)
        report["pull"] = {"applied_n_at_break": broke_at, "state": opened_state,
                          "armed": [s.armed for s in machine.points],
                          "gaps_m": [round(e[0], 5) for e in rels()],
                          "break_sources": dict(adapter.break_source)}
        checks["pull_breaks_every_point_and_opens"] = opened_state == "open" and len(broke_at) == len(points)
        checks["pull_every_point_armed"] = all(s.armed for s in machine.points)

        # 3. press back: each top strip pressed down onto its closed place over 1 s (a capped PD pinch), the
        # bottoms held; let go as it closes
        closed_t = None
        for k in range(int(3 * hz / 8)):
            over = max(0.0, 0.008 * (1.0 - k * 8 / hz))
            # a point that has clicked shut is let go (its joint holds it; a hand still pinching would fight it)
            open_ = [i for i, s in enumerate(machine.points) if not s.joined]
            hold({**{points[i]["bodies"][0]: bottoms[points[i]["bodies"][0]] for i in open_},
                  **{points[i]["bodies"][1]: closed_target(i, over) for i in open_}})
            step(8)
            if ctl.state(name) == "closed":
                closed_t = clock["t"]
                break
        hands.clear()
        step(int(hz))
        report["press"] = {"closed_at_s": closed_t, "state_after_1s": ctl.state(name),
                           "enabled": ctl.enabled_joints(name), "gaps_m": [round(e[0], 5) for e in rels()],
                           "angles_rad": [round(e[1], 4) for e in rels()],
                           "closes": [s.closes for s in machine.points], "remade_while_zipping": machine.remade}
        checks["press_recloses"] = closed_t is not None
        checks["reclosed_holds_1s"] = ctl.state(name) == "closed" and len(ctl.enabled_joints(name)) == len(points)

        # 4. the label's peel is the controller's: attachment off, then on again
        att = stick["params"]["attachments"][0]
        ctl.set_state(stick["name"], "peeled")
        off = stage.GetPrimAtPath(att).GetAttribute("omniphysics:attachmentEnabled").Get()
        step(int(0.25 * hz))
        ctl.set_state(stick["name"], "stuck")
        on = stage.GetPrimAtPath(att).GetAttribute("omniphysics:attachmentEnabled").Get()
        step(int(0.25 * hz))
        report["label"] = {"attachment_off_when_peeled": off is False, "attachment_on_when_stuck": on is True,
                           "finite_after": finite_points(label), "state": ctl.state(stick["name"])}
        checks["label_peel_switches_its_attachment"] = off is False and on is True and finite_points(label)

        report["events"] = log
        report["point_log"] = [list(e) for e in machine.log]
        sim.detach_stage()
    except Exception as exc:  # noqa: BLE001 - the report is the product
        import traceback

        report["error"] = f"{type(exc).__name__}: {exc}"
        report["traceback"] = traceback.format_exc()
    report["checks"] = checks
    report["ok"] = bool(checks) and all(checks.values()) and "error" not in report
    (out / "isaac_seal.json").write_text(json.dumps(report, indent=2, default=float))
    print(json.dumps(report, indent=2, default=float), flush=True)
    app.close()
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
