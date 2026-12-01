"""crease_probe.py BUNDLE_DIR MODE: does PhysX honour explicit restAdjTriPairs/restBendAngles, which sign, and live?
MODE: base | same+ | same- | pre+ | pre- | live+ | live-   (+/- = sign convention of the dihedral)
same: explicit angles = the rest shape's own dihedrals (should equal restShapeDefault = base if the sign is right)
pre:  plastic update from the goal shape vs rest (yield 0.25 rad, rate 1) authored BEFORE attach
live: the same, authored after 2 steps of simulation (live USD edit)"""
import json, sys, math
from pathlib import Path
sys.path.insert(0, str(Path.home() / "rss/isaac_doab"))
import level1 as L1
app = L1.start_app(None)
import numpy as np
from pxr import UsdUtils, Sdf, Vt, Gf
from omni.physx import get_physx_interface, get_physx_simulation_interface
import doab_eval as de

D = Path(sys.argv[1]); MODE = sys.argv[2]; SIGN = -1.0 if MODE.endswith("-") else 1.0
bundle = D / "staged/isaac"; twin = D / "staged/twin"
manifest = json.loads((bundle / "manifest.json").read_text()); goal = json.loads((D / "goal_open/goal_open.json").read_text()); goal["_dir"] = str(D / "goal_open")
info = de.load_twin_info(twin, bundle=bundle)
stage = L1.open_stage(bundle / manifest["stage"], False)
pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
L1.apply_goal(stage, manifest, goal, pre)
prim = stage.GetPrimAtPath("/root/Deformables/cardboard_box")
R = np.array(prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
T = np.array(prim.GetAttribute("omniphysics:restTriVtxIndices").Get(), int)


def hinges(T):
    """interior edges -> (t1, t2, a, b, c, d): edge a->b as wound in t1, c opposite in t1, d opposite in t2"""
    first = {}; out = []
    for ti, (x, y, z) in enumerate(T):
        for a, b, c in ((x, y, z), (y, z, x), (z, x, y)):
            k = (min(a, b), max(a, b))
            if k in first:
                t1, a1, b1, c1 = first.pop(k); out.append((t1, ti, a1, b1, c1, c))
            else:
                first[k] = (ti, a, b, c)
    return np.array(out, int)


def dihedral(P, H):
    a, b, c, d = (P[H[:, i]] for i in (2, 3, 4, 5))
    e = b - a; e /= np.linalg.norm(e, axis=1, keepdims=True)
    n1 = np.cross(b - a, c - a); n2 = np.cross(d - a, b - a)
    n1 /= np.linalg.norm(n1, axis=1, keepdims=True) + 1e-30; n2 /= np.linalg.norm(n2, axis=1, keepdims=True) + 1e-30
    return np.arctan2((np.cross(n1, n2) * e).sum(1), (n1 * n2).sum(1))


H = hinges(T)
rest_ang = dihedral(R, H)
print("hinges", len(H), "rest |angle| max deg", round(math.degrees(np.abs(rest_ang).max()), 1), "n>10deg", int((np.abs(rest_ang) > 0.17).sum()))


def author(new_rest):
    prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("flatDefault")
    prim.CreateAttribute("omniphysics:restAdjTriPairs", Sdf.ValueTypeNames.Int2Array).Set(Vt.Vec2iArray([Gf.Vec2i(int(p), int(q)) for p, q in H[:, :2]]))
    prim.CreateAttribute("omniphysics:restBendAngles", Sdf.ValueTypeNames.FloatArray).Set(Vt.FloatArray([float(x) for x in np.degrees(SIGN * new_rest)]))


def plastic(P, rest, y=0.25):
    ang = dihedral(P, H); ex = ang - rest; ex = (ex + np.pi) % (2 * np.pi) - np.pi
    m = np.abs(ex) > y
    out = rest.copy(); out[m] = rest[m] + (ex[m] - np.sign(ex[m]) * y)
    print("plastic: hinges past yield", int(m.sum()), "max excess deg", round(math.degrees(np.abs(ex).max()), 1))
    return out


Pg = np.array(prim.GetAttribute("points").Get(), float)
from pxr import UsdGeom
Mw = np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0))  # row-vector convention: w = [p,1] @ Mw


def set_rs(P_local):
    prim.GetAttribute("omniphysics:restShapePoints").Set(Vt.Vec3fArray.FromNumpy(np.asarray(P_local, np.float32)))


if MODE == "preRS":
    set_rs(Pg)
elif MODE == "preFlat":
    prim.CreateAttribute("omniphysics:restBendAnglesDefault", Sdf.ValueTypeNames.Token).Set("flatDefault")
elif MODE.startswith("same"):
    author(rest_ang)
elif MODE.startswith("pre"):
    author(plastic(Pg, rest_ang))
physx, sim = get_physx_interface(), get_physx_simulation_interface()
sim.attach_stage(UsdUtils.StageCache.Get().Insert(stage).ToLongInt())
sc = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
d = sc.deformable_of("cardboard_box"); ix = {k: np.array(v) for k, v in manifest["particle_sets"]["cardboard_box"].items()}
hz = float(manifest.get("physics_hz") or 120); dt = 1 / hz; t = 0.0
for i in range(int(1.5 * hz) + 1):
    if i:
        sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i == 2 and MODE.startswith("live") and MODE != "liveRS":
        author(plastic(Pg, rest_ang))
    if i == 2 and MODE == "liveD":
        set_rs(Pg); print("liveD: rest set", flush=True)
    if i == 30 and MODE == "liveD":
        prim.SetActive(False); prim.SetActive(True); print("liveD: toggled at 30", flush=True)
    if i == 2 and MODE == "liveD2":
        set_rs(Pg); prim.SetActive(False); print("liveD2: rest set, deactivated", flush=True)
    if i == 3 and MODE == "liveD2":
        prim.SetActive(True); print("liveD2: activated", flush=True)
    if i == 2 and MODE == "liveR":
        set_rs(Pg); sid = UsdUtils.StageCache.Get().GetId(stage).ToLongInt()
        sim.detach_stage(); sim.attach_stage(sid); print("liveR: reattached", flush=True)
    if i == 2 and MODE == "liveT":
        set_rs(Pg); prim.SetActive(False); prim.SetActive(True)
        prim = stage.GetPrimAtPath("/root/Deformables/cardboard_box")
        prim.GetAttribute("omniphysics:restBendAnglesDefault").Set("flatDefault"); prim.GetAttribute("omniphysics:restBendAnglesDefault").Set("restShapeDefault")
        print("liveT", flush=True)
    if i == 2 and MODE in ("liveG", "liveP"):
        Pl = Pg if MODE == "liveG" else np.array(prim.GetAttribute("points").Get(), float)
        print(MODE, "rest max move from goal mm", round(float(np.abs(Pl - Pg).max()) * 1000, 2), flush=True)
        set_rs(Pl); prim.SetActive(False); prim.SetActive(True)
    if i == 2 and MODE == "toggle":
        prim.SetActive(False); prim.SetActive(True); print("toggle only", flush=True)
    if i == 2 and MODE in ("liveRS", "liveRS2", "liveRS3"):
        Pw = sc.deform_points(d); Pl = (np.c_[Pw, np.ones(len(Pw))] @ np.linalg.inv(Mw))[:, :3]
        print("liveRS: setting rest shape to current; max move from goal mm", round(float(np.abs(Pl - Pg).max()) * 1000, 2))
        set_rs(Pl)
        if MODE == "liveRS2":
            prim.SetActive(False); prim.SetActive(True)
            print("liveRS2: toggled active; still valid", prim.IsValid(), flush=True)
        if MODE == "liveRS3":
            body = stage.GetPrimAtPath("/root/Deformables/cardboard_box")
            from pxr import Sdf as _S
            # re-apply the sim API (a schema change resyncs the prim in place)
            prim.RemoveAppliedSchema("OmniPhysicsSurfaceDeformableSimAPI"); prim.AddAppliedSchema("OmniPhysicsSurfaceDeformableSimAPI")
            print("liveRS3: schema re-applied", flush=True)
    if i in (0, 1, 2, 3, 5, 10, 20, 40, 80, 120, 180) or i == int(1.5 * hz):
        sc.on_step(t) if i else None
        prim = stage.GetPrimAtPath("/root/Deformables/cardboard_box")
        P = sc.deform_points(d)
        P0 = P.copy() if i == 0 else P0
        print("  maxdisp_mm", round(float(np.linalg.norm(P - P0, axis=1).max()) * 1000, 2), "z_min", round(float(P[:, 2].min()), 4), flush=True)
        print("T", round(t, 3), {k: np.round(P[v].mean(0), 3).tolist() for k, v in ix.items()}, flush=True)
app.close()
