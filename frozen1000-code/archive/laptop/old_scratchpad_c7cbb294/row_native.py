"""row_native.py PKG_STAGED PART,PART,... : aligned_in_row(parts, compartment) for parts whose compartment containment is a NATIVE
Inside check (no comp_conv), fixer2c. Per part: |PCA thin axis . row axis| >= cos 15 deg (faces parallel, stacked along the
compartment's long floor axis = that axis of the compartment body at the start, horizontal). With the Inside containment this is
'in the compartment, in an aligned row'. The part list comes from the source final condition text naming the row members."""
import json, math, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); parts = sys.argv[2].split(",")
t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
B = t["native_object_bindings"]; body = {k: v["body_paths"][0] for k, v in B.items() if v and v.get("body_paths")}
def verts(path):
    p = st.GetPrimAtPath(path); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); out = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); out.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    return np.vstack(out)
inside = {c["pred_args"][0]: c for c in tr["success"]["checks"] if c["measure"] == "containment" and c.get("predicate") == "Inside" and c.get("op") == ">="}
lits = [v for v in t["success_conditions"].get("voter_checked_clauses", []) if v["predicate"] == "aligned_in_row"]
assert lits, "no aligned_in_row clause"
add = []
for a in parts:
    reg = inside[a]["args"]["b"]; xy = reg["xy_ranges"]; ax = 0 if (xy[2] - xy[0]) > (xy[3] - xy[1]) else 1
    M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(reg["frame"]))); row = M[ax, :3].copy(); row[2] = 0; row /= np.linalg.norm(row)
    V = verts(body[a]); Mb = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(body[a]))); V = V @ Mb[:3, :3] @ np.linalg.inv(Mb[:3, :3] / np.linalg.norm(Mb[:3, :3], axis=1, keepdims=True))
    ev, E = np.linalg.eigh(np.cov((V - V.mean(0)).T)); la = [round(float(z), 5) for z in E[:, 0]]
    add.append({"measure": "upright", "args": {"a": body[a], "local_axis": la, "world_axis": [round(float(z), 5) for z in row], "unsigned": True}, "op": ">=",
                "value": round(math.cos(math.radians(15)), 4), "hold_s": 1.0, "row_fixer2c": True, "predicate": "aligned_in_row", "pred_args": [a, inside[a]["pred_args"][1]],
                "source": f"fixer2c row conversion of aligned_in_row: PCA thin axis within 15 deg of the compartment row axis (compartment body axis {ax} at start, world {np.round(row, 3).tolist()}); with Inside(a, compartment) = aligned in the row"})
tr["success"]["checks"] = [x for x in tr["success"]["checks"] if not x.get("row_fixer2c")] + add
lit = lits[0]["source_literal"]
tr.setdefault("native_coverage_fixer2", {})[f"aligned_in_row({lit['subject']},{lit['object']})"] = f"{len(add)} row-axis alignment checks on {','.join(parts)} (the row members named in the source final condition) + their Inside containment checks"
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print("added", len(add))
