"""crease_test.py BUNDLE_DIR GOAL_SUBDIR on|off -> one JSON line: does a carton flap opened by the goal stay or spring back?

Simulates the exporter's crease marks on the carton (CARDBOARD's yield 0.25 rad, rate 1, recovery 0 -- the twin's
material), applies the goal shape, and with "on" runs crease_runtime.apply_before_attach before PhysX parses the stage.
Reports each flap tip's opening angle about its hinge (0 = closed, as built) at t = 0 and after 1.5 s."""
import json, sys, math
from pathlib import Path
sys.path.insert(0, str(Path.home() / "rss/isaac_doab")); sys.path.insert(0, str(Path(__file__).resolve().parent))
import level1 as L1
app = L1.start_app(None)
import numpy as np
from pxr import UsdUtils, UsdGeom, Sdf
from omni.physx import get_physx_interface, get_physx_simulation_interface
import doab_eval as de
import crease as C
import crease_runtime as CR

D, G, MODE = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
bundle, twin = D / "staged/isaac", D / "staged/twin"
manifest = json.loads((bundle / "manifest.json").read_text())
goal = json.loads((D / G / "goal_open.json").read_text()); goal["_dir"] = str(D / G)
info = de.load_twin_info(twin, bundle=bundle)
stage = L1.open_stage(bundle / manifest["stage"], False)
pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
prim = stage.GetPrimAtPath("/root/Deformables/cardboard_box")
for a, v in ((C.ATTR_YIELD, 0.25), (C.ATTR_RATE, 1.0), (C.ATTR_RECOVERY, 0.0)):
    prim.CreateAttribute(a, Sdf.ValueTypeNames.Float).Set(v)
R0 = np.array(prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
L1.apply_goal(stage, manifest, goal, pre)
rep = CR.apply_before_attach(stage) if MODE == "on" else []
Mw = np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))
W0 = (np.c_[R0, np.ones(len(R0))] @ Mw)[:, :3]  # closed carton, world
ix = {k: np.array(v) for k, v in manifest["particle_sets"]["cardboard_box"].items()}
# hinge line of each flap: the wall top; tip opening angle = angle between (tip - hinge) now and as built
lo, hi = W0.min(0), W0.max(0); ztop = hi[2] - 0.0  # roof height ~ wall top
def opening(P):
    out = {}
    for k, v in ix.items():
        t0, t = W0[v].mean(0), P[v].mean(0)
        side = k.split("_")[0]
        if side in ("left", "right"):
            hx = lo[0] if side == "left" else hi[0]; piv = np.array([hx, t0[1], 0])
            a0 = np.array([t0[0] - hx, 0, 0]); a1 = np.array([t[0] - hx, 0, 0])
        else:
            hy = lo[1] if side == "front" else hi[1]; piv = np.array([t0[0], hy, 0])
            a0 = np.array([0, t0[1] - hy, 0]); a1 = np.array([0, t[1] - hy, 0])
        zt = W0[v][:, 2].mean()
        a0[2] = 0.0; a1[2] = t[2] - zt  # flap lies flat (z = roof) when closed; angle from its closed direction
        out[k] = round(math.degrees(math.atan2(np.linalg.norm(np.cross(a0, a1)), a0 @ a1)), 1)
    return out
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
sc = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
d = sc.deformable_of("cardboard_box")
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0
a_start = opening(sc.deform_points(d))
for i in range(int(1.5 * hz)):
    sim.simulate(dt, t); sim.fetch_results(); t += dt
a_end = opening(sc.deform_points(d))
print("RESULT", json.dumps({"goal": G, "mode": MODE, "open_deg_start": a_start, "open_deg_1p5s": a_end,
                            "crease": [{k: v for k, v in r.items() if k != "path"} for r in rep]}), flush=True)
app.close()
