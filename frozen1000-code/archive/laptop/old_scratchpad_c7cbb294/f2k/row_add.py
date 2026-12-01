"""row_add.py STAGED PART[,PART...] : 'aligned row' checks for on-edge discs in compartments (fixer2k; row_conv.py fixer2b precedent).
Per part: |PCA thin axis . row axis| >= cos 15 deg (row_conv threshold). Thin axis = the local_axis of the part's comp_fixer2
on-edge upright check (same PCA). Row axis = the compartments' long floor axis, measured from the container's collision
height map: perpendicular (horizontal) to the line through the compartment centres, in world at the start pose
(row_conv took the body axis; this bin's compartments sit ~10 deg yawed in its body frame, so the body axis would be off)."""
import json, math, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom
S = Path(sys.argv[1]); parts = sys.argv[2].split(","); tr = json.loads((S / "doab/task_rss.json").read_text())
st = Usd.Stage.Open(str(S / "scene.usda")); xc = UsdGeom.XformCache()
cont = {c["args"]["a"]: c for c in tr["success"]["checks"] if c.get("comp_fixer2") and c["measure"] == "containment"}
up = {c["args"]["a"]: c for c in tr["success"]["checks"] if c.get("comp_fixer2") and c["measure"] == "upright"}
t = json.loads((S / "task_definition.json").read_text()); body = {k: v["body_paths"][0] for k, v in t["native_object_bindings"].items() if v and v.get("body_paths")}
add = []; cover = {}
for a in parts:
    b = body[a]; reg = cont[b]["args"]["b"]; la = up[b]["args"]["local_axis"]
    M = np.array(xc.GetLocalToWorldTransform(st.GetPrimAtPath(reg["frame"]))); R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=1, keepdims=True)
    C = np.array([[(q["xy_ranges"][0] + q["xy_ranges"][2]) / 2, (q["xy_ranges"][1] + q["xy_ranges"][3]) / 2, 0.0] for q in reg["compartments"]]) @ R
    d = np.polyfit(C[:, 0], C[:, 1], 1)[0]; line = np.array([1.0, d, 0]) / math.hypot(1, d); row = np.array([-line[1], line[0], 0.0])
    add.append({"measure": "upright", "args": {"a": b, "local_axis": la, "world_axis": [round(float(z), 5) for z in row], "unsigned": True}, "op": ">=",
                "value": round(math.cos(math.radians(15)), 4), "hold_s": 1.0, "row_fixer2k": True, "predicate": "aligned_row", "pred_args": [a],
                "source": "fixer2k from retained source clause 'complete, upright, aligned row' (row_conv.py fixer2b precedent, 15 deg): faces stacked along the compartment row, "
                          f"row axis world {np.round(row, 4).tolist()} = perpendicular to the compartment-centre line of {cont[b]['pred_args'][1]} at the start"})
    cover[f"aligned_row({a})"] = "row-axis check (thin axis within 15 deg of the compartment row axis) + on-edge + ordinal compartment containment"
tr["success"]["checks"] = [x for x in tr["success"]["checks"] if not x.get("row_fixer2k")] + add
tr.setdefault("native_coverage_fixer2", {}).update(cover)
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1)); print("row checks", len(add), "row axis", add[0]["args"]["world_axis"])
