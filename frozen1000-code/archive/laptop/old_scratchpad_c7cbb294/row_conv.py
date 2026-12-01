"""row_conv.py PKG_STAGED : aligned_upright_in_row_with(a, b) for disc-like parts in a compartment (fixer2b, 2026-11-13).
Run AFTER comp_conv. Per part named in the clause (each once):
  on edge   : |thin axis . world z| <= sin 15 deg   (family convention: 'upright' disc = standing on edge, like the source rows)
  in the row: |thin axis . row axis| >= cos 15 deg  (faces parallel and stacked along the compartment's long floor axis;
              row axis = that axis of the container body at the start, in world, horizontal)
Thin axis = PCA thin axis of the part's collision verts in its body frame (meshes sit tilted in their body frame).
The converter's Upright(x) with local +z (= lying FLAT for a disc, the source's failure) is replaced for those parts."""
import json, math, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics
S = Path(sys.argv[1]); t = json.loads((S / "task_definition.json").read_text()); tr = json.loads((S / "doab/task_rss.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
B = t["native_object_bindings"]; body = {k: v["body_paths"][0] for k, v in B.items() if v and v.get("body_paths")}
def verts(path):
    p = st.GetPrimAtPath(path); Minv = np.linalg.inv(np.array(xc.GetLocalToWorldTransform(p))); out = []
    for q in Usd.PrimRange(p):
        if q.IsA(UsdGeom.Mesh) and q.HasAPI(UsdPhysics.CollisionAPI):
            P = np.array(UsdGeom.Mesh(q).GetPointsAttr().Get()); out.append((np.c_[P, np.ones(len(P))] @ (np.array(xc.GetLocalToWorldTransform(q)) @ Minv))[:, :3])
    return np.vstack(out)
parts = []
for v in t["success_conditions"].get("voter_checked_clauses", []):
    if v["predicate"] != "aligned_upright_in_row_with": continue
    lit = v.get("source_literal") or {}
    for x in (lit.get("subject"), lit.get("object")):
        if x in body and x not in parts: parts.append(x)
comp = {c["pred_args"][0]: c for c in tr["success"]["checks"] if c.get("comp_fixer2") and c["measure"] == "containment"}
add = []; cover = {}
for a in parts:
    assert a in comp, f"{a}: no compartment containment check (run comp_conv first)"
    reg = comp[a]["args"]["b"]; xy = reg["xy_ranges"]; ax = 0 if (xy[2] - xy[0]) > (xy[3] - xy[1]) else 1
    M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(reg["frame"]))); row = M[ax, :3].copy(); row[2] = 0; row /= np.linalg.norm(row)
    V = verts(body[a]); ev, E = np.linalg.eigh(np.cov((V - V.mean(0)).T)); la = [round(float(z), 5) for z in E[:, 0]]
    src = "fixer2b row conversion of aligned_upright_in_row_with"
    add.append({"measure": "upright", "args": {"a": body[a], "local_axis": la, "world_axis": [0, 0, 1], "unsigned": True}, "op": "<=", "value": round(math.sin(math.radians(15)), 4),
                "hold_s": 1.0, "row_fixer2b": True, "predicate": "aligned_upright_in_row_with", "pred_args": [a], "source": src + ": on edge (PCA thin axis within 15 deg of horizontal)"})
    add.append({"measure": "upright", "args": {"a": body[a], "local_axis": la, "world_axis": [round(float(z), 5) for z in row], "unsigned": True}, "op": ">=", "value": round(math.cos(math.radians(15)), 4),
                "hold_s": 1.0, "row_fixer2b": True, "predicate": "aligned_upright_in_row_with", "pred_args": [a], "source": src + f": faces stacked along the compartment row (container body axis {ax} at start, world {np.round(row,3).tolist()})"})
for v in t["success_conditions"].get("voter_checked_clauses", []):
    if v["predicate"] == "aligned_upright_in_row_with":
        lit = v["source_literal"]; cover[f"aligned_upright_in_row_with({lit['subject']},{lit['object']})"] = "on-edge + row-axis checks on both parts, + both parts' compartment containment"
keep = []
for x in tr["success"]["checks"]:
    if x.get("row_fixer2b"): continue
    if x["measure"] == "upright" and x.get("predicate") == "Upright" and (x.get("pred_args") or [None])[0] in parts and not x["args"].get("local_axis"):
        tr.setdefault("replaced_by_row_fixer2b", []).append(x); continue
    keep.append(x)
tr["success"]["checks"] = keep + add; tr.setdefault("native_coverage_fixer2", {}).update(cover)
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print("parts", parts, "added", len(add), "replaced", len(tr.get("replaced_by_row_fixer2b", [])))
