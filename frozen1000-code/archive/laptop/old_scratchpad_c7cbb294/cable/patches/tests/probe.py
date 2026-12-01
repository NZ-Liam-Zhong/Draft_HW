"""probe.py <twin> [steps=300] [block=20]: build headless, print islands/channels, step, report rod + rigid motion.
Rod bodies = labels containing _edge_body_ (Newton capsule chains). Writes OUT/<scene>/probe.json."""
import json, os, sys, time, types
from pathlib import Path
import numpy as np
twin = Path(sys.argv[1]).resolve()
opts = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
TAG = opts.get("tag", "x"); STEPS = int(opts.get("steps", 300)); BLOCK = int(opts.get("block", 20))
OUT = Path(os.environ.get("OUT", "/home/rss/rss/dev/cable/out")) / twin.parent.name; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(twin)); os.chdir(twin)
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_roots = _paths._candidate_roots; _paths._candidate_roots = lambda: [twin, *_roots()]
(twin / "run").mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
t0 = time.time(); sim = run_scene_file(twin / "scene.py").sim; print("built in", round(time.time() - t0, 1), "s", flush=True)
prog = sim.pipeline.program if hasattr(sim.pipeline, "program") else None
for attr in ("physics", "program"):
    prog = prog or getattr(sim, attr, None)
try:
    print(prog.summary())
except Exception as e:
    print("no summary", e)
labels = [str(l) for l in sim.model.body_label]
jl = [str(l) for l in sim.model.joint_label]
jp = sim.model.joint_parent.numpy(); jc = sim.model.joint_child.numpy(); jt = sim.model.joint_type.numpy()
rod = np.array(["_edge_body_" in l for l in labels])
# cross-entity joints touching rod bodies whose other end is not a rod body (the rod-end attachments)
att = [(jl[j], labels[jp[j]] if jp[j] >= 0 else "world", labels[jc[j]], int(jt[j])) for j in range(len(jl))
       if jp[j] >= 0 and (rod[jc[j]] != rod[jp[j]])]
print("rod bodies", int(rod.sum()), "rod-end attachments", att[:20], flush=True)
q0 = sim.pipeline.state_0.body_q.numpy()[:, :3].copy()
rows = []; prev = q0.copy()
for k in range(0, STEPS, BLOCK):
    sim.run(BLOCK).sync()
    q = sim.pipeline.state_0.body_q.numpy()[:, :3]
    fin = np.isfinite(q).all(axis=1)
    d0 = np.linalg.norm(np.nan_to_num(q - q0, nan=1e9), axis=1); dv = np.linalg.norm(np.nan_to_num(q - prev, nan=1e9), axis=1)
    def worst(mask, d):
        if not mask.any(): return None
        i = np.flatnonzero(mask)[np.argmax(d[mask])]; return [labels[i], round(float(d[i]), 5)]
    r = {"step": k + BLOCK, "nonfinite": [labels[i] for i in np.flatnonzero(~fin)][:5],
         "rod_from_start": worst(rod, d0), "rigid_from_start": worst(~rod, d0), "rigid_block": worst(~rod, dv), "rod_block": worst(rod, dv)}
    rows.append(r); print(json.dumps(r), flush=True); prev = q.copy()
json.dump({"attachments": att, "rows": rows}, open(OUT / f"probe_{TAG}.json", "w"), indent=1)
print("PROBE_DONE")
