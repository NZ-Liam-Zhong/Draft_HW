# RSS cloth in Isaac 6.2: pinch experiment (scene openaoe__raw_019feff3..._seg_2__t0027)

Work dir for the cloth experiment. Nothing here touches the NAS, integration*, the production exporter or RSS.

- `rss_isaac_export/`   exporter copy (from /home/test/dev/integration2) with the cloth changes; `cloth.diff` = diff vs integration2
  - new `cloth_mesh.py` (conforming uniform split, Loop subdivision)
  - `usd_export.py`: ExportOptions `deformable_rigid_material_api`, `cloth_sim_edge_m`, `cloth_solver_iterations`,
    `cloth_render` (sim | skinned | subdiv), `cloth_render_levels`, `cloth_rest_bend` (auto | flat | rest),
    `cloth_bend` (calibrated | capped | none | number); manifest gets a `cloth` block (RSS values, written values)
  - `isaac_check.py`: reads a hierarchical deformable's simMesh child
  - CLI: `--cloth-sim-edge 0.0045 --cloth-render subdiv --cloth-render-levels 1 --cloth-iterations N
    --cloth-rest-bend auto --cloth-bend calibrated --deformable-rigid-material-api`
- `calib/`   clamped-strip cantilever (ASTM D1388) in Newton VBD (`rss_cantilever.py`, laptop CPU) and in PhysX
  (`physx_cantilever.py`, Isaac python on C); raw rows in `physx_cantilever_all.json`, `rss_cantilever.jsonl`
- `pinch/pinch_test.py`   pinch-and-lift test (headless on C; `--render` on D for screenshots); `summarize.py`
- `results_c/`   pinch.json + isaac_check.json per variant from C;  `pinch_summary.json`
- `screens/<variant>/`   RTX frames from D, same camera for every variant:
  `t1_closed`, `t2_lifted`, `t3_hold_end`, `t4_lowered`, each `_close` (pinched edge) and `_wide`
- `ref/`   Isaac 6.2 sources read (deformableUtils.py, OmniPhysics deformable schema, PhysX schema additions,
  SurfaceDeformableDemo.py, deformableSchemaChecker.py)

Variants (all the same scene, exported with `--settle 100` on C):

| id | exporter flags | what it is |
|----|----|----|
| A  | (old behaviour: `--deformable-rigid-material-api --cloth-bend capped --cloth-rest-bend flat`) | the current export |
| B  | A + `--cloth-sim-edge 0.0045` | finer sim mesh (k=3 split mats/cases, k=2 rag) |
| C1 | A + `--cloth-render skinned` | Loop x2 skin mesh embedded on the sim mesh (PhysX bind pose) |
| C2 | A + `--cloth-render subdiv` | sim mesh drawn with subdivisionScheme=loop, refinementLevel 2 |
| D1 | B + skinned (1 level) | |
| D2 | B + subdiv (1 level) | |
| F1 | new defaults (material fix + calibrated bend + rest-shape bend angles) | |
| F2 | F1 + `--cloth-sim-edge 0.0045` (16 iterations) | |
| F2b| F1 + `--cloth-sim-edge 0.0045` (32 iterations, the new default when split) | |
| F3/F3b | F2/F2b + subdiv render (1 level) | |

Pinch test (`pinch/pinch_test.py`, left_mat, near (-y) edge, lift 8 cm, hold 1 s, lower; 960 Hz):
- `--mode attach` (default, used for the screenshots): one 24 mm jaw rests on the edge and the vertices under it are
  attached to it (OmniPhysicsVtxXformAttachment) - the standard Isaac way to grasp a deformable; deterministic.
- `--mode scrunch`: two fingers land on the sheet 50 mm apart and close to 5.5 mm (friction pinch of a fold).
- `--mode slide`: a 1.2 mm lower jaw slides under the edge, an upper jaw squeezes. Held for no variant.
Screens were rendered from the C runs' recorded states (`record.pkl`) by `pinch/render_multi.py` on D (one RTX
process: this Isaac install cannot keep a shader cache, each new process spends 10-25 min compiling shaders).

Results: `results_c/pinch_summary.txt` (+ `results_c/rec/*` = the runs the screenshots show),
contact sheets `screens/sheet_*.png`.

## Key results (details in the session report)

- **Bug 1 (dominant):** the exporter puts `UsdPhysics.MaterialAPI` on the deformable material; Isaac 6.2 PhysX then
  ignores the deformable material completely (cantilever identical at E = 1e3 and 1e9 Pa). The delivered cloth runs
  on PhysX's default material: almost no bending -> the crystalline, faceted crumple. Fixed (`deformable_rigid_material_api=False`).
- **Bug 2:** with the material read, the old `surfaceBendStiffness` (capped at E = 1.33e7) is ~400x the twin's
  rigidity: the mat lifts as a rigid plate (`screens/A_fixmat_capped`). Unauthored, PhysX bends ~nothing.
  Calibrated: B_PhysX ~= 0.6 * surfaceBendStiffness * h^3; B_RSS ~= 0.0216 * edge_ke * median_edge.
- **restBendAnglesDefault** was flatDefault: the folded cases want to unfold once bending works -> `auto`
  (restShapeDefault unless zero_rest_angle).
- Finer sim mesh (k=3 split, 4.9 mm) needs 32 solver iterations for its bending to converge; with it the friction
  ("scrunch") pinch holds deterministically and folds stay rounded (F2b). Without the material fix a finer mesh
  only makes more, smaller spikes (B).
- Render: native skinned render mesh (bind pose hierarchy) works in 6.2 (C1); renderer-side Loop subdivision
  (C2) also works in RTX. Both only smooth what the sim mesh does.
