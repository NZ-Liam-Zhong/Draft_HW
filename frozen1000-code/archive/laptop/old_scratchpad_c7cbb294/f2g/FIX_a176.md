# eval_1__a176627b: IN PROGRESS (fixer2g, 2026-11-13), not staged

## Done
- The held clause ("All 6 chip_fragments are held securely within the robot's receiving end-effector.") is now a Level 2 clause via addl2 (parse_corrections_fixer2.level2_clauses; GX011070 precedent). Before, cover.py filed it as excluded_actor_clause. Backup: staged/doab/task_rss.json.pre_f2g.
- Added check 18: OnTop(green_towel, table), containment >= 1, added_fixer2g. Retained clause 3 "green_towel remains on table" had no check; cover.py credited it to the chip not_on checks. Same body-frame xy as the not_on(table) region, z 0.368..0.5 above the table origin.

## Found (blocking)
1. The towel's PhysX actor is displaced. /World/asset_0006 is kinematic (shipped NAS scene: over asset_0006 kinematicEnabled = 1). USD pose: (-0.209, -0.320, 0.780). PhysX get_rigidbody_transformation: (0.0, -0.32, 0.78) in settle_probe, and (0.0, -0.32, 0.0) as read by the evaluator in Level 1.
   - A chip dropped on the visual towel (sp_towel.json) fell to the glass and slid to x -0.147, the edge of the shifted collider.
   - So the 6 not_on(chip, green_towel) checks are vacuous (their box is at world z 0.023-0.088 around x=0), and the towel's collider is not where the towel is.
   - Check 18 (a = /World/asset_0006) reads the same bad pose (l1_a: origin [0, -0.32, 0], value 0).
   - Next: find why PhysX drops the x translate (xformOp:translate/orient/scale on the body; the cloth_mesh has deformable_surface_material). Fix the physics pose; do not only re-target the frames to /World/asset_0006/authored/base_link, because that fixes the measurement but leaves the collider displaced. A scene fix like this follows the 15510 precedent; re-run ovq + fx after.
   - Note: with the towel kinematic, the failure "robot knocks green_towel off table" cannot happen in this twin.
2. Level 1 goal goal_f2g.json puts the 6 chips on the wooden_chair seat (top z 0.451, under the glass top). It is the only resting place off the table, floor and towel; the coordinator note says Level 1 verifies only the not_on parts. Chips 2 and 4 fell through slat gaps in the seat's triangle collider to the floor. The other 4 held. Next: find solid seat spots (ray or top-hit on the chair triangles) or stack the chips on the solid slats.
