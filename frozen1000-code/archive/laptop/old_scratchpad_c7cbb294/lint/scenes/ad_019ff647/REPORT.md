# Clothing hangtag sorting twin

## What still differs from the reference

Final emergency correction: the source pile is represented by four separated, seated seven-sheet groups, and the initially held task tag is on the clear left-front desktop. This departs from the loose pile in the clip. Paper material was restored to bending 80, damping 0.005 and friction 0.45 with 10 solver iterations; the attempted stiffer model ejected plastic pieces and was rejected. Initial paper spacing is seated at 0.45 mm increments with no construction settling. Final rebuild and gate readings supersede prior attempts.

The scene reconstructs a resting start setup. No motion routine or take was requested for this batch. The human is omitted and a YAM bimanual robot stands at the near edge, facing the sorting area. The camera is fixed at an estimated first-frame pose; the reference is a moving head-mounted phone camera.

The four sorted stacks and loose source pile contain individually simulated tags, but their hidden sheet counts and precise fanning are inferred. Tiny Chinese print, barcode values, die-cut slots and rounded corners are simplified. The pale laminated desktop, partition panels, aluminium rails and two cable grommets are built as geometry. The rail cross-sections are simplified box profiles, the grommets are simplified caps, and the synthetic wood grain has less fine detail. Partition reflections, the operator's shadows and the real lamp's direction are not reproduced exactly. Illumination uses the renderer's neutral overhead panel and dome.

## Shortcuts and departures from the reference

- The tag held in the first real frame, `tag_plastic`, is laid flat in the clear left-front work area so that the unattended scene starts at rest. The barcode task tag is laid on a clear area to the right of the source pile to avoid its loose plastic piece sliding down the pile.
- `plastic_piece` and `barcode_piece` are independent free rigid bodies resting loosely on their tags. No adhesive, tear, peel or threaded fastener mechanism is implemented. Sorting and separation remain evaluation goals for later control.
- All 60 tags use `robosimstudio_materials.paper` with a modified CARDBOARD material: freely deformable, unpinned, with plastic bending hinges. No tag is fixed or kinematic. The paper category follows the visible semi-rigid stock rather than the dataset's broad rigid label.
- Seven loose nylon cords use `robosimstudio_materials.rod`, with native SuperDex Cosserat centerlines, no anchors or holding constraints. Cords beside the right stack are simplified separate loops; they are not threaded through the tags. The small moulded stop and two removable plastic pieces are free rigid bodies. The first carrier is translucent; the second piece carries its own printed texture, leaving a plain tag when moved away.
- Slots and fine printed details are diffuse texture marks. All textures are generated locally: `assets/tag_*.png` carries approximate lettering/barcodes and `assets/ash_laminate.png` is synthetic wood grain. **No texture was cropped or projected from any reference frame.** Reference masks are measurement masks only.
- The robot and its stand replace the operator's access from the near edge; no body poses are scripted, and no manipulated object is attached, welded, pinned or driven.

## Readings judged

Reference sheet: `ref/contact.jpg`, all 24 sampled times across 21 s. Inspected anchors: `t000.00.jpg`, `t000.80.jpg`, `t003.60.jpg`, `t005.20.jpg`, `t007.80.jpg`, `t010.50.jpg`, `t012.50.jpg`, `t015.70.jpg`, `t018.50.jpg`, `t020.96.jpg`.

Early comparisons `run/cmp_001_beside.png`, `run/cmp_001_look.png`, `run/cmp_002_beside.png`, `run/cmp_002_look.png` identified the missing partition and grommets, undersized isolated fashion tag and mirrored print. The initial printed source tag had IoU 0.88 and a 6 px vertical offset; the isolated fashion tag had IoU 0.37 before its size correction. These early comparisons precede the desk-based camera revision. Complete comparison `run/cmp_003_beside.png` and `run/cmp_003_look.png` gave fashion tag size ratio 0.99, center (5 px right, 4 px low), IoU 0.85; printed source tag size ratio 0.98, 2 px low, IoU 0.87. `run/snap_001.png` was inspected from the side: the robot stands on its beam and columns, clear of the desk edge. The final Cosserat version uses the same geometry and camera.

The first 100-step check passed builds, finite, camera, objects, penetration (0.00 mm) and finite_after, but failed rest: barcode piece 31.71 mm, plastic piece 2.63 mm. Tested paper tags drifted 0.01–0.54 mm. The loose pieces were re-seated and their contact parameters changed. The complete capsule-chain attempt (`run/check_cords_before.json`) then passed penetration and finite state but failed rest, worst 120.14 mm on a right-side cord; its rod reset also returned the shared paper solver to its unsettled layout. The cords were routed to the shipped SuperDex Cosserat implementation so their reset joins the shared settled particle record. Final readings are pending this correction.

No routine, take or strip is present, as explicitly requested for this batch.

## Assumptions

- `ref/camera.json` actually contains **intrinsics only**, explicitly saying no per-frame poses are available. Supplied calibration: 1920 × 1080, fx 718.71655 px, fy 700.00004 px, principal point (960, 540), vertical FOV 75.29524°. The scene preserves those values.
- Absolute scale is not observable from the clip alone. An unobscured tag's width is assumed 60 mm. Camera orientation is estimated from parallel front/back desk edges and their perpendicular left edge; this gives a camera approximately 351.5 mm above the desktop. Its world eye is about (-0.0178, -0.0664, 1.1015) m.
- Desktop height 750 mm; reconstructed top 1.18 × 0.496 m with 30 mm thickness. The right extent is outside the frame and assumed. Work-frame origin is at world (0, 0, 0.75), x to image right, y toward the far partition, z up.
- Most tags: 60 × 110 mm; isolated printed source tag 58 × 95 mm; fashion tag 65 × 81 mm. Stack count: 7 sheets per stack, 28 loose source sheets and 4 separately named tags, total 60. Actual hidden counts cannot be determined.
- Paper stock uses nominal 500 gsm and 0.5 mm thickness; effective contact radius 0.45 mm. Resolution is 4 × 8 cells per tag. Bending stiffness 80, bending damping 0.005 and friction 0.45 are chosen for the nearly flat semi-rigid/laminated stock visible in the hands, not experimentally measured from the video. VBD uses 10 iterations. The earlier softer material allowed the loose pile's upper corners to creep more than the strict 2 mm rest limit; simply extending the settle by one second did not fix that.
- Nylon cord radius 0.45 mm, effective Young modulus 5 MPa, density 1100 kg/m³, stiffness damping 0.005 and friction coefficient 0.5 are inferred. Rod contact padding is 0.1 mm, onset threshold 0.25 mm, penalty 8e7 and friction falloff 1 mm/s. These numerical contact parameters are assumptions, not measurements.
- Plastic carriers are assumed 1.2 mm thick and 1.5 g each, with friction 0.7; the real clear carrier may be thinner. The loose stop is 5 × 6 × 3 mm and 0.15 g. Desktop friction is 0.5. Partition height 600 mm is inferred; the grommets are treated as fixed fixtures fitted into the desktop. Geometry placements are estimated by intersecting first-frame pixel rays with the work plane; `scene.py` states each inferred placement.
- Task phases are approximate because the clip starts mid-manipulation. The last second begins the next selection; success evaluates the preceding three-tag sorting cycle. Paper distance checks mean particle-centroid distance. Fine alignment and peeling quality require visual evaluation.

## Repair

Isaac Sim reported a 752.5 mm lowest-point drop for `stack_1_tag_07`. The top sheet started only 0.45 mm above the next sheet despite each sheet having a 0.45 mm contact radius: a compressed initial contact gap, identified as the likely export instability. Raised only this sheet's placement plane by 0.50 mm (from 3.20 to 3.70 mm above the desktop), giving a 0.95 mm inter-sheet gap. Its pixel placement, orientation, size, paper material and freedom remain unchanged; all other scene specifications and `task.json` are unchanged. The ray-plane placement produces less than 0.2 mm lateral adjustment.

`./ctl check --camera phone --steps 100 --object stack_1_tag_07` passes every line: builds, finite, camera, objects, penetration **0.00 mm**, rest **0.74 mm** maximum particle displacement, and finite_after. Saved in `run/repair_check.json` (log reading 15). The original placement also passed the local solver with 0.30 mm drift (`run/repair_baseline.json`); the original Isaac failure therefore was not reproduced locally, and this repair still requires the downstream PhysX recheck.

Inspected `run/cmp_006_beside.png` and `run/cmp_006_look.png`: the delivered layout and appearance are preserved, including the existing source-pile, print, background and lighting approximations described above. Comparison gives fashion-tag size ratio 0.992 / IoU 0.8482 and printed-tag size ratio 0.977 / IoU 0.9289, consistent with the previous comparison. The page is left paused at the repaired start state.

## Gate result (runner)

Attempts: build, repair, fresh; kept attempt 1 (repair).

- 0 build: local -- 0 of 19 bodies and 1 of 60 deformables failed
- 1 repair: local -- 0 of 19 bodies and 1 of 60 deformables failed
- 2 fresh: no_export -- no Isaac check report (the export or the check failed)
