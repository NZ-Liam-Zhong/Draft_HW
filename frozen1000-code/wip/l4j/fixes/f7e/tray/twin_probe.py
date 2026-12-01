"""fixer 7e: build the real GX011574 twin and report the free tray + its heap (metal_pins) at build and after steps."""
import os, sys, types, json, time
from pathlib import Path
import numpy as np
sp = Path(sys.argv[1]).resolve(); os.chdir(sp.parent); sys.path.insert(0, str(sp.parent)); sys.modules.setdefault("scene", types.ModuleType("scene"))
t0 = time.time()
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L = run_scene_file(sp); sim = L.sim; m = sim.model; pipe = sim.pipeline
blab = [str(b).split("/")[-1] for b in (m.body_label if hasattr(m, "body_label") else m.body_key)]
bi = blab.index("wooden_box")
ents = {}
for name in ("metal_pins", "pins_0_1"):
    h = sim.scene.handles[name] if hasattr(sim.scene, "handles") else None
    parts = np.asarray(getattr(h, "particles", []), np.int64).reshape(-1) if h is not None else None
    ents[name] = parts
print("build_s", round(time.time() - t0, 1), "nbodies", len(blab), {k: (None if v is None else len(v)) for k, v in ents.items()}, flush=True)
def rep(tag):
    st = pipe.state_0; q = st.particle_q.numpy()
    out = {"tag": tag, "tray_xyz": np.round(st.body_q.numpy()[bi][:3], 4).tolist()}
    for k, v in ents.items():
        if v is not None and len(v):
            z = q[v, 2]; out[k] = {"z_p1_p50_p99": np.round(np.percentile(z, [1, 50, 99]), 4).tolist(),
                                   "below_floor": int((z < (.287 if k == "metal_pins" else .287) - .003).sum())}
    print(json.dumps(out), flush=True)
rep("built")
for k in range(1, int(os.environ.get("STEPS", "60")) + 1):
    pipe.step()
    if k % 20 == 0: rep(f"f{k}")
