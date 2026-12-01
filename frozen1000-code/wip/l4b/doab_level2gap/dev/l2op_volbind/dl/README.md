# fixer 7d: volume deformables keep their true rest shape (bind pose)
Bug (Isaac 6.2 / omni.physx 110.4): a TetMesh with OmniPhysicsVolumeDeformableSimAPI and NO bind pose has its
omniphysics:restShapePoints rescaled uniformly by s = maxextent(points)/maxextent(rest) at parse; mass scales by s^3.
Fix: OmniPhysicsDeformablePoseAPI:default with purposes=["bindPose"] and points = restShapePoints (rest, material, topology unchanged).
- usd_export_volbind.diff (md5 c0e190c0): deployed usd_export.py b55b3531 -> c2b903c0 (usd_export.py here).
- level1_volbind.diff (md5 a5d62cb4): deployed level1.py 9df9422c -> 865888c0 (level1.py here).
  volume_bind_pose(stage, paths=None) called in apply_deformable_points (written prim; packer covered) and in run()
  before sim.attach_stage for every volume body (old bundles fixed at load). measure_start + warm_worker use level1.run.
- repro/: repro_min.py (synthetic beam, exit 0 = bug reproduced w/o bind, fixed with it), r1-r3 GX011128 weight repros.
- census/: 71 volume scenes, 1287 bodies; rescaled13.txt = 13 scenes rescaled at load from the export alone (|s-1|>0.5%).
- gx1128/: packer with deployed level1 (base) vs dev: weights 0.35/0.30 collapsed -> 1.003/0.995 stable; dev_goal/ = new goal.
- gx1151/: right-handed helix goal; tube 0.475 collapsed (base) -> 1.05 stable (dev); 2 flap checks miss by 1 mrad / 2 mrad (goal-level).
- cmp_results_l4k.jsonl: base vs dev level1 on the same bundle+goal (l4k rows; l4g rows summarised in OUT.md).
