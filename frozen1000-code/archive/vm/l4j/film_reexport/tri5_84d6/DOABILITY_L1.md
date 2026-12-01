SCENE DEFECT

The snapped state of `case_snap` (outer_case_1 TPU volume attached to inner_shell_1) cannot rest in Isaac. With the
case written exactly at the scene's own attachment targets, the shell+case unit ejects itself from any support.
So "the assembled case rests with the finished units" cannot be held.

## Evidence
- The goal case shape comes from the scene's attachment (/root/Mechanisms/case_snap/patch). Its 779 attached nodes
  (vtxIndicesSrc0) go to their shell-frame localPositionsSrc1, at shell pose (x, 0.165, 0.7861) with identity quat
  (flat on the finished stacks, whose tops are 0.7816/0.7818). The other 387 nodes take an IDW-blended displacement
  from a Kabsch fit. The Kabsch residual of the start case onto the targets is 0.20 mm mean / 2.3 mm max, so the
  snapped case is the rest shape and only rigidly moved. There is no stretching to fight.
- 3 of the 779 attachment targets lie inside the shell's own convexHull collision parts (collision_02/03/04).
  The USD has no collision filter between the attached pair (`grep -i filter scene.usda` = 0).
- What happened to the shell+case unit, by run:
  - run 2 (case centred on the shell, within 1.8 mm of the targets): moved 56.0 m
  - run 3 (exact targets, straddling finished stacks 01-03/04-06 at x 0.5225): moved 0.125 m, case drift p95 0.283 m
  - run 4 (exact targets, centred on stack 01-03 at x 0.4865): moved 61.8 m

  In every run the case kept its shape (Kabsch-aligned error p95 0.6-3 mm, no collapse) and no joint broke. The
  finished stacks beneath moved at most 2.6 mm, so the unit is pushing itself rather than falling off a support.
  The cause is self-contact between the attached TPU tets and the shell hulls.
- Run 1 (prior_goal.json verbatim) also failed: it gave the deformables pose offsets. These TetMeshes have no
  xform and their points are in world coordinates, so the case and foam ended up outside their boxes
  (containment 0 / 0). finished_case_06 was knocked 0.61 m and the shell moved 0.13 m.

The foam goal is valid: in run 3 foam_insert_1 sits on foam_pile_2_05 (start points + (0.200, 0.241, -0.0088))
with containment 1.0 over the hold window and drift p95 12 mm. In run 4 it read 0.0 with only 13 mm drift. That is
probably collateral from the ejected assembly in the same deformable solver; I did not explain it further.

## Per-check numbers, final run (run 4; doability/level1/level1_result.json)
| check | value | pass |
|---|---|---|
| mechanism_state case_snap == snapped | snapped | yes |
| containment foam_insert_1 in foam box >= 0.9 | 0.0 (run 3: 1.0) | no (run 3: yes) |
| containment outer_case_1 in finished box >= 0.9 | 0.0 (all runs) | no |
stable false (inner_shell_1 61.8 m), deformable_goal_ok false (outer_case_1 drift p95 61.8 m).

Earlier runs are in doability/level1_r1, level1_r2 and level1_r3. The goal builders are doability/make_goal.py
(foam) and doability/make_case.py (case and shell).

## Start state (doability/start/measure_start.json)
case_snap = separate, foam containment 0.0, case containment 0.0. All three are false, matching holds_at_start=false.
