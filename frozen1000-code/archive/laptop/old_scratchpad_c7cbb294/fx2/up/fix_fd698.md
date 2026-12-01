openaoe 019fd698 seg_1 t0000: magnetic screwdriver tip (fixer2, 2026-11-13). Base: current NAS copy (Usable_Scenes_1278).

1) New scene-level mechanism, built from an existing primitive (no library change). It is a re-forming snap, screwdriver_magnet = rss.snap('screwdriver', 'tiny_screw', break_force=0.2 N, state 'separate', mated = the screw coaxial on the bit, head on the tip face (tool origin = tip; screw origin 0.5 mm beyond), pos_tol 3 mm, rot_tol 3.2 rad (any tilt; the magnet pulls the screw straight, drawn home), release_pos_tol 6 mm).
   - Brought with its head within 3 mm of the tip, the screw clings to the driver.
   - A pull above 0.2 N (about 200x the 0.1 g screw's weight) parts them, e.g. when the seated screw (rss.screw tiny_screw_joint, break 5 N) holds it and the driver is drawn away. Moving the driver away re-arms the snap.
   - The task's notes sentence "no ... magnetic pickup force is simulated" is updated. The checks are unchanged.
   - Only tiny_screw (the task's screw) is magnetised. The 8 distractor loose_screws are not: a snap is pair-wise, and with all of them sharing the one tip pose, two could form at once. Open item if wanted: per-screw snaps with mutual exclusion would need a library/runtime feature.
2) Included: fixer 1's unreleased zero-margin region edit (ZM_EDITS.json, 2026-11-12). component_seat z floor .001 -> -.001 and fastener_seat .002 -> 0, so the earlier zm release cannot revert this fix (and vice versa).

Verification (deployed evaluator and mech_runtime 65a179b3):
- Export gates: validation, Isaac check STRICT (both mechanisms ok), grain. Roundtrip fails, as on the shipped copy.
- measure_start agrees and is stable.
- Level 1 on the earlier L1 agent goal: 4/4, stable, no joint breaks. Distance tip-screw 4.1 mm; tiny_screw_joint seated.
- Functional magnet test in Isaac (fixes2 tools/magnet_test.py, results/magnet_test.json; mech_runtime stepped every physics step, driver kinematic as the hand). The screw is held in the air (as the clip's left fingertips hand it over) and the driver comes down onto it from 30 mm:
  - snaps;
  - carried 80 mm up and 60 mm sideways under 10x its weight: gap 0.0 mm, stays snapped;
  - 0.5 N pull: lets go and falls;
  - driver hovering 15 mm above the dropped screw: no snap.
- Known limit: a screw lying flat on the bench, touched from above, forms the snap but cannot be pulled straight through the bench, and the joint gives way. Isaac snaps re-form only at the mated (coaxial) pose. Picking up from a flat surface would need a hold-as-touched mode in mech_runtime (fixer 1's area). Not needed for this task's hand-over.
