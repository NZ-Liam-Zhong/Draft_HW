"""fixer 7e: generic MPM-scene probe for the proxy-rewind comparison. Builds a twin (the settle included), then steps
STEPS control steps with no robot input. Reports per particle body (MPM kinds only): mean / p1 / p99 z at build and end,
and per free rigid body its pose drift. Library = PYTHONPATH. usage: python mpm_cmp_probe.py twin/scene.py OUT.json"""
import os, sys, types, json, time
from pathlib import Path
import numpy as np
sp = Path(sys.argv[1]).resolve(); out_path = Path(sys.argv[2]).resolve()
os.chdir(sp.parent); sys.path.insert(0, str(sp.parent)); sys.modules.setdefault("scene", types.ModuleType("scene"))
t0 = time.time()
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L = run_scene_file(sp); sim = L.sim; pipe = sim.pipeline; m = sim.model
import robosimstudio.engines.newton.mpm as _mpm
H = sim.scene.handles
names = list(H.deformables)
mpm = {}
for n in names:
    h = H.deformables[n]
    try:
        ent = sim[n].entity
    except Exception:  # noqa: BLE001
        ent = getattr(h, "entity", None)
    is_mpm = ent is not None and any(c.__name__ == "EntityParticleBody" for c in type(ent).__mro__)
    parts = np.asarray(getattr(h, "particles", []), np.int64).reshape(-1)
    if len(parts) and is_mpm:
        mpm[n] = parts
blab = [str(b).split("/")[-1] for b in (m.body_label if hasattr(m, "body_label") else m.body_key)]
free = [i for i in range(len(blab)) if float(m.body_inv_mass.numpy()[i]) > 0]
def snap():
    st = pipe.state_0; q = st.particle_q.numpy(); bq = st.body_q.numpy()
    P = {n: {"mean_z": float(q[p, 2].mean()), "p1": float(np.percentile(q[p, 2], 1)), "p99": float(np.percentile(q[p, 2], 99)),
             "finite": bool(np.isfinite(q[p]).all()), "xy": q[p, :2].mean(0).tolist()} for n, p in mpm.items()}
    B = {blab[i]: bq[i][:3].tolist() for i in free}
    return P, B
P0, B0 = snap(); tb = time.time() - t0
N = int(os.environ.get("STEPS", "120"))
for k in range(N):
    pipe.step()
P1, B1 = snap()
res = {"scene": str(sp), "mpm_module": _mpm.__file__, "build_s": round(tb, 1), "steps": N,
       "particles": {n: {"build": P0[n], "end": P1[n], "mean_z_change_mm": round((P1[n]["mean_z"] - P0[n]["mean_z"]) * 1e3, 3)} for n in mpm},
       "free_bodies": {b: {"build": B0[b], "end": B1[b], "drift_mm": round(float(np.linalg.norm(np.subtract(B1[b], B0[b]))) * 1e3, 3)} for b in B0}}
json.dump(res, open(out_path, "w"), indent=1)
print("DONE", json.dumps({n: v["mean_z_change_mm"] for n, v in res["particles"].items()}), flush=True)
