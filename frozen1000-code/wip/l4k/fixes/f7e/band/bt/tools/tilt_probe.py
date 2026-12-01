"""f7e band pre-strain test: load an exported scene.usda, settle flat, then ramp the gravity tilt toward -y (the band's
axis) and record, per card, the tilt at which it slides out relative to the band (> SLIP mm), and when the band itself
slides on the table.  usage: isaac python tilt_probe.py SCENE OUT_JSON [--settle 1] [--rate 10] [--max 60] [--slip 5]"""
import argparse, json, time
ap = argparse.ArgumentParser()
ap.add_argument("scene"); ap.add_argument("out")
ap.add_argument("--settle", type=float, default=1.0); ap.add_argument("--rate", type=float, default=10.0)
ap.add_argument("--max", type=float, default=60.0); ap.add_argument("--slip", type=float, default=5.0)
ap.add_argument("--pull", default="", help="pull-out mode: card name; force ramps along -y at its centre, gravity flat")
ap.add_argument("--pull2", default="", help="second card pulled with the same force along +y (balanced pull)")
ap.add_argument("--unfilter", action="store_true", help="diagnostic: drop band-card filtered pairs")
ap.add_argument("--frate", type=float, default=0.2, help="N/s")
ap.add_argument("--fmax", type=float, default=2.0)
ap.add_argument("--hold", type=float, default=1.0)
ap.add_argument("--table-mu", type=float, default=0.0, help="test fixture: friction of the table material (mat bound to work_surface)")
args = ap.parse_args()
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
from pxr import Usd, UsdGeom, UsdUtils, Gf
from omni.physx import get_physx_simulation_interface
stage = Usd.Stage.Open(args.scene)
cards = sorted([p for p in stage.Traverse() if p.GetTypeName() == "Xform" and p.GetName().startswith("card_")
                and p.HasAPI(__import__("pxr").UsdPhysics.RigidBodyAPI)], key=lambda p: p.GetName())
band = [p for p in stage.Traverse() if "/Rods/bundle_band/" in str(p.GetPath()) and p.GetName().startswith("seg_")
        and p.HasAPI(__import__("pxr").UsdPhysics.RigidBodyAPI)]
ps = stage.GetPrimAtPath("/root/PhysicsScene")
if args.unfilter:
    from pxr import UsdPhysics
    nrm = 0
    for p in band:
        r = p.GetRelationship("physics:filteredPairs")
        if r:
            tg = r.GetTargets(); keep = [x for x in tg if not x.name.startswith("card_")]; nrm += len(tg) - len(keep); r.SetTargets(keep)
    print("UNFILTERED", nrm, flush=True)
if args.table_mu:
    from pxr import UsdPhysics
    ws = stage.GetPrimAtPath("/root/Static/work_surface") if stage.GetPrimAtPath("/root/Static/work_surface") else [p for p in stage.Traverse() if p.GetName() == "work_surface"][0]
    m = stage.GetPrimAtPath(ws.GetRelationship("material:binding:physics").GetTargets()[0])
    m.GetAttribute("physics:staticFriction").Set(args.table_mu); m.GetAttribute("physics:dynamicFriction").Set(args.table_mu)
    print("TABLE_MU", m.GetPath(), args.table_mu, flush=True)
from pxr import PhysxSchema
for p in cards + band:  # probe instrument: a gravity change does not wake sleeping bodies -> disable sleeping
    PhysxSchema.PhysxRigidBodyAPI.Apply(p).CreateSleepThresholdAttr().Set(0.0)
hz = float(ps.GetAttribute("physxScene:timeStepsPerSecond").Get() or 60.0)
def pos(prims):
    xc = UsdGeom.XformCache(Usd.TimeCode.Default())
    return np.array([list(xc.GetLocalToWorldTransform(p).ExtractTranslation()) for p in prims])
def tilt(deg):
    a = np.radians(deg); ps.GetAttribute("physics:gravityDirection").Set(Gf.Vec3f(0.0, float(-np.sin(a)), float(-np.cos(a))))
tilt(0.0)
from omni.physx import get_physx_interface
px = get_physx_interface()
sim = get_physx_simulation_interface(); cache = UsdUtils.StageCache.Get()
_sid = cache.Insert(stage).ToLongInt(); sim.attach_stage(_sid)
import carb
from pxr import PhysicsSchemaTools
dt, t = 1.0 / hz, 0.0
T = args.settle + (args.fmax / args.frate if args.pull else args.max / args.rate) + args.hold
F = 0.0; pk = [c.GetName() for c in cards].index(args.pull) if args.pull else -1; pull_slip_N = None; pk2 = [c.GetName() for c in cards].index(args.pull2) if args.pull2 else -1; sep_N = None
n = int(round(T * hz)); every = max(1, int(round(0.05 * hz)))
ref_c = ref_b = None; slip = {}; band_slip = None; rows = []; deg = 0.0; t0 = time.time()
for i in range(n + 1):
    if i:
        if args.pull:
            F = min(args.fmax, max(0.0, (t - args.settle) * args.frate)); deg = 0.0
            if F > 0:
                c = pos([cards[pk]])[0]
                sim.apply_force_at_pos(_sid, PhysicsSchemaTools.sdfPathToInt(cards[pk].GetPath()), carb.Float3(0.0, -F, 0.0), carb.Float3(*map(float, c)), "Force")
                if args.pull2:
                    c2 = pos([cards[pk2]])[0]
                    sim.apply_force_at_pos(_sid, PhysicsSchemaTools.sdfPathToInt(cards[pk2].GetPath()), carb.Float3(0.0, F, 0.0), carb.Float3(*map(float, c2)), "Force")
        else:
            deg = min(args.max, max(0.0, (t - args.settle) * args.rate)); tilt(deg)
        sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i % every and i != n: continue
    C, B = pos(cards), pos(band); bc = B.mean(0)
    if t >= args.settle and ref_c is None: ref_c, ref_b = C.copy(), bc.copy()
    if ref_c is None: continue
    rel = np.linalg.norm((C - ref_c) - (bc - ref_b), axis=1) * 1e3; bm = float(np.linalg.norm(bc - ref_b) * 1e3)
    if not np.all(np.isfinite(C)): rows.append({"t": t, "nonfinite": True}); break
    for k, r in enumerate(rel):
        if r > args.slip and cards[k].GetName() not in slip: slip[cards[k].GetName()] = round(deg, 1)
    if band_slip is None and bm > args.slip: band_slip = round(F if args.pull else deg, 3)
    if args.pull2:
        sep = float(abs(((C[pk] - ref_c[pk]) - (C[pk2] - ref_c[pk2]))[1]) * 1e3)
        if sep_N is None and sep > args.slip: sep_N = round(F, 4)
    if args.pull and pull_slip_N is None and rel[pk] > args.slip: pull_slip_N = round(F, 4)
    rows.append({"t": round(t, 3), "deg": round(deg, 1), "F": round(F, 4), "pulled_rel_mm": round(float(rel[pk]), 2) if args.pull else None, "band_mm": round(bm, 2), "max_card_rel_mm": round(float(rel.max()), 2)})
res = {"scene": args.scene, "pull": args.pull, "pull_slip_N": pull_slip_N, "pull2": args.pull2, "separate_N": sep_N, "card_weight_N": None, "hz": hz, "n_cards": len(cards), "n_band_segs": len(band), "card_slip_deg": slip,
       "first_card_slip_deg": min(slip.values()) if slip else None, "n_cards_slipped": len(slip),
       "band_slip_on_table_deg": band_slip, "final": rows[-1] if rows else None, "rows": rows, "wall_s": round(time.time() - t0, 1)}
json.dump(res, open(args.out, "w"), indent=1)
print("RESULT", json.dumps({k: v for k, v in res.items() if k != "rows"}), flush=True)
app.close()
