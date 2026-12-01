import os, sys, types, json
from pathlib import Path
import numpy as np
sp = Path(sys.argv[1]).resolve(); os.chdir(sp.parent); sys.modules.setdefault("scene", types.ModuleType("scene"))
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L = run_scene_file(sp); sim = L.sim; m = sim.model
blab = [str(b) for b in (m.body_label if hasattr(m, "body_label") else m.body_key)]
bi = next(i for i, b in enumerate(blab) if b.split("/")[-1] == "wooden_box") if any(b.split("/")[-1] == "wooden_box" for b in blab) else None
def rep(tag):
    st = sim.pipeline.state_0; q = st.particle_q.numpy(); out = {"tag": tag, "n": int(len(q)), "z_p1_p50_p99": np.round(np.percentile(q[:, 2], [1, 50, 99]), 4).tolist(),
        "below_tray_floor_.287": int((q[:, 2] < .287 - .003).sum())}
    if bi is not None: out["tray_z"] = round(float(st.body_q.numpy()[bi][2]), 4)
    print(json.dumps(out), flush=True)
rep("built")
for k in range(3): sim.run(60).sync(); rep(f"t={k+1}s")
