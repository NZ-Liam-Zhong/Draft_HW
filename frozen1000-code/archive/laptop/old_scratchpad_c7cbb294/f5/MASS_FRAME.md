# Rigid-fallback mass frame: schema fallbacks instead of value-blocks (fixer5, 2026-11-13)
Producer: EgoInfinity-v14/tools/native_rigid_fallback.py (writes original/rigid_fallback.usda and is baked into the derived
native_package/scene.usdz). It is NOT convert_eval_r4.py (that one only writes task_rss.json/doab_info.json; unchanged, md5 2cbdce72).
- author(): physics:centerOfMass / physics:diagonalInertia were attr.Block()'ed. Now set to the UsdPhysics schema fallbacks
  (-inf,-inf,-inf) / (0,0,0) = "compute from the colliders"; this still overrides any soft-source mass frame in weaker layers.
- verify(): rejects a body whose centerOfMass or diagonalInertia resolves to no value (value-blocked).
- Test: tests/test_rigid_fallback_mass_frame.py, 2 tests: fail on the old producer (2 failed), pass on the new (2 passed);
  tests/test_cx6_rigid_fallback.py 22 passed with the fix (rss-fix-l4h, Isaac python 3.12, USD 0.26.8).
- Side effect: producer_sha256 changes, so finalize_native_scene refuses to re-finalize OLD rigid-fallback receipts
  ('rigid_fallback_producer_changed'); those packages need the per-package patch (fixes_staged) or a re-run.
Backup: tools/native_rigid_fallback.py.bak_massblock_f5 (md5 old 324bbc3d).
