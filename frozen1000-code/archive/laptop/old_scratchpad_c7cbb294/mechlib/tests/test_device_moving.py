"""Buttons and switches on moving devices: forms, holds at rest, travels with its device, presses/flips
(and back), state reads, reset. Usage: python test_device_moving.py [cpu|cuda]"""
import json, math, sys, time
from pathlib import Path
import numpy as np

DEV = sys.argv[1] if len(sys.argv) > 1 else "cpu"
HERE = Path(__file__).resolve().parent
results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in info.items()}}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(results[name]["ok"] and info or info, default=str))


def load():
    ns = {"__name__": "scene"}
    exec(compile((HERE / "device_moving/scene.py").read_text(), "scene.py", "exec"), ns)
    return ns["scene"].build(device=DEV)


def quat_mul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz])


def hook_loop(sim, fn, steps, until=None):
    sim.pipeline.hooks.rigid_force.append(fn)
    sim.pipeline.invalidate_graph()
    try:
        for _ in range(steps):
            sim.run(1)
            if until is not None and until():
                break
    finally:
        sim.pipeline.hooks.rigid_force.remove(fn)
        sim.pipeline.invalidate_graph()


def make_hand(sim):
    import warp as wp

    @wp.kernel
    def hand(p: wp.array[float], body_q: wp.array[wp.transform], body_qd: wp.array[wp.spatial_vector],
             body_f: wp.array[wp.spatial_vector]):
        # p: [body, x,y,z, qx,qy,qz,qw, k, c, weight, kr, cr,  fbody, fx,fy,fz,tx,ty,tz,  fbody2, f2x..t2z, local(0/1)]
        b = int(p[0])
        x = wp.transform_get_translation(body_q[b])
        v = wp.spatial_top(body_qd[b])
        f = p[8] * (wp.vec3(p[1], p[2], p[3]) - x) - p[9] * v + wp.vec3(0.0, 0.0, p[10])
        q = wp.transform_get_rotation(body_q[b])
        qt = wp.quat(p[4], p[5], p[6], p[7])
        e = qt * wp.quat_inverse(q)
        s = wp.sign(e[3])
        tau = 2.0 * p[11] * wp.vec3(e[0], e[1], e[2]) * s - p[12] * wp.spatial_bottom(body_qd[b])
        wp.atomic_add(body_f, b, wp.spatial_vector(f, tau))
        for k in range(2):
            o = 13 + 7 * k
            fb = int(p[o])
            if fb >= 0:
                fv = wp.vec3(p[o + 1], p[o + 2], p[o + 3])
                tv = wp.vec3(p[o + 4], p[o + 5], p[o + 6])
                if p[27] > 0.5:  # given in the held body's frame
                    fv = wp.quat_rotate(q, fv)
                    tv = wp.quat_rotate(q, tv)
                wp.atomic_add(body_f, fb, wp.spatial_vector(fv, tv))

    return hand


def run_hand(sim, kernel, body, target, quat, steps, *, extra=(), local=True, until=None, k=400.0):
    import warp as wp
    mass = float(sim.model.body_mass.numpy()[body])
    inertia = float(np.linalg.eigvalsh(np.asarray(sim.model.body_inertia.numpy()[body], dtype=np.float64)).max())
    kr = 1000.0 * inertia  # an explicit hand: 32 rad/s, critically damped, stable at 500 Hz on any body
    vals = [body, *map(float, target), *map(float, quat), k, 2 * math.sqrt(k * mass), mass * 9.81, kr, 2 * math.sqrt(kr * inertia)]
    ex = list(extra) + [(-1, (0, 0, 0, 0, 0, 0))] * (2 - len(extra))
    for b, w in ex:
        vals += [b, *map(float, w)]
    vals += [1.0 if local else 0.0]
    p = wp.array(vals, dtype=float, device=sim.model.device)

    def fn(state, dt):
        wp.launch(kernel, 1, inputs=[p, state.body_q, state.body_qd], outputs=[state.body_f], device=sim.model.device)

    hook_loop(sim, fn, steps, until)


def main():
    t0 = time.time()
    sim = load()
    print("built in", round(time.time() - t0, 1), "s on", DEV)
    labels = list(sim.model.body_label)
    idx = {n: labels.index(n) for n in ("drill", "trigger", "dir_lever", "breaker", "breaker_toggle")}
    hz = int(sim.pipeline.control_hz)
    M = sim.mechanisms
    trig, rev, brk = M["drill_trigger"], M["drill_reverse"], M["breaker_on"]
    # 1. forms: a joint whose parent is the device, in the device's articulation
    jp = sim.model.joint_parent.numpy(); ja = sim.model.joint_articulation.numpy()
    check("forms_on_device", jp[trig.joint] == idx["drill"] and jp[rev.joint] == idx["drill"] and jp[brk.joint] == idx["breaker"]
          and ja[trig.joint] == ja[rev.joint] >= 0, trigger_parent=int(jp[trig.joint]), drill=idx["drill"],
          articulation=int(ja[trig.joint]))
    # 2. stands still at rest (3 s)
    sim.reset()
    q0 = sim.pipeline.state_0.body_q.numpy().copy()
    sim.run(3 * hz)
    q1 = sim.pipeline.state_0.body_q.numpy()
    drift = float(np.linalg.norm(q1[:, :3] - q0[:, :3], axis=1).max())
    check("rest_still", drift < 0.002 and M.states() == {"drill_trigger": "released", "drill_reverse": "off", "breaker_on": "off"}
          and abs(trig.q) < 2e-4 and abs(rev.q) < 0.02 and abs(brk.q) < 0.02,
          max_drift_mm=drift * 1e3, states=M.states(), trig_q=float(trig.q), rev_q=float(rev.q), brk_q=float(brk.q))
    hand = make_hand(sim)
    # 3. the drill lifted 15 cm and turned 90 deg about x (held by a hand): the trigger and lever travel with it
    sim.reset()
    up = np.array([0.0, 0.0, 0.2]); rx = np.array([math.sin(math.pi / 4), 0, 0, math.cos(math.pi / 4)])
    run_hand(sim, hand, idx["drill"], up, rx, 2 * hz)
    bq = sim.pipeline.state_0.body_q.numpy()
    from robosimstudio.core.mechanisms import relative_pose, pose_error
    rel_t = relative_pose(bq[idx["drill"]], bq[idx["trigger"]])
    gap_t, ang_t = pose_error(rel_t, trig.rel_pose)
    moved = float(np.linalg.norm(bq[idx["drill"], :3] - q0[idx["drill"], :3]))
    check("travels_with_device", moved > 0.15 and gap_t < 5e-4 and ang_t < 0.01 and trig.state == "released" and rev.state == "off",
          drill_moved_m=moved, trigger_offset_from_rest_mm=gap_t * 1e3, trigger_angle_rad=ang_t, states=M.states())
    # 4. squeezed in the hand (held up and turned): trigger pushed along its axis (device frame -x) against the drill
    # sweep the squeeze 0.7x -> 1.3x the press force
    pressed_at = None
    for step in range(30):
        f = (0.7 + step * 0.02) * 6.0
        run_hand(sim, hand, idx["drill"], up, rx, 5, extra=[(idx["trigger"], (-f, 0, 0, 0, 0, 0)), (idx["drill"], (f, 0, 0, 0, 0, 0))])
        if trig.state == "pressed":
            pressed_at = f
            break
    check("presses_at_press_force_on_moving_device", pressed_at is not None and abs(pressed_at / 6.0 - 1.0) < 0.1,
          pressed_at_n=pressed_at, depth_mm=float(trig.q) * 1e3, state=trig.state)
    run_hand(sim, hand, idx["drill"], up, rx, hz)  # let go of the trigger, still held up
    check("releases", trig.state == "released" and trig.presses == 1 and abs(trig.q) < 3e-4, state=trig.state,
          presses=trig.presses, depth_mm=float(trig.q) * 1e3, events=trig.events)
    # 5. direction switch flipped while held: torque about its hinge (device +y), reaction on the drill
    flipped_at = None
    for step in range(40):
        tq = (0.7 + step * 0.015) * 0.03
        run_hand(sim, hand, idx["drill"], up, rx, 5, extra=[(idx["dir_lever"], (0, 0, 0, 0, tq, 0)), (idx["drill"], (0, 0, 0, 0, -tq, 0))],
                 until=lambda: rev.state == "on")
        if rev.state == "on":
            flipped_at = tq
            break
    run_hand(sim, hand, idx["drill"], up, rx, hz)
    check("switch_flips_and_stays_on_moving_device", flipped_at is not None and abs(flipped_at / 0.03 - 1) < 0.15 and rev.state == "on"
          and abs(rev.q - 0.5) < 0.03, flipped_at_nm=flipped_at, state=rev.state, angle=float(rev.q))
    # put it down again: the drill set back on the table, it stays reversed and nothing pops
    run_hand(sim, hand, idx["drill"], (0.0, 0.0, 0.045), (0, 0, 0, 1), 2 * hz, k=200.0)
    sim.run(hz)
    check("state_survives_set_down", rev.state == "on" and trig.state == "released", states=M.states())
    # 6. the breaker carried and flipped back and forth in the hand (reka b29e3f7c)
    flips = []
    held = np.array([0.1, 0.18, 0.25])
    for k, sign in enumerate((1, -1, 1, -1)):
        run_hand(sim, hand, idx["breaker"], held, (0, 0, 0, 1), 20 + 0 * k,
                 extra=[(idx["breaker_toggle"], (0, 0, 0, 0, sign * 0.026, 0)), (idx["breaker"], (0, 0, 0, 0, -sign * 0.026, 0))],
                 until=lambda s=sign: brk.state == ("on" if s > 0 else "off"))
        run_hand(sim, hand, idx["breaker"], held, (0, 0, 0, 1), hz // 2)
        flips.append(brk.state)
    check("breaker_flips_back_and_forth_in_hand", flips == ["on", "off", "on", "off"] and brk.flips == 4, states=flips, flips=brk.flips)
    # 7. reset puts everything back
    sim.reset()
    q2 = sim.pipeline.state_0.body_q.numpy()
    back = float(np.linalg.norm(q2[:, :3] - q0[:, :3], axis=1).max())
    check("reset", back < 1e-4 and M.states() == {"drill_trigger": "released", "drill_reverse": "off", "breaker_on": "off"}
          and trig.presses == 0 and rev.flips == 0, max_offset_mm=back * 1e3, states=M.states())
    sim.run(hz)
    check("finite", bool(sim.state_is_finite()))
    print(json.dumps({"device": DEV, "all_ok": all(r["ok"] for r in results.values())}))
    (HERE / f"device_moving_{DEV}.json").write_text(json.dumps(results, indent=1, default=str))


main()
