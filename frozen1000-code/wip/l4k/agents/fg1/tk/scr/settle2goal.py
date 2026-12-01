"""settle_start.py output (pre-goal layout settled in Isaac) -> Level 1 goal dir.
usage: settle2goal.py <settle_out_dir> <out_goal_dir> <body,body,...> <film,film,...>
poses: other_moved_bodies (world, wxyz) -> goal poses (work-surface frame = world - surface_frame, xyzw); films: npy (world)."""
import sys, json, shutil
from pathlib import Path
S, O = Path(sys.argv[1]), Path(sys.argv[2]); bodies = sys.argv[3].split(','); films = sys.argv[4].split(',')
O.mkdir(parents=True, exist_ok=True)
res = json.loads((S / 'settle_result.json').read_text()); sf = res.get('surface_frame') or [0, 0, 0]
spf = S / 'start_poses.json'
if not spf.exists():
    spf = S / 'start_poses_GATE_FAILED.json'
sp = json.loads(spf.read_text())['other_moved_bodies']
byn = {k.rstrip('/').split('/')[-1]: v for k, v in sp.items()}
g = {"poses": {}, "joints": {}, "mechanisms": {}, "deformable_points": {}}
for b in bodies:
    v = byn[b]; w, x, y, z = v['quat']
    g["poses"][b] = [round(v['pos'][i] - sf[i], 6) for i in range(3)] + [x, y, z, w]
for f in films:
    shutil.copy(S / f'{f}_points.npy', O / f'{f}_points.npy')
    import numpy as np
    n = len(np.load(O / f'{f}_points.npy'))
    g["deformable_points"][f] = {"file": f'{f}_points.npy', "frame": "world", "n": n,
                                 "source": "fg1 fc14layout.py layout (pockets from their flat rest shape, lens around each craft, flap folded) settled in Isaac by settle_start.py --pre-goal"}
g["_fg1"] = {"settle_dir": str(S), "gate": res.get("gate"), "pre_goal": res.get("pre_goal"), "surface_frame": sf, "poses_file": spf.name}
(O / 'goal.json').write_text(json.dumps(g, indent=1)); print('wrote', O / 'goal.json', 'gate', json.dumps(res.get('gate'))[:300])
