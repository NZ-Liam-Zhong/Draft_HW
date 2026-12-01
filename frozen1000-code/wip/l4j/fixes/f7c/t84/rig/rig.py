"""t84 free-air rig: rig.py USDA CASE_GOAL_NPY OUT_JSON MODE[,MODE..]
MODE: base | nohull (shell's 6 convex hulls collisionEnabled=0) | noatt (attachment off) | reanchor (localPositionsSrc1 = the attached
nodes' goal positions in the shell frame) | nofoam (foam deactivated).  Goal: shell pose + case points as tri5's goal_used.json."""
import json, sys
import numpy as np
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
from omni.physx import get_physx_simulation_interface
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdUtils, Vt
usda, goal_npy, out, modes = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
stage = Usd.Stage.Open(usda)
shell = stage.GetPrimAtPath("/root/Objects/inner_shell_1")
case = stage.GetPrimAtPath("/root/Deformables/outer_case_1")
att = stage.GetPrimAtPath("/root/Mechanisms/case_snap/patch")
# goal (tri5 goal_used.json): shell at (0.4865, 0.165, 1.0861), identity rotation (xyzw 0,0,0,1)
shell.GetAttribute("xformOp:translate").Set(Gf.Vec3d(0.4865, 0.165, 1.086099974244833))
shell.GetAttribute("xformOp:orient").Set(Gf.Quatf(1, 0, 0, 0))
P = np.load(goal_npy).astype(float)
case.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(P.astype(np.float32)))
att.GetAttribute("omniphysics:attachmentEnabled").Set("noatt" not in modes)
vtx = np.array(att.GetAttribute("omniphysics:vtxIndicesSrc0").Get(), int)
loc = np.array(att.GetAttribute("omniphysics:localPositionsSrc1").Get(), float)
T = np.array([0.4865, 0.165, 1.086099974244833])
mis = np.linalg.norm(P[vtx] - (loc + T), axis=1)  # identity rotation: world = local + T
print("ANCHOR_MISMATCH_MM", round(float(mis.mean() * 1e3), 4), round(float(mis.max() * 1e3), 4), flush=True)
if "relax" in modes:  # case at its REST shape, rigidly fitted (Kabsch) onto the goal's attached nodes; anchors re-derived
    R0 = np.array(case.GetAttribute("omniphysics:restShapePoints").Get(), float)
    A, B = R0[vtx], P[vtx]; ca, cb = A.mean(0), B.mean(0)
    U_, S_, Vt_ = np.linalg.svd((A - ca).T @ (B - cb)); D = np.diag([1, 1, np.sign(np.linalg.det(Vt_.T @ U_.T))])
    Rot = Vt_.T @ D @ U_.T; P = (R0 - ca) @ Rot.T + cb
    print("RELAX_FIT_RMS_MM", round(float(np.sqrt(((P[vtx] - B) ** 2).sum(1).mean()) * 1e3), 4), "max node move mm",
          round(float(np.abs(P - np.load(goal_npy)).max() * 1e3), 3), flush=True)
    case.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(P.astype(np.float32)))
    modes.append("reanchor")
if "reanchor" in modes:
    att.GetAttribute("omniphysics:localPositionsSrc1").Set(Vt.Vec3fArray.FromNumpy((P[vtx] - T).astype(np.float32)))
if "nohull" in modes:
    for c in shell.GetChildren():
        if c.HasAPI(UsdPhysics.CollisionAPI) and "collision" in c.GetName():
            c.CreateAttribute("physics:collisionEnabled", Sdf.ValueTypeNames.Bool).Set(False); print("HULL_OFF", c.GetName(), flush=True)
for m_ in modes:
    if m_.startswith("sub"):  # DIAG: keep N attached nodes spread over the patch (farthest-point sampling)
        N = int(m_[3:]); L1 = np.array(att.GetAttribute("omniphysics:localPositionsSrc1").Get(), float)
        keep = [0]; d = np.linalg.norm(L1 - L1[0], axis=1)
        while len(keep) < N:
            k = int(np.argmax(d)); keep.append(k); d = np.minimum(d, np.linalg.norm(L1 - L1[k], axis=1))
        keep = np.array(sorted(keep)); vtx = vtx[keep]
        att.GetAttribute("omniphysics:vtxIndicesSrc0").Set(Vt.IntArray([int(x) for x in vtx]))
        att.GetAttribute("omniphysics:localPositionsSrc1").Set(Vt.Vec3fArray.FromNumpy(L1[keep].astype(np.float32)))
        print("SUB", N, flush=True)
for m_ in modes:
    if m_.startswith("inert"):  # DIAG: shell inertia x N (mass unchanged)
        I = shell.GetAttribute("physics:diagonalInertia").Get(); k = float(m_[5:])
        shell.GetAttribute("physics:diagonalInertia").Set(Gf.Vec3f(I[0] * k, I[1] * k, I[2] * k))
    if m_.startswith("it"):  # DIAG: shell rigid solver position iterations
        shell.CreateAttribute("physxRigidBody:solverPositionIterationCount", Sdf.ValueTypeNames.UInt).Set(int(m_[2:]))
    if m_.startswith("hz"):
        [p_ for p_ in stage.Traverse() if p_.IsA(UsdPhysics.Scene)][0].GetAttribute("physxScene:timeStepsPerSecond").Set(int(m_[2:]))
if "kin" in modes:  # DIAG: shell kinematic (cannot be moved by the attachment)
    shell.CreateAttribute("physics:kinematicEnabled", Sdf.ValueTypeNames.Bool).Set(True)
if "g0" in modes:  # DIAG: no gravity (any motion is self-generated)
    [p_ for p_ in stage.Traverse() if p_.IsA(UsdPhysics.Scene)][0].GetAttribute("physics:gravityMagnitude").Set(0.0)
for m_ in modes:
    if m_.startswith("mdv"):  # DIAG: shell maxDepenetrationVelocity (authored 0.05 m/s)
        shell.GetAttribute("physxRigidBody:maxDepenetrationVelocity").Set(float(m_[3:]))
if "fpair" in modes:  # whole-body contact filter case <-> shell (as the exporter does for bags)
    UsdPhysics.FilteredPairsAPI.Apply(case).CreateFilteredPairsRel().AddTarget(shell.GetPath())
if "comzero" in modes:  # DIAG: centre of mass at the actor origin (changes the physics slightly: 3 mm COM shift)
    shell.GetAttribute("physics:centerOfMass").Set(Gf.Vec3f(0, 0, 0))
if "paxid" in modes:  # DIAG: principal axes = actor axes
    shell.GetAttribute("physics:principalAxes").Set(Gf.Quatf(1, 0, 0, 0))
if "nofoam" in modes:
    stage.GetPrimAtPath("/root/Deformables/foam_insert_1").SetActive(False)
# case mass: density x rest tet volume
R = np.array(case.GetAttribute("omniphysics:restShapePoints").Get(), float)
tets = np.array(case.GetAttribute("omniphysics:restTetVtxIndices").Get(), int)
vol = np.abs(np.einsum("ij,ij->i", np.cross(R[tets[:, 1]] - R[tets[:, 0]], R[tets[:, 2]] - R[tets[:, 0]]), R[tets[:, 3]] - R[tets[:, 0]])) / 6
rho = 1100.0; mc = rho * vol.sum(); nm = np.zeros(len(R)); np.add.at(nm, tets.reshape(-1), np.repeat(rho * vol / 4, 4))
ms = float(shell.GetAttribute("physics:mass").Get())
scene = [p for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)][0]
hz = int(scene.GetAttribute("physxScene:timeStepsPerSecond").Get() or 60)
sim = get_physx_simulation_interface(); sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(sid)
from omni.physx import get_physx_interface
px = get_physx_interface()
dt = 1.0 / hz; t = 0.0; hist = []; Xp = None
for i in range(int(1.4 * hz) + 1):
    if i:
        sim.simulate(dt, t); sim.fetch_results(); t += dt
    if i % 10 == 0 or i < 6:
        X = np.array(case.GetAttribute("points").Get(), float)
        g = px.get_rigidbody_transformation("/root/Objects/inner_shell_1")
        sp = np.array(g["position"], float)
        row = dict(step=i, t=round(t, 4), shell=[round(float(x), 5) for x in sp], case_com=[round(float(x), 5) for x in (nm @ X) / nm.sum()],
                   stretch_mm=round(float(np.linalg.norm(X[vtx] - (sp + (np.array(att.GetAttribute("omniphysics:localPositionsSrc1").Get(), float))), axis=1).mean() * 1e3), 3))
        hist.append(row)
        if i % 50 == 0 or i < 6: print("ROW", json.dumps(row), flush=True)
# total COM path (momentum = M * dCOM/dt)
for r in hist:
    r["com"] = [round(float((ms * a + mc * b) / (ms + mc)), 5) for a, b in zip(r["shell"], r["case_com"])]
json.dump(dict(modes=modes, hz=hz, mass_shell=ms, mass_case=round(float(mc), 5), anchor_mismatch_mm=[float(mis.mean() * 1e3), float(mis.max() * 1e3)], hist=hist), open(out, "w"), indent=0)
sim.detach_stage(); app.close()
