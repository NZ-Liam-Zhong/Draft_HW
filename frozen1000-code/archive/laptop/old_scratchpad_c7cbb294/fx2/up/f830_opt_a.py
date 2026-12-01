"""f830_opt_a.py STAGED : user-approved task change (option a, 2026-11-13) for raw_830e9248a4ce (fixer2)."""
import json, math, sys, copy
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom
S = Path(sys.argv[1]); t = json.loads((S / "doab/task_rss.json").read_text())
JAR = "/World/scene_0/asset_plastic_jar/base_link"; jo = np.array([-0.018333328887820244, -0.027485202997922897, 0.7956272959709167])
t["success"]["checks"] = [c for c in t["success"]["checks"] if not c.get("opt_a")]
tmpl = next(c for c in t["success"]["checks"] if c.get("predicate") == "Inside" and "ink_cartridge_001" in c["args"]["a"])
add = []
for k in (11, 12):   # native required, start inside the jar (second layer): same interior region as 001..010
    c = copy.deepcopy(tmpl); c["args"]["a"] = f"/World/scene_0/asset_ink_cartridge_{k:03d}/base_link"; c["pred_args"] = [f"ink_cartridge_{k:03d}", "plastic_jar"]
    c["opt_a"] = True; c.pop("fix_fixer2", None); c["source"] = "native inside(ink_cartridge_%03d, plastic_jar); same interior region as 001..010" % k; add.append(c)
X0, X1, Y0, Y1, Z0, Z1 = -0.050, 0.014, -0.064, -0.049, 0.783, 0.800
slot = {"frame": JAR, "xy_ranges": [round(X0 - jo[0], 4), round(Y0 - jo[1], 4), round(X1 - jo[0], 4), round(Y1 - jo[1], 4)],
        "z_range": [round(Z0 - jo[2], 4), round(Z1 - jo[2], 4)], "convention": "world-axis offsets [x0,y0,x1,y1] / [z0,z1] from frame body origin (RSS region_bounds)"}
for k in (13, 14, 15, 16):
    a = f"/World/scene_0/asset_ink_cartridge_{k:03d}/base_link"
    add.append({"measure": "containment", "args": {"a": a, "b": slot}, "op": ">=", "value": 1.0, "hold_s": 1.0, "opt_a": True, "predicate": "Inside", "pred_args": [f"ink_cartridge_{k:03d}", "plastic_jar"],
                "source": "user-approved option (a): pile cartridge standing in the slot next to the insert (south wall). Region = the slot (world x -0.050..0.014, y -0.064..-0.049), origin z 0.783..0.800 (standing; a cartridge standing on the table outside reads 0.778)"})
    add.append({"measure": "upright", "args": {"a": a, "local_axis": [1, 0, 0], "unsigned": True}, "op": ">=", "value": 0.94, "hold_s": 1.0, "opt_a": True,
                "predicate": "Upright", "pred_args": [f"ink_cartridge_{k:03d}"], "source": "native 'placed upright inside the jar': long axis (body x) within 20 deg of vertical (they lean on the slot walls)"})
st = Usd.Stage.Open(str(S / "scene.usda")); M = np.array(UsdGeom.XformCache().GetLocalToWorldTransform(st.GetPrimAtPath(JAR)))[:3, :3]
up_local = (M @ np.array([0, 0, 1.0]))  # row-vector convention: world = local @ M -> local axis of world up = M @ z? (M rows = local axes in world)
up_local = up_local / np.linalg.norm(up_local)
add.append({"measure": "upright", "args": {"a": JAR, "local_axis": [round(float(x), 5) for x in up_local]}, "op": ">=", "value": round(math.cos(math.radians(5)), 5), "hold_s": 1.0, "opt_a": True,
            "predicate": "Upright", "pred_args": ["plastic_jar"], "source": "native upright(plastic_jar), restored (user-approved): the jar's own up axis (its mesh sits 11.7 deg tilted in its body frame; local axis = world up at its upright rest) within 5 deg of vertical"})
t["success"]["checks"] += add
t["user_approved_fixer2"] = "user-approved: slot-capacity pile cartridges required + upright restored (2026-11-13, option a)"
t["native_coverage_fixer2"] = {
    "inside(ink_cartridge_001..012, plastic_jar)": "12 containment checks (jar interior region)",
    "inside(ink_cartridge_013..016, plastic_jar)": "4 containment checks (slot next to the insert) + 4 upright checks",
    "inside(ink_cartridge_017..032, plastic_jar)": "user-approved scope (option a): the modelled jar holds 12 + 4; these 16 pile cartridges are not required (not_required in the package); kept as dynamic scene objects",
    "ontop(plastic_jar, table)": "containment + height checks (converter)",
    "upright(plastic_jar) [native goal, dropped by goal-conflict resolution]": "upright check restored",
    "not grasped(task_robot, plastic_jar)": "excluded_actor_clause: robot grasp state; Level 2 checks release"}
(S / "doab/task_rss.json").write_text(json.dumps(t, indent=1)); print(len(t["success"]["checks"]), "checks; jar up local", up_local.round(4))
