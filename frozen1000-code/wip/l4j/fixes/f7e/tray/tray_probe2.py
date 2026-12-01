"""fixer 7e: GX011574 tray probe, stepping by hand (SETTLE=0 in the scene) and logging tray pose + grains below floor."""
import os, sys, types, json
from pathlib import Path
import numpy as np
sp = Path(sys.argv[1]).resolve(); os.chdir(sp.parent); sys.modules.setdefault("scene", types.ModuleType("scene"))
from robosimstudio_real2sim_agent.scenefile import run_scene_file
REWCOUNT = {"calls": 0, "maps": 0}
try:
    import robosimstudio.engines.newton.mpm as _m
    if hasattr(_m.SolverMPM, "_rewind_held_wrenches"):
        _orig = _m.SolverMPM._rewind_held_wrenches
        def _cnt(self, state, dt):
            REWCOUNT["calls"] += 1; REWCOUNT["maps"] = len(self._rewind_maps); REWCOUNT["held"] = len(self._held_wrenches)
            return _orig(self, state, dt)
        _m.SolverMPM._rewind_held_wrenches = _cnt
except Exception as e:
    print("rewcount hook failed", e)
L = run_scene_file(sp); sim = L.sim; m = sim.model
blab = [str(b) for b in (m.body_label if hasattr(m, "body_label") else m.body_key)]
bi = [i for i, b in enumerate(blab) if b.split("/")[-1] == "wooden_box"]
bi = bi[0] if bi else None
pipe = sim.pipeline
import robosimstudio.scene.physics.couplers as _c
_solver = getattr(pipe, "solver", None)
print("bodies", blab, "tray", bi, "couplers", _c.__file__, "rewind_proxies", getattr(_solver, "rss_staggered_rewind_proxies", None), type(_solver).__name__, flush=True)
def rep(tag):
    st = pipe.state_0; q = st.particle_q.numpy(); qd = st.particle_qd.numpy()
    out = {"tag": tag, "z_p1_p50_p99": np.round(np.percentile(q[:, 2], [1, 50, 99]), 4).tolist(),
           "below_floor": int((q[:, 2] < .287 - .003).sum()), "within_2mm_of_floor": int((np.abs(q[:, 2] - .2875) < .002).sum()),
           "z_mean": round(float(q[:, 2].mean()), 5), "vmax": round(float(np.linalg.norm(qd, axis=1).max()), 3)}
    if bi is not None:
        bq = st.body_q.numpy()[bi]; out["tray_xyz"] = np.round(bq[:3], 4).tolist()
        if st.body_qd is not None: out["tray_v"] = np.round(st.body_qd.numpy()[bi], 3).tolist()
    ap = getattr(_solver, "_rss_applied", None) or {}
    for mp, arr in ap.values():
        out["applied_f"] = np.round(arr.numpy()[np.asarray(mp.proxy_ids_global.numpy())], 3).tolist()
        out["coupling_f"] = np.round(mp.coupling_forces.numpy()[np.asarray(mp.proxy_ids_global.numpy())], 3).tolist()
    if not ap and hasattr(_solver, "_proxy_mappings"):
        for mp in _solver._proxy_mappings:
            out["coupling_f"] = np.round(mp.coupling_forces.numpy()[np.asarray(mp.proxy_ids_global.numpy())], 3).tolist()
    out["rew"] = dict(REWCOUNT)
    print(json.dumps(out), flush=True)
rep("built")
N = int(os.environ.get("STEPS", "240")); E = int(os.environ.get("EVERY", "10"))
for k in range(1, N + 1):
    pipe.step()
    if k % E == 0 or k <= 5: rep(f"f{k}")
