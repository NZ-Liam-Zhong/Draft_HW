"""Clamped-strip cantilever (ASTM D1388) in Newton VBD, the solver RoboSimStudio runs cloth with:
how much plate bending stiffness B [N m] does a membrane's edge_ke give at a given mesh size?"""
import json, sys
import numpy as np
import warp as wp
import newton
from robosimstudio_materials.cloth import droop_curve

def run(edge_ke, cell, tri_ke=2.0e4, areal=0.75, overhang=0.20, clamp=0.03, width=0.06, dt=1/960, steps=4800):
    b = newton.ModelBuilder(up_axis=newton.Axis.Z, gravity=(0.0, 0.0, -9.81))
    nx, ny = int(round((overhang + clamp) / cell)), max(2, int(round(width / cell)))
    m = areal * cell * cell
    b.add_cloth_grid(pos=wp.vec3(0, 0, 1.0), rot=wp.quat_identity(), vel=wp.vec3(0, 0, 0), dim_x=nx, dim_y=ny,
                     cell_x=cell, cell_y=cell, mass=m, tri_ke=tri_ke, tri_ka=tri_ke, tri_kd=0.025,
                     edge_ke=edge_ke, edge_kd=0.01, particle_radius=0.002)
    q = np.array(b.particle_q)
    for i in range(len(q)):
        if q[i][0] <= clamp + 1e-9:
            b.particle_mass[i] = 0.0
    b.color()
    model = b.finalize(device="cpu")
    solver = newton.solvers.SolverVBD(model, iterations=20)
    s0, s1 = model.state(), model.state()
    ctrl = model.control()
    rest = model.particle_q.numpy().copy()
    prev = rest.copy()
    for k in range(steps):
        solver.step(s0, s1, ctrl, None, dt)
        s0, s1 = s1, s0
        # viscous damping ~10/s (PhysX's settlingDamping default is 10): converge to the static droop
        s0.particle_qd.assign(s0.particle_qd.numpy() * (1.0 - 10.0 * dt))
        if k % 300 == 299:
            cur = s0.particle_q.numpy()
            if np.abs(cur - prev).max() < 2e-5:
                break
            prev = cur.copy()
    x = s0.particle_q.numpy()
    L = rest[:, 0].max() - clamp
    tip = np.flatnonzero(rest[:, 0] >= rest[:, 0].max() - 1e-9)
    tipmid = tip[np.argsort(x[tip][:, 1])[len(tip) // 2]]
    droop = float(1.0 - x[tipmid][2])
    beta_t, droop_t = droop_curve()
    ratio = float(droop / L); L = float(L)
    beta = float(np.interp(ratio, droop_t, beta_t))
    B = float(areal * 9.81 * L ** 3 / beta) if beta > 0 else float("inf")
    return {"edge_ke": edge_ke, "cell_m": cell, "overhang_m": round(float(L), 4), "droop_m": round(droop, 5),
            "droop_ratio": round(ratio, 4), "B_Nm": B, "B_over_edge_ke_m": B / edge_ke, "steps": k + 1}

if __name__ == "__main__":
    out = []
    for edge_ke in (2.0, 0.12, 0.02):
        for cell in (0.0146, 0.0049):
            r = run(edge_ke, cell, areal=0.75 if edge_ke >= 1 else 0.24, tri_ke=2e4 if edge_ke >= 1 else 8000)
            print(json.dumps(r), flush=True)
            out.append(r)
    json.dump(out, open(sys.argv[1] if len(sys.argv) > 1 else "rss_cantilever.json", "w"), indent=1)
