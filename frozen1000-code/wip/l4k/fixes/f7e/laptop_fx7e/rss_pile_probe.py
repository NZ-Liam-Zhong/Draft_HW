"""fixer 7e: does 898c69ae's packet pile rest in RoboSimStudio itself? Build the twin, step N control steps, report each
packet's centroid drop / slide / tilt and speed (same measures as soft_stack_probe.py for Isaac)."""
import os, sys, types, json, time
from pathlib import Path
import numpy as np
sp = Path(sys.argv[1]).resolve(); os.chdir(sp.parent); sys.path.insert(0, str(sp.parent)); sys.modules.setdefault("scene", types.ModuleType("scene"))
from robosimstudio_real2sim_agent.scenefile import run_scene_file
t0 = time.time()
L = run_scene_file(sp); sim = L.sim; pipe = sim.pipeline
H = sim.scene.handles
names = [n for n in ["packaged_pile"] + [f"packaged_{k:02}" for k in range(1, 20)]]
parts = {n: np.asarray(H.deformables[n].particles, np.int64).reshape(-1) for n in names}
def tilt(P, P0):
    a, b = P0 - P0.mean(0), P - P.mean(0)
    U, _, Vt = np.linalg.svd(b.T @ a)
    R = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]) @ Vt
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))
q0 = pipe.state_0.particle_q.numpy().copy()
hz = 1.0 / float(getattr(pipe, "frame_dt", None) or getattr(sim, "dt", 1 / 60))
print("build_s", round(time.time() - t0, 1), "control_hz", hz, flush=True)
prev, tp, rows = {n: q0[parts[n]].mean(0) for n in names}, 0.0, []
N = int(os.environ.get("STEPS", "180")); E = int(os.environ.get("EVERY", "15"))
for k in range(1, N + 1):
    pipe.step()
    if k % E == 0:
        t = k / hz; q = pipe.state_0.particle_q.numpy(); B = {}
        for n in names:
            P, P0 = q[parts[n]], q0[parts[n]]; c = P.mean(0)
            B[n] = {"dz_mm": round((c[2] - P0.mean(0)[2]) * 1e3, 2), "dxy_mm": round(float(np.linalg.norm(c[:2] - P0.mean(0)[:2])) * 1e3, 2),
                    "tilt_deg": round(tilt(P, P0), 2), "v_mps": round(float(np.linalg.norm(c - prev[n]) / (t - tp)), 4)}
            prev[n] = c
        tp = t; rows.append({"t": round(t, 3), "bodies": B})
        print(f"t={t:.2f} max_drop_mm={min(b['dz_mm'] for b in B.values()):.2f} max_dxy={max(b['dxy_mm'] for b in B.values()):.2f} "
              f"max_tilt={max(b['tilt_deg'] for b in B.values()):.2f} max_v={max(b['v_mps'] for b in B.values()):.4f}", flush=True)
json.dump(rows, open(os.environ.get("OUT", "/tmp/rss_pile.json"), "w"), indent=1)
