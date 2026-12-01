"""Buttons and switches on moving devices: forms, holds at rest, travels with its device, presses/flips
(and back), state reads, reset. Usage: python test_device_moving.py [cpu|cuda]"""
import json, math, sys, time
from pathlib import Path
import numpy as np

DEV = "cuda"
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


