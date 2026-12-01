"""f830_make.py PKG STAGED : raw_830e9248a4ce staged package (fixer2, 2026-11-13).
1) The jar's collision (516 hulls) has no +x end wall (visual wall at x ~0.024-0.029 world): cartridges put in that end
   fall out through it. Adds one invisible box collider under the jar's body (scene.usda overlay only; the jar's mass
   is authored, so unchanged): world slab x [0.0235, 0.0275], y [-0.076, 0.009], z [0.7535, 0.8380].
2) Inside(ink_cartridge_k, plastic_jar): the round-3 converter put the cavity floor right (0.7567) but found NO cavity
   extent (all four half extents 0: the centre ray hits the insert plate at rim height), so every xy range came out
   inverted (x0 > x1). Region now = the jar interior's world-axis extent at the floor band (collision slices: left wall
   inner face x -0.053, the end wall x 0.0235, long walls y -0.057 .. 0.003), shrunk by each cartridge's min half-xy
   (as before); z from 0.7578 (above a cartridge lying on the table outside, origin <= 0.7554) to 0.7926 (as before)."""
import json, sys, shutil
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf, Sdf
pkg, st_dir = Path(sys.argv[1]), Path(sys.argv[2])
import os
ADD_WALL = os.environ.get("ADD_WALL") == "1"
stage = Usd.Stage.Open(str(st_dir / "scene.usda"))
JAR = "/World/scene_0/asset_plastic_jar/base_link"
jar = stage.GetPrimAtPath(JAR); M = UsdGeom.XformCache().GetLocalToWorldTransform(jar)
lo, hi = np.array([0.0235, -0.076, 0.7535]), np.array([0.0275, 0.009, 0.8380])
ctr = (lo + hi) / 2; half = (hi - lo) / 2
Minv = M.GetInverse(); c_loc = Minv.Transform(Gf.Vec3d(*ctr))
R = M.ExtractRotationMatrix()  # rows = local axes in world (row-vector convention)
Rw = np.array([[R[i][j] for j in range(3)] for i in range(3)])   # local->world: v_w = v_l @ Rw
q_loc = Gf.Matrix3d(*np.linalg.inv(Rw).flatten().tolist()).ExtractRotation().GetQuat()   # world-axis box in local frame
if ADD_WALL:
  # visual end wall in the jar's clear-plastic material (the real jars are closed round tubs: source video frames)
  from pxr import UsdShade
  vis = UsdGeom.Cube.Define(stage, JAR + "/visual_fixer2_end_wall")
  vis.CreateSizeAttr(1.0)
  vxf = UsdGeom.Xformable(vis.GetPrim()); vxf.ClearXformOpOrder()
  vxf.AddTranslateOp().Set(c_loc); vxf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(q_loc)); vxf.AddScaleOp().Set(Gf.Vec3d(*(2 * half)))
  UsdShade.MaterialBindingAPI.Apply(vis.GetPrim()).Bind(UsdShade.Material(stage.GetPrimAtPath("/World/scene_0/asset_plastic_jar/asset_materials/mat_clear_plastic_001")))
  vis.GetPrim().SetCustomDataByKey("fixer2", "2026-11-13: jar end wall missing from the asset (real jar is closed)")
  cube = UsdGeom.Cube.Define(stage, JAR + "/collision_fixer2_end_wall")
  cube.CreateSizeAttr(1.0); cube.CreateVisibilityAttr("invisible"); cube.CreatePurposeAttr("guide")
  xf = UsdGeom.Xformable(cube.GetPrim()); xf.ClearXformOpOrder()
  xf.AddTranslateOp().Set(c_loc); xf.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(q_loc)); xf.AddScaleOp().Set(Gf.Vec3d(*(2 * half)))
  UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
  cube.GetPrim().SetCustomDataByKey("fixer2", "2026-11-13: jar end wall missing from the asset (visual and collision); the real jar is closed")
  stage.GetRootLayer().Save()
  wc = UsdGeom.XformCache().GetLocalToWorldTransform(cube.GetPrim()).Transform(Gf.Vec3d(0, 0, 0)); print("wall centre world", [round(x, 4) for x in wc], "want", ctr.round(4))
# regions
t = json.loads((pkg / "doab/task_rss.json").read_text()); jo = np.array([-0.018333328887820244, -0.027485202997922897, 0.7956272959709167])
X0, X1, Y0, Y1, Z0, Z1 = -0.053, 0.0235, -0.057, 0.003, 0.7578, 0.7926
for c in t["success"]["checks"]:
    b = (c.get("args") or {}).get("b")
    if c["measure"] == "containment" and isinstance(b, dict) and b.get("frame") == JAR:
        old = (list(b["xy_ranges"]), list(b["z_range"]))
        h = abs(b["xy_ranges"][0] - b["xy_ranges"][2]) / 2 if False else None
        info = json.loads((pkg / "doab/doab_info.json").read_text())["region_geometry"]
        key = f"Inside({c['pred_args'][0]},{c['pred_args'][1]})"; h = info[key]["xy_shrunk_by_subject_min_half_xy_m"]
        b["xy_ranges"] = [round(X0 + h - jo[0], 4), round(Y0 + h - jo[1], 4), round(X1 - h - jo[0], 4), round(Y1 - h - jo[1], 4)]
        b["z_range"] = [round(Z0 - jo[2], 4), round(Z1 - jo[2], 4)]
        c["fix_fixer2"] = f"region {old} -> xy {b['xy_ranges']} z {b['z_range']}: jar interior extent at the floor band (was inverted: no cavity found)"
(st_dir / "doab").mkdir(exist_ok=True)
(st_dir / "doab/task_rss.json").write_text(json.dumps(t, indent=1)); shutil.copy(pkg / "doab/doab_info.json", st_dir / "doab/doab_info.json")
shutil.copy(pkg / "doability/goal.json", st_dir / "doab/goal_agent.json"); print("regions written")
