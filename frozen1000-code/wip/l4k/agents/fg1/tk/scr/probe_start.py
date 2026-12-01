"""f7c inbox_pts probe applied to a KIT_START start_change: films = start npy (world), rigid bodies moved to start_poses.
usage: probe_start.py BUNDLE START_DIR [film_glob] [box_glob]"""
import sys, json, fnmatch, numpy as np
from pxr import Usd, UsdGeom, Gf
st = Usd.Stage.Open(sys.argv[1] + "/scene.usda"); sd = sys.argv[2]
fg = sys.argv[3] if len(sys.argv) > 3 else "*"; bg = sys.argv[4] if len(sys.argv) > 4 else "*"
sf = json.load(open(sd + "/start_film.json"))["deformable_points"]
sp = json.load(open(sd + "/start_poses.json")); assert sp["frame"] == "world" and sp["quat_order"] == "wxyz"
poses = dict(sp.get("bodies", {})); poses.update(sp.get("other_moved_bodies", {}))
def newmat(path, old):
    d = poses[path]; w, x, y, z = d["quat"]
    R = np.array(Gf.Matrix4d().SetRotate(Gf.Quatd(w, x, y, z)))[:3, :3]
    S = np.linalg.norm(old[:3, :3], axis=1)  # row scales
    M = np.eye(4); M[:3, :3] = R * S[:, None]; M[3, :3] = d["pos"]; return M
films, boxes, moved = {}, {}, 0
for p in st.Traverse():
    n = p.GetName(); ps = str(p.GetPath())
    if ps.startswith("/root/Deformables/") and p.IsA(UsdGeom.Mesh) and fnmatch.fnmatch(n, fg) and "PhysicsCollisionAPI" in [str(x) for x in p.GetAppliedSchemas()]:
        key = n if n in sf else next((k for k in sf if ps.split("/")[3] == k), None)
        if key is None: print("no start pts for", ps); continue
        films[n] = np.load(sd + "/" + sf[key]["file"]).astype(float)
    if p.IsA(UsdGeom.Cube) and fnmatch.fnmatch(n, bg) and "PhysicsCollisionAPI" in [str(s) for s in p.GetAppliedSchemas()]:
        X = np.array(UsdGeom.Xformable(p).ComputeLocalToWorldTransform(0))
        anc = p.GetParent()
        while anc and str(anc.GetPath()) not in poses and str(anc.GetPath()) != "/": anc = anc.GetParent()
        if anc and str(anc.GetPath()) in poses:
            B = np.array(UsdGeom.Xformable(anc).ComputeLocalToWorldTransform(0))
            X = X @ np.linalg.inv(B) @ newmat(str(anc.GetPath()), B); moved += 1
        boxes[ps] = np.linalg.inv(X), float(UsdGeom.Cube(p).GetSizeAttr().Get()) / 2
print("films", len(films), "boxes", len(boxes), "boxes moved to start", moved)
tot = 0
for fn, P in films.items():
    H = np.c_[P, np.ones(len(P))]
    for bp, (Minv, h) in boxes.items():
        L = (H @ Minv)[:, :3]; inside = np.all(np.abs(L) < h, axis=1)
        if inside.any():
            S = 1.0 / np.linalg.norm(Minv[:3, :3], axis=0); d = (h - np.abs(L[inside])) * S; tot += inside.sum()
            print(f"{fn} in {bp.split('/')[-2]}: {inside.sum()} pts, depth max {1000*d.min(1).max():.2f} mm")
print("TOTAL film pts inside boxes:", tot)
