"""f7c thin DIAG: simulate a bundle T s in Isaac, then report film nodes inside rigid box colliders (start and end) and rigid drift.
usage: settle_pen.py BUNDLE OUT.json film_glob box_glob [T_s]"""
import sys, json, fnmatch
from pathlib import Path
bundle, out, fg, bg = sys.argv[1:5]; T = float(sys.argv[5]) if len(sys.argv) > 5 else 1.5
from isaacsim import SimulationApp
app = SimulationApp({"headless": True})
import numpy as np
from pxr import Usd, UsdGeom, UsdUtils
from omni.physx import get_physx_simulation_interface
import omni.physics.tensors as tensors, carb
carb.settings.get_settings().set_bool("/physics/suppressReadback", True)
man = json.loads((Path(bundle) / "manifest.json").read_text()); hz = float(man["physics_hz"])
stage = Usd.Stage.Open(str(Path(bundle) / man["stage"]))
boxes, films = [], []
for p in stage.Traverse():
    sch = [str(s) for s in p.GetAppliedSchemas()]
    if p.IsA(UsdGeom.Cube) and fnmatch.fnmatch(p.GetName(), bg) and "PhysicsCollisionAPI" in sch:
        body = p.GetParent(); M = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0)); Mb = np.array(UsdGeom.Xformable(body).ComputeLocalToWorldTransform(0))
        boxes.append(dict(name=p.GetName(), body=str(body.GetPath()), local=M @ np.linalg.inv(Mb), h=float(UsdGeom.Cube(p).GetSizeAttr().Get()) / 2))
    if str(p.GetPath()).startswith("/root/Deformables/") and p.IsA(UsdGeom.Mesh) and fnmatch.fnmatch(p.GetName(), fg) and "PhysicsCollisionAPI" in sch:
        films.append(str(p.GetPath()))
def pen(Pw, Mbw, b):
    M = b["local"] @ Mbw; S = np.linalg.norm(M[:3, :3], axis=1); R = M[:3, :3] / S[:, None]; he = S * b["h"]
    L = (Pw - M[3, :3]) @ R.T; d = he - np.abs(L); ins = np.all(d > 0, axis=1)
    return int(ins.sum()), float(d[ins].min(1).max()) if ins.any() else 0.0
def quat_mat(pq):  # tensors pose: x y z qx qy qz qw -> row-vector 4x4
    x, y, z, qx, qy, qz, qw = pq
    R = np.array([[1-2*(qy*qy+qz*qz), 2*(qx*qy-qz*qw), 2*(qx*qz+qy*qw)], [2*(qx*qy+qz*qw), 1-2*(qx*qx+qz*qz), 2*(qy*qz-qx*qw)], [2*(qx*qz-qy*qw), 2*(qy*qz+qx*qw), 1-2*(qx*qx+qy*qy)]])
    M = np.eye(4); M[:3, :3] = R.T; M[3, :3] = [x, y, z]; return M
sim = get_physx_simulation_interface()
sid = UsdUtils.StageCache.Get().Insert(stage).ToLongInt(); sim.attach_stage(sid)
sim.simulate(1e-6, 0.0); sim.fetch_results()
sv = tensors.create_simulation_view("warp", stage_id=sid)
dvs = {f: sv.create_surface_deformable_body_view(f) for f in films}
rv = sv.create_rigid_body_view([b["body"] for b in boxes])
def snap():
    poses = rv.get_transforms().numpy(); Ms = [quat_mat(poses[i]) for i in range(len(boxes))]
    res = {}
    for f, dv in dvs.items():
        X = dv.get_simulation_nodal_positions().numpy()[0].astype(float)
        for i, b in enumerate(boxes):
            n, d = pen(X, Ms[i], b)
            if n: res[f"{f.split('/')[-1]}|{b['name']}"] = [n, round(1000 * d, 2)]
    return res, np.asarray(poses)[:, :3].copy()
r0, p0 = snap()
n = int(round(T * hz)); trace = []
for k in range(n):
    sim.simulate(1.0 / hz, k / hz); sim.fetch_results()
    if (k + 1) % int(hz * 0.5) == 0:
        rk, pk = snap(); trace.append(dict(t=round((k + 1) / hz, 2), n_in=sum(v[0] for v in rk.values()), max_mm=max([v[1] for v in rk.values()] or [0]),
                                           drift_mm={b["name"]: round(1000 * float(np.linalg.norm(pk[i] - p0[i])), 1) for i, b in enumerate(boxes)}))
        print("T", trace[-1], flush=True)
r1, p1 = snap()
json.dump(dict(bundle=bundle, start=r0, end=r1, trace=trace), open(out, "w"), indent=1)
print("START n_in", sum(v[0] for v in r0.values()), "END n_in", sum(v[0] for v in r1.values()), flush=True)
app.close()
