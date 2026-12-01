"""Test goals for a rice-into-pan scene: k grains (the heap's top layer) as a lattice in a disc at (cx, cy) on the
container floor; the rest stay as exported. usage: gen_goal.py bundle twin container frac out_dir name cx cy [radius]"""
import os, sys, json
os.environ.setdefault("PXR_WORK_THREAD_LIMIT", "1")
sys.path.insert(0, os.path.expanduser("~/rss/grainl1/tk"))
from pathlib import Path
import numpy as np
from pxr import Usd
import doab_eval as de, newton_level1 as nl
b, t, cont, frac, od, name = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], float(sys.argv[4]), Path(sys.argv[5]), sys.argv[6]
cx, cy = float(sys.argv[7]), float(sys.argv[8]); R = float(sys.argv[9]) if len(sys.argv) > 9 else 0.045
m = json.loads((b / "manifest.json").read_text()); info = de.load_twin_info(t, bundle=b)
st = Usd.Stage.Open(str(b / m["stage"])); sc = de.Scene(b, t, st, twin_info=info, physx=None, manifest=m)
nl._granular_adapter(sc, st)
heap = os.environ.get("HEAP") or sorted(sc.granular)[0]
P = sc.deform_points(heap); n = len(P)
# packing spacing of the export: median nearest-neighbour distance on a sample
rng = np.random.default_rng(0); s = P[rng.choice(n, 400, replace=False)]
d = np.sqrt(((s[:, None] - P[None]) ** 2).sum(-1)); d[d == 0] = 9; h = float(np.median(d.min(1)))
# container floor under (cx, cy): highest collision point of the container within 1.5 cm of it (else its aabb min)
C = sc.points(cont, full=True) if cont != "-" else np.zeros((0, 3))
near = C[np.hypot(C[:, 0] - cx, C[:, 1] - cy) < 0.015] if len(C) else C
floor = float(near[:, 2].max()) if len(near) else (float(sys.argv[10]) if len(sys.argv) > 10 else float(sc.surface[2]))
k = int(round(frac * n)); top = np.argsort(-P[:, 2])[:k]
g = np.arange(-R, R + 1e-9, h); lat = []
z = floor + h * 0.75
while len(lat) < k:
    for x in g:
        for y in g:
            if x * x + y * y <= R * R:
                lat.append((cx + x, cy + y, z))
    z += h
W = P.copy(); W[top] = np.asarray(lat[:k])
od.mkdir(parents=True, exist_ok=True); np.save(od / f"{name}.npy", W.astype(np.float32))
goal = {"poses": json.loads(os.environ.get("POSES", "{}")), "joints": {}, "mechanisms": {}, "grain_points": {heap: {"file": f"{name}.npy", "frame": "world", "source": f"gen_goal {frac} at ({cx},{cy}) r{R} floor {floor:.4f}"}}}
(od / f"{name}.json").write_text(json.dumps(goal, indent=1))
print(json.dumps({"heap": heap, "n": n, "k": k, "spacing": round(h, 5), "floor": round(floor, 5), "top_z": round(z, 4), "n_near": len(near)}))
