# openaoe__raw_150570_seg_3__t0055

## Shortcuts and departures from the reference

- **Adhesive transfer is not implemented.** The two round labels use the shipped tape material/entity lifecycle with a circular rest mesh, but are loose: `on=""`, zero bonds and zero clamps. They do not chemically stick to a carton or peel from the backing. The task's containment checks score the resulting carton arrangement; adhesion remains a qualitative condition.
- The initially hand-held labeled carton (`carton_spare`), film and dots are supported on the bench instead of suspended by the omitted human. The active carton is seated beside `carton_lower_left`, at an assumed top-centre image location (665, 430), because its full outline is hidden. Both lower cartons are present: the later frames resolve **eight cartons**, not seven.
- The graphic carton starts on its narrow face. Its top-centre anchor was moved from (535, 121) to (535, 111), approximately 6 mm away from the front carton, to leave clearance. The labeled cartons use a longer footprint inferred from their silhouettes. Closed cartons are single rigid bodies; opening flaps and carton crushing are not modeled.
- All eight cartons, the paper, film and both labels remain free. No manipulated object is fixed, kinematic, pinned, welded, latched, dragged or held by a spring. No extra finger colliders or object-joint motors were added. The standard `yam_bimanual` is mounted on the operator's side and held at its home posture. There is no routine, scripted object motion, take or strip, as requested for this batch.
- `camera_render.py` corrects the live RTX renderer's square-pixel film-back conformity: it renders the same angular frustum at 1440×1080 and resamples the simulation RGB to 1920×1080. The declared camera and segmentation retain the supplied full K. This uses no reference pixels and changes no geometry.

## What still differs from the reference

The largest visual difference is the portrait-printed paper: its artwork is an original simplified drawing rather than the photographic print. The human is absent by instruction. The clear film is flatter, its edge wrinkles are regular, and it lacks the exact heat-seal seam, hand-held fold and sharp irregular glints. The white patches lack the visible concentric rim detail.

On `cmp_008_look.png`, `carton_target` has the white printed label and kraft body, but its folded lid edges, worn corners and side printing remain simplified. `carton_graphic` carries its own photographed printed face, but its sharp cuboid edges differ from folded board. The scene behind both is actual paper, film and the carbon-pattern bench; the source also contains occluding hands. The remaining generic side graphics and small English text are procedural approximations, not transcriptions of the packaging.

Lighting uses LAB's neutral overhead panel and dome (`key_intensity=1.05`, ambient 0.45). The clip's cooler bright light from the left, directional plastic reflections, warmth and hand shadows are not reproduced. The YAM casts an additional faint shadow. No distant room is visible in the reference; unseen table edges and legs are assumed.

Only two surface-print crops from `ref/t000.00.jpg` are used as photo textures:

- `assets/carton_label_rectified.png`: the white label interior, quadrilateral (651,149), (727,157), (711,257), (635,249), placed in the labeled-carton atlas.
- `assets/carton_graphic_face.png`: the printed carton-face interior, quadrilateral (483,66), (562,50), (587,169), (511,184), placed on that carton's narrow face. The bright fold edge is excluded.

The portrait, kraft variation, other ink graphics, carbon twill and film roughness are procedural. No frame, hand, cast shadow, reflection or photographic background is projected onto scene geometry.

## Readings judged

The final build is generation 8, scene source hash `ddf3298efd`; the page is left paused in the settled initial arrangement. Final evidence:

- `ref/contact.jpg`: the whole clip at 0.8 s intervals; `ref/timeline.json` records start, contact/press, placement, smoothing, dot handling and end anchors.
- `run/contact_details.jpg`: the contact crops. `run/inventory_review.jpg` resolves the two initially occluded cartons and three completed cartons on the right.
- `run/cmp_008_beside.png` and `run/cmp_008_look.png`: final first-frame comparison, both opened and judged. Target carton: size ratio 1.021, IoU 0.819, offset [6.8, 2.6] px. Graphic carton: size ratio 0.907, IoU 0.682, offset [11.8, 8.4] px. The masks are hand-drawn full-object outlines, not fragmented color keys.
- `run/snap_003.png`: final side view, opened and judged for support, carton heights and YAM/bench clearance.
- `run/final_check.json`: the final gate, with every free object explicitly named. 100 control steps are about 1.67 simulated seconds; the 2 mm rest bar is stricter than the batch's export drift allowance. No failed gate line is accepted.

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       phone 1920x1080, fov 58 deg; clip 1920x1080
PASS  objects      all of carton_back_left, carton_graphic, carton_back, carton_diagonal, carton_front_left, carton_target, carton_lower_left, carton_spare, portrait_sheet, release_film, adhesive_dot, spare_dot are in the scene
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
PASS  rest         nothing moved more than 0.16 mm in 100 steps (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

`run/task_initial_measurements.json` records all task names present, all twelve free objects unpinned/unattached, and containment 0.0 for `carton_spare`, `carton_target` and `carton_back` in `processed_cartons`. Thus all three `holds_at_start` fields are measured false. The expected completed identities are inferred through hand occlusion; no final-state robot demonstration was requested or run. This is a live Newton gate, not an Isaac export test.

## Assumptions

The camera file supplies **intrinsics only**, explicitly no per-frame poses. The camera is fixed to the first-frame estimate despite the head-mounted phone moving in the clip. K is retained exactly: fx 1298.43738, fy 973.82806, principal point (960,540), 1920×1080, vertical FOV 58.01784°. Eye (0,-0.081,1.250) looks at (0,0,0.750). Absolute metric scale is assumed from hand/carton proportions; there is no known-size calibration marker.

| Thing | Material and physical assumption |
| --- | --- |
| Six unlabeled/graphic cartons | Free rigid closed board cartons, 46×66×24 mm; the graphic carton is pitched 90° so its height is 46 mm. Closed walls show no appreciable deformation in this segment. |
| Two white-label cartons | Free rigid cartons, 46×78×32 mm, inferred longer silhouettes. All cartons weigh an assumed 35 g and have friction 0.65; their collision proxies are boxes. |
| `release_film` | `rss.ClothSpec` membrane using modified `TAPE_MATERIAL`, 375×580 mm, nominal thickness 0.1 mm, 100 g/m², friction 0.45. This approximates the flexible polymer backing rather than rigid glazing. |
| `portrait_sheet` | `rss.paper` with PAPER, 565×540 mm, 80 g/m², nominal 0.1 mm thickness, friction 0.6. It could be coated/laminated stock; its composition is not visible. |
| `adhesive_dot`, `spare_dot` | Tape material LABEL and `EntityTape` lifecycle with a 65-vertex circular mesh, diameter 16 mm, 140 g/m², friction 0.45. Count, exact locations and thickness are partly hidden; two are represented from the visible dot handling. |
| Bench and YAM | Static 1.30×1.30 m tabletop, 50 mm thick, top z=0.750 m, four 50 mm square legs. Robot base (0,-0.490,0.752), yaw 90°, with the shipped shoulder separation and grippers. Unseen bench dimensions are assumed. |

The `void` cell makes all construction coordinates world coordinates above the floor; the workbench top is at z=0.750 m. The processed region is attached to the bench: x 0.060–0.300 m, y 0.080–0.290 m, world z 0.750–0.830 m. It is an invisible evaluation region, not an added physical marking.

Numerical collision thickness is enlarged to 0.25 mm particle radii and 0.4 mm self-contact interaction distance, with 0.8 mm detection distance. Film triangles use 3000 N/m stiffness and 0.5 bending stiffness; paper bending is 15 and label bending 0.02. Soft contact stiffness is 50,000 N/m. VBD uses eight iterations, sixteen substeps and compliant rigid contact. Film display opacity 0.10 and IOR 1.47 are visual assumptions. All other inherited preset constants and the literal placement, mass, friction, lighting and solver values in `scene.py` are assumptions, not parameters identified from this clip.
