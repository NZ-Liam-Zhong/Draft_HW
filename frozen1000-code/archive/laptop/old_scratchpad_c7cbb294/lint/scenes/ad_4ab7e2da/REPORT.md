# egoinfinity__4ab7e2dabcc84d09bcf1faf08adfc877

## What still differs from the reference

**Main departure:** the reference's tightly stacked supply pile is replaced by a compact four-level wooden supply rack. Visible separator shelves independently support the four free reams. The unsupported simulated pile shed its upper reams; these shelves keep all reams in the work area without making any paper static or rigid. The rack is an added fixture, not an observed detail.

Each ream is five independently deformable packets representing about 100 sheets each. Single-sheet counting and inter-sheet air are not resolved. The kraft wrappers have pre-separated seams and do not fracture; packing tape is loose and unbonded. Thus peeling and separating are possible, but the clip's actual tearing and adhesive failure are approximated.

The human is omitted as requested. The supply clutter is less crumpled and less dense, the machine and pallets are simplified, and the black bag is a flat canvas pouch. The camera is an estimated fixed first-frame view; the clip camera moves and rolls. The renderer uses neutral overhead/dome lighting rather than the clip's green/warm window illumination and uneven shadows. A physical window panel and frame are included.

## Shortcuts and departures from the reference

- Added three wooden separator shelves and four corner posts; the reams remain free, movable deformable paper on their supports. No rigid paper core, fixed paper, pinned particle, object motor, attachment, weld, spring, dragger, or added finger collider is used.
- `rss.paper` implements every white packet, every kraft wrapper, and the discarded kraft sheets with plastic bending hinges. `rss.tape` implements the four loose packing strips; adhesion to deformable paper is unsupported, so `on` is empty. `rss.bag` implements the black pouch on SuperDex. Tables, rack, feeder bed, machine casing, phone, pallets, floor, and window are fixed rigid fixtures.
- Construction uses gravity/contact settling only. The settled paper and plastic folds are recorded as native reset baselines. Loose tape's reset grid is recorded from its settled mesh, and the bag's hosted engine state is captured too, preventing reset from reintroducing floating strips or an unsettled bag. No live object pose is prescribed during a task.
- The stock `yam_bimanual` is mounted at `(-0.36, -0.06, 0.74)` m on two pedestals. It can approach the nearby rack and work table; a complete manipulation/reach/payload demonstration was not requested or tested. No routine, take, or strip is supplied, per the batch instructions.
- The static-box audit finds six component intersections: four simplified window-frame corner joints, one rack-post/side-shelf junction, and one rack-post/pallet junction. These are overlaps in fixed fixture geometry, with unmodeled cut joinery; they are not free paper contacts and are retained as a geometric shortcut. The robot/rigid contact probe reports 0.00 mm penetration.
- All surface maps are procedural: `assets/kraft.png` supplies the approximate SATIA label and kraft colour; `assets/wood_final.png` supplies wood grain; `assets/concrete_final.png` supplies floor mottling. **No reference image or crop is used as a scene texture.** `ref/top_ream_mask.png` is only a comparison mask.

## Readings judged

**Remaining strict gate failure:** `wrapped_ream_4` moves 2.02 mm in 100 steps, just over the 2.00 mm rest bar. This is not accepted as a final PASS. Builds, finite state, camera aspect, object presence, reported rigid penetration, and finite-after checks pass. No Isaac Sim export/rest test was run.

Final rack gate: `run/check_final.json`.

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       ego 1280x720, fov 60 deg; clip 1920x1080
PASS  objects      all 40 named free material objects present
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
FAIL  rest         wrapped_ream_4 drifted 2.02 mm in 100 steps left alone (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

`run/material_audit.json` verifies 35 paper entities, including all four `wrapped_ream_*` shells: each has movable positive-mass particles, zero rigid bodies, and no pinned particles. Tape and the hosted bag are included in the 40-object rest gate. `run/initial_measurements.json` records all twenty new-packet feeder-containment values and four wrapper distances; all 24 task success predicates are false at the start. `run/paper_layer_gaps_mm.json` records layer separation, and `run/static_overlap_audit.json` records the separate static-box overlap audit.

Final first-frame pair and look sheet: `run/cmp_002_beside.png` and `run/cmp_002_look.png`, both opened and inspected. The photo has a broad, wrinkled closed kraft face; the render has a regular folded roof, open seam, approximate label, and exposed packet edges. Behind it, the added wooden rack replaces the dense torn-wrapper pile; the machine is more exposed and simplified. The right-hand wood table is present, but the lighting is brighter and more even than the warm/green reference. The cyan cloth key is fragmented on the look sheet, so the reported 0.16 size ratio / 0.01 IoU is not accepted as a reliable full-wrapper measurement or a successful visual match. Visual fidelity remains approximate.

Earlier diagnostics: `run/check_single_ream.json` passed with 0.00 mm reported rigid penetration and 1.19 mm maximum drift over 100 steps. `run/check_full_before_reset_fix.json` and `run/check_unstable_pile.json` exposed reset transients and the unsupported pile's failure; the latter measured 99.55 mm drift. `run/cmp_001_beside.png` and `run/cmp_001_look.png` were inspected and showed the fallen pile, so their tiny top-wrapper key was not accepted as a successful match. The final rack replaces that failed arrangement.

The contact sheet, all selected phase stills, and `ref/contact_details.jpg` were inspected. Timing anchors are in `ref/timeline.json`. The end view is moving and partly occluded, so the four-stack loading count follows the dataset notes.

## Assumptions

- White paper: 0.60 × 0.43 m, inferred from hands and table proportions; no calibrated scale was supplied. Five 8 mm visual-thickness packets per ream represent roughly 500 sheets of 80 g/m² stock. Each packet has 8 kg/m² areal density, about 2.064 kg; a ream is about 10.32 kg. These dimensions and sheet counts are assumptions.
- Kraft: 120 g/m², 0.25 mm nominal thickness, VBD bending parameter `edge_ke=8`, friction 0.55. White packets use `edge_ke=15`, friction 0.45. These effective coarse-packet values are not measurements of the real paper. Deformable self-contact uses 9 mm interaction spacing and 15 mm detection reach; the wrapper therefore has a coarse contact envelope.
- Work table: 1.08 × 0.64 m, top 0.78 m. Rack levels: 0.62, 0.74, 0.86, and 0.98 m; shelf footprint 0.88 × 0.68 m. Feeder bed top: 0.764 m; six free paper packets approximate its existing pile. Rack clearances and widened supports are stability assumptions.
- Camera: 1280 × 720, 60° vertical field of view, eye `(-0.32,-0.08,1.48)` m, looking at `(0.10,0.45,0.55)` m. Position, roll, and focal length are estimated.
- Success requires all twenty new white-paper packets in `feeder_region` and every wrapper at least 0.45 m from its corresponding top packet, held for one second. Fanning is a process requirement that the final geometric checks cannot establish. Initial predicates were measured on the final settled build; the task starts outside the feeder and is not pre-completed.
