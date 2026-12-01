# Keyboard stabilizer and keyboard cleaning twin

## What still differs from the reference

The keyboard, detached rear tray and its white switch cups, front printed membrane, cleaning brush, screwdrivers, scraper, straightedge, controller PCB, papers, bags, and repair-bench background are reconstructed. The first-frame camera uses the supplied phone intrinsics. The keyboard matched the manually drawn silhouette at IoU **0.90**, with its center **6 px low**, in `run/cmp_002_look.png`; the tray measured **0.76**, 6 px left and 5 px high. The tray segmentation excludes its separately simulated white contents, so that IoU also reflects the contents' holes in its mask.

The scene is a geometric approximation. Keyboard corners and tool handles are simpler and more angular, screwdriver shafts are shortened, the white cups are more regularly arranged, and the membrane's circuit routing is synthetic. The plastic bags use pouch topology, without shopping-bag handles. The clear rear contact film is not separately reconstructed. Chairs, cabinet, crate, distant components and the ambiguous gray bundle are coarse geometry; the gray bundle is interpreted as a closed case. Room clutter, rounded furniture details and fabric folds are simplified. Neutral overhead panel/dome illumination differs from the recording's frontal phone light, glare, warmth and hard shadows. No person is built, as requested. Head motion after the first frame is not reproduced.

No robot routine, take, or strip is supplied under the batch instructions. The delivered state is the stationary start, with task phases described in `task.json`.

## Shortcuts and departures from the reference

- **The wire rests on the front membrane, about 72 mm forward and 15 mm left of the pictured spacebar position, instead of being held in the person's fingers.** This supplies a broad physical support for unattended simulation. It remains a free elastic rod, with no anchors, latch, attachment or pose controller.
- The clear parts bag is moved 52 mm forward to keep it wholly on the bench. The white storage bag rests on the chair seat rather than balancing on its narrow back rail. Both remain free native bags.
- The brush has a small flat rear portion on its real handle to prevent rolling. Its native bristles are capsule chains rooted in the handle; its own handle has gravity, without the named-handle gravity compensation described by the toolkit's brush implementation. The fingertips retain the stock YAM geometry; the native rod constructor re-decomposes their existing meshes into convex hulls, without adding grip features.
- The keyboard is one free rigid assembly with geometrically modeled key tops and a missing-spacebar recess. Individual key travel and switch actuation are omitted. The rear tray is a separate free compound body. The white cups are independent disconnected tetrahedral pieces in one soft actor.
- The rear teal covering is native cloth held only along its top edge to the fixed rear table, with a solid cabinet-front panel behind it supplying ordinary contact support. It was moved behind the chair to remove a collision, rather than freezing the free fabric. Distant furniture, closed containers and room details are fixed fixtures because the clip does not move them.
- The native rod's segment inertias receive the same **1.5e-10 kg m²** minimum used by the native brush bristles. This avoids Newton replacing tiny steel-wire inertias with 1e-6 kg m². The wire's radius, density, free contacts and elastic joints are retained. Its final discretization uses three segments, one per straight steel section; flexibility within the long middle section is approximated by the corner joints.
- All textures are generated locally: `assets/legends.png` for key legends; `membrane_traces.png` for printed PET traces; `bench_wear.png` for bench wear; `green_paper.png` for the green paper's generic print. **No photograph crops, frame projections, shadow or reflection textures are used.**
- Dust removal and brushing coverage are not simulated or scored by an invented endpoint condition. The task file states the temporal actions and supplies two endpoint proxies; it explicitly identifies what those checks cannot establish.

## Readings judged

- Reference: `ref/contact.jpg`, with the whole clip sampled every 1.5 s. Phase anchors are `t000.00.jpg`, `t004.00.jpg`, `t007.00.jpg`, `t009.00.jpg`, `t013.00.jpg`, `t019.00.jpg`, `t028.00.jpg`, `t036.96.jpg`, and `ref/timeline.json`. Contact crops are `ref/keyboard_contact_crop.jpg` and `ref/end_contact_crop.jpg`.
- Core comparison: `run/cmp_001_beside.png` and `run/cmp_001_look.png`. Full-bench comparison before final refinements: `run/cmp_002_beside.png` and `run/cmp_002_look.png`. Both pairs and look sheets were opened and inspected.
- `run/cmp_003_beside.png` and `run/cmp_003_look.png` were also inspected: keyboard IoU 0.91, tray IoU 0.76. `run/snap_001.png` was inspected from the side; robot stands and mounting plates meet the bases and clear the worktop.
- Earlier checks passed builds, finite state, camera, object presence and penetration, but exposed wire drift and a hanging-cloth/chair collision. These were treated as bugs and revised.
- Final full-object gate: `run/final_check.json`, 100 steps, all 21 free rigid/material objects named.

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       phone 1920x1080, fov 75 deg; clip 1920x1080
PASS  objects      all of keyboard, keycap_tray, silicone_switches, stabilizer_wire, keyboard_membrane, cleaning_brush, violet_screwdriver, yellow_screwdriver, ivory_scraper, clear_screwdriver, steel_straightedge, controller_pcb, round_metal_lid, spare_phone, white_tissue, green_paper, white_label, paper_scrap, clear_parts_bag, teal_tablecloth, white_storage_bag are in the scene
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
FAIL  rest         teal_tablecloth drifted 6.74 mm in 100 steps left alone (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

- Final comparison: `run/cmp_004_beside.png` and `run/cmp_004_look.png`. Side inspection: `run/snap_001.png` (robot supports and worktop inspected before the final wire/backing refinement).
- Reset task-check measurements: `run/task_initial.json`; distances [0.23202906991248706, 0.5345503001976073] m, initial truth [False, False]. The task metadata uses these measured booleans.
- **The default 2 mm rest gate remains unresolved. The failure above is not accepted as a pass.**

At the unattended deadline, the final three-section-wire/contact-backed-cover scene had built successfully (84.6 s, same running page). The final 100-step gate was still running, so no final PASS is claimed here. The preceding measured version had zero penetration and finite state, but failed the default 2 mm rest bar: wire 7.15 mm and cover 4.21 mm; the other free objects were within the bar. The final revisions address those two objects. The queued verification will write `run/final_check.json` and replace the pending line with its actual result.

## Assumptions

The camera file explicitly contains **intrinsics only, with no camera poses**, despite the generic batch description. Its 1920×1080 calibration is fx=718.71655, fy=700.00004, cx=960, cy=540; vertical FOV is 75.29524°. A planar corner fit, saved in `ref/estimated_camera.json`, supplies the pose. The camera is approximately **239 mm above the work surface**. Absolute scale assumes a **445×155 mm** full-size keyboard and a **19 mm** key pitch; no measured object dimension was supplied. The tray is approximately **470×180 mm**, and the front membrane **430×115 mm**. The bench is approximately **1.44×0.68 m**, with its top 0.75 m above the floor. Those dimensions and the unseen room depths are assumptions, not recovered metric measurements.

Materials: the stabilizer is a **0.65 mm-radius steel elastic rod**, density 7800 kg/m³; the PET membrane uses native **cloth membrane** physics, 0.3 mm nominal thickness; the white pieces are assumed **silicone switch cups**, using native **soft FEM**, E=0.4 MPa and density 1100 kg/m³. They could instead be harder plastic parts; the clip does not settle that distinction. The brush uses the native **brush** material with flexible nylon rod-chain bristles. Papers use native **paper**; both plastic bags use native **bag** with self-contact; the rear cover uses stiff native **cloth** as an approximation to vinyl-coated fabric. Masses, friction, stiffness and damping are unmeasured estimates. Silicone-collider SDF resolution is 1.5 mm. All particle objects share one 40-frame, 4-substep settling schedule.

The stock `yam_bimanual` is rotated to approach from the near edge, with shoulders at x≈±0.31 m. Separate stands and 22 mm mounting plates support it outside the table footprint. It is parked where its arms can reach the work, without reproducing the person's pose. The task schema's `cable` material value covers the native rod wire and brush bristles because it has no `brush` entry. Phase boundaries, especially the transition from wire to keyboard brushing around 19–27 s, are approximate. Isaac Sim's later export check is not run here; the local gate steps the native scene for 100 steps, approximately 1.67 s.
