# Fixer 7 state (2026-11-14 ~01:10 UTC). Feature developer: private copies, then diffs to fixer 1z (aa8a0168c24cefe1f), who deploys.
Workdir: laptop scratchpad/fx7/ ; VM l4g ~/rss/fixes/f7/ (scripts plus a copy of the r7543 bundle, r7543/egoinfinity__raw_7543ceeac700).
Notify after deploys: fixer 6 (ac5eaad65b25e75dd) owns 8b05e381, raw_7543ceeac700, GX011574 and fb51a9f7. 5c4a7756 is fixer 1x
(a08a0f069ffb0976a), 898c69ae is fixer 4i (a73e4329a01c975b9), GX011136 is fixer 1aa (a4d82cc284f7357f7).

## 1. CREASE: developed and tested at stage load. NOT yet compared or sent to 1z.
### PhysX 110.4 facts (probes: l4g ~/rss/fixes/f7/probe{,2..8}.out; script crease_probe.py)
- Explicit `omniphysics:restAdjTriPairs` / `restBendAngles` are parsed but IGNORED: results are identical for either sign and match flatDefault.
- A rest shape (`restShapePoints` + `restBendAnglesDefault=restShapeDefault`) authored BEFORE attach_stage works: the 110 deg flaps stay.
- LIVE (after attach) no path works:
  - Editing the attributes alone has no effect.
  - Re-creating the body comes back with FLAT rest dihedrals, which unfolds the carton. Tried: SetActive off/on in the same frame, off/on a frame apart, a delayed toggle, schema re-apply, and detach/attach of the whole stage.
  - A toggle WITHOUT a rest change keeps the old rest.
  - So a fold made by the robot during L2 cannot be carried by the rest shape.
### Design (RSS = robosimstudio_materials/paper.py `_crease_kernel`: EVERY hinge of a paper sheet yields, `rest += rate*(excess - sign*yield)`)
- fx7/crease.py (new file for rss_isaac_export/):
  - hinges, dihedral, the analytic dihedral gradient (checked against finite differences), plastic_update (the RSS rule).
  - `crease_rest_shape`: a sparse Levenberg-Marquardt solve for the rest shape. It keeps every rest edge length and gives each hinge the new rest dihedral.
  - Timing: a 3049-vertex carton takes 14 s, a strip 0.2 s (exact).
  - Attribute names: `rss:crease:yieldAngle` / `plasticRate` / `plasticRecovery` / `flatRest`.
- fx7/crease_runtime.py (new file for rss_isaac_export/):
  - `apply_before_attach(stage)` creases every marked sheet at its authored shape.
  - `CreaseRuntime.step` only REPORTS a live yield it cannot apply, because of the limit above.
- fx7/usd_export.py (base = deployed 61ec8ea4) and diff fx7/crease_usd_export.diff (+14 lines):
  - `_surface_deformable` writes the crease attributes when material.yield_angle > 0, plus counts["creasing_sheets"].
- fx7/level1.py (base = deployed 471fbd16, owner: evaluator a61367a9b91a95434) and diff fx7/crease_level1.diff:
  - Calls `apply_before_attach` after apply_goal and before attach_stage.
  - The goal shape and any exported shape bent past yield become creases. That also covers creases RSS made before export.
- Not done: baking RSS's own `edge_rest_angle` at export. The L1 hook covers an exported shape that is bent past yield.
### Test: fx7/crease_test.py, l4g run_test.sh → test.out (PASS)
- Fails before / passes after:
  - Flaps opened 110 deg (goal_110), crease off: they snap shut to 0.2–3.4 deg in 1.5 s.
  - Crease on: they hold at 90.6–97.1 deg, which is 110 minus RSS's 14 deg yield springback.
- Small bend (goal_10, 8–10 deg, under the 14.3 deg yield): it springs back to 1–2 deg with the crease on or off.
### Census (l4g ~/rss/fixes/f7/census: 891 twins pulled from the doability bucket)
- 234 scenes build paper.
- 28 have fold/flap/crease goal words with a paper object in the goal; the list is from census.py.
- 111 use zero_rest_angle=False.
### TODO
- (a) Comparison, needing no re-export:
  - Inject the attributes from each twin's paper material at load, as crease_test does, and run L1 old vs crease on.
  - Run it on all 28 fold scenes plus about 30 sampled other paper scenes plus a film sample, plus 5c4a7756, fb51a9f7 and GX011136.
  - Nothing may be worse. Use l4g (1–2 jobs) or l4i.
- (b) Diff package for 1z:
  - The new files crease.py and crease_runtime.py, plus the usd_export diff.
  - The level1 diff (the evaluator owns that file).
  - Ask the L2 agent for an `apply_before_attach` call at its stage load too.
- (c) For L2 live folds, ASK the coordinator (new method). The candidate is a constant hinge moment: a plastic set dr is a constant moment k·dr on a quadratic hinge, applied as nodal forces through set_simulation_nodal_velocities. It needs PhysX's per-hinge k calibrated.
### FILM cases (fb51a9f7, 5c4a7756, GX011136): a DECISION is needed
- RSS film and bags are ClothMaterialSpec / BagSpec with NO plastic hinge. Only PaperMaterialSpec yields.
- So the crease does not apply to them faithfully. A held 180 deg lip or a crumpled bag mouth would be a new mechanism, or a bend-calibration / rest-shape issue.
- Not done. The coordinator has to decide.

## 2–8 + new: not started
- 2: band pre-tension. 3: soft-on-soft settling (898c69ae). 4: MPM grains vs a free tray (GX011574). 5: cloth self-collision. 6: tape → stick.
  7: mjc stiffness / springref / mimic. 8: arena size.
- New (after crease): 0ebed0ea. Rings fall through a static mesh tray during the RSS settle, because MuJoCo has no static-mesh contact for small rigid bodies. State: scratchpad/f1g/STATE_1y.md.
