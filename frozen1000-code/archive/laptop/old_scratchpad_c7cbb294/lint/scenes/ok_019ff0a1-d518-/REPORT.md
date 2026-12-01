# Hair accessory pouch and comb display twin

## What still differs from the reference

The first pouch rests on the counter instead of being held in the air. The person is omitted. The added robot riser occludes the near edge of the pouch in the fixed phone view. This creates a large vertical mismatch in the first-frame comparison even though the pouch, floral bow, comb, white bins, wood slatwall, rack pegs, timer, spare pink pouches and backing cards are modeled. Stock is sparse and more orderly than the reference pile; individual hair elastics, ribbon tails, small clips and exact printed logos are not reproduced. Bow lobes are curved fabric surfaces with a gathered silhouette rather than sewn, multilayer bows. The timer is boxier and the grain is procedural. The unseen under-counter structure is assumed to be a solid cabinet base rather than a reconstructed interior. Illumination is a neutral overhead panel/dome rather than the warmer shop lighting and reflections. A fixed estimated camera replaces the moving head-mounted phone. No motion or take is delivered, as required by the batch instructions.

## Shortcuts and departures from the reference

- The human-held package was moved onto a physical counter. The YAM replaces the operator and stands on a 300 mm riser at the counter's near edge. This is an added support; it meets the counter at its bottom and does not penetrate it. No object is carried by a hidden attachment, spring, scripted pose, driven joint or added finger collider. Every accessory remains free.
- The pouch mouth has no adhesive or zip closure model. Pressing it is possible, but persistent sealing is not implemented. The purple comb and paper card have no hidden fastening and must be grasped together; the model does not guarantee that the comb will remain on a vertically hung card. The task's placement checks therefore do not independently prove sealing, attachment, containment or release.
- Bags use the shipped `robosimstudio_materials.bag` sewn two-layer shell with a local geometry subclass that removes triangles for a real hanging opening. Filled pouches begin with a 21 mm arch in their upper film, leaving space for their fabric contents. The openings contact actual rods; there are no pins. A 4 mm film collision radius is deliberately thicker than real film. The hook opening is about 10 x 9.7 mm, and the paper card slot is 20 x 10 mm.
- Bows are `rss.sheet` cloth meshes and `ClothMaterialSpec`. A local subclass routes them through the shipped bag/SuperDex shell builder so the fabric can collide with its pouch in the same solver. The shell uses Young's modulus 1 MPa and Poisson ratio 0.3, not VBD's separate stretch/bend coefficients. Loose paper uses the shipped `rss.paper`/`CARDBOARD` material, with a 1 mm numerical collision radius. Combs are free rigid meshes with a box collision proxy; the visible teeth have no individual collision gaps. Fixtures and supports are rigid static slabs or posts because the clip does not move them.
- Film is 0.3 mm thick, Young's modulus 2 MPa, friction 0.6. Cloth is 0.6 mm thick. Filled and hanging pouches and the cloth shells use 20/s mass damping and 0.002 s stiffness damping; unused flat pouches keep the shipped 2/s and zero stiffness-damping defaults. Film, cloth, and card areal densities are respectively 0.10, 0.20, and 0.50 kg/m². Cloth contact radius is 1.5 mm. Friction is 0.6 on fabric/film, 0.3 on paper, 0.65 on the selected comb and 0.5 on spare combs. Selected/spare comb masses are 25/12 g. Card contact stiffness/damping are 50,000 N/m and 0.1 N·s/m; other card terms remain the shipped CARDBOARD defaults. Colors and display opacities are estimates. These unmeasured parameters prioritize a settled initial scene. Construction and runtime both use two solver substeps at 60 Hz; construction settles for 240 frames (4 simulated seconds). The VBD per-body particle-contact capacity is 2048 to retain all paper/support contacts.
- All textures are generated locally: `assets/oak.png`, `assets/floral.png`, `assets/pouch_print.png`, and `assets/card_print.png`. No texture was cropped from a reference still, and no camera projection or photographed backdrop is used.

## Readings judged

Final all-object gate: **FAIL — incomplete**, 100 control steps, with all 33 free items named. Saved as `run/check_final.json`.

```text
PASS  builds       the last rebuild landed
PASS  finite       every number in the state is finite
PASS  camera       phone 1920x1080, fov 75 deg; clip 1920x1080
PASS  objects      all of pink_bow_pouch, black_floral_bow, purple_comb_card, purple_comb, hanging_pouch_0, hanging_pouch_1, hanging_pouch_2, loose_bow_card_0, loose_bow_card_1, loose_bow_card_2, loose_bow_0, loose_bow_1, stock_card_0, stock_card_1, stock_card_2, stock_card_3, stock_card_4, stock_card_5, stock_comb_0, stock_comb_1, stock_comb_2, stock_comb_3, stock_comb_4, stock_comb_5, empty_pink_pouch_0, empty_pink_pouch_1, display_bow_0, display_bow_1, display_bow_2, bin_bow_card_0, bin_bow_card_1, bin_bow_0, bin_bow_1 are in the scene
PASS  penetration  worst overlap 0.00 mm (bar 1 mm)
FAIL  rest         stock_comb_2 drifted 10.15 mm in 100 steps left alone (bar 2 mm)
PASS  finite_after still finite after 100 steps
```

Judged the final first-frame pair `cmp_004_beside.png` and look sheet `cmp_004_look.png`, plus the side view `snap_002.png`. The pair still has the supported/held pouch mismatch, sparse stock, simplified details, and lighting differences described above.

Initial task checks were measured after reset:

| Item and target | Initial distance (m) | Threshold (m) | Holds at start |
| --- | ---: | ---: | --- |
| pink_bow_pouch → bow_hook | 0.7727 | 0.15 | false |
| black_floral_bow → bow_hook | 0.7686 | 0.20 | false |
| purple_comb_card → comb_hook | 0.6716 | 0.13 | false |
| purple_comb → comb_hook | 0.6670 | 0.15 | false |

Measurements: `run/task_start_measurements.json`. These are centroid-to-peg distances, not tests of seal chemistry or card fastening.

Read-only IK reach readings (`run/reach_reading.json`): left pouch 0.001 mm error, right bin 0.001 mm error, right comb_hook 0.000 mm error, left bow_hook 0.000 mm error. These solve locations only; no robot motion was run.

The final default 2 mm rest gate is **not met**. Spare combs move 9.99–10.15 mm and the three existing display bows move 2.93–2.97 mm. The selected pouch, its bow, the selected comb and its card move 0.07, 0.46, 1.18 and 0.06 mm respectively. All measured end displacements are below the batch's 20 mm rigid-body export limit, but that does not certify peak excursion or Isaac replay. The strict failure is retained in `run/check_strict_2mm.json`; it has not been hidden by changing the gate threshold. Scene editing stopped for the requested reporting period, so this remains an incomplete strict-gate result.

Earlier failed scenes were superseded: VBD loose bows moved 344.67 mm (`run/check_before_stability_fix.json`); after routing cloth shells to SuperDex, the later 78.87 mm comb drift exposed inconsistent construction/runtime substeps (`run/check_substep_mismatch.json`). These are superseded scenes. `cmp_001_look.png` predates the fixtures; `cmp_002_look.png` and `cmp_003_look.png` were used to correct camera scale and position and retain the resting pouch in frame. The final `cmp_004_look.png` key is truncated by the foreground riser and is not a reliable full-size silhouette: visible size ratio 0.49, center 31 px left and 404 px below the held pouch, IoU 0.00. The support-state mismatch remains. No routine, recording or strip was made.

## Assumptions

There is no ruler or stated dimension in the clip. Assumed dimensions in metres: counter 2.10 x 0.80 at a 0.75 m height; each bin 0.43 x 0.29 with a 0.125 m overall height; pouch body 0.18 x 0.155 plus a 0.03 lip; large bow 0.14 x 0.104; comb backing 0.14 x 0.18; purple comb about 0.115 x 0.085. Pegs are 0.208 m long and 7 mm in diameter at 0.674 m above the counter. The wall is at y=0.345 m. The robot base is (0,-0.30,0.30) in the work-surface frame; its riser is 0.82 x 0.16 x 0.30 m.

`ref/camera.json` explicitly says it contains intrinsics only and no per-frame poses. The phone camera uses its K exactly: fx=741.316345, fy=700.000044, cx=960, cy=540 at 1920 x 1080 (vertical FOV 75.295 degrees). Its separately reported horizontal FOV is inconsistent with K, so K takes precedence. The estimated fixed eye is (0,-0.30,1.23), looking at (0,0.25,0.77), in world metres. All friction, stiffness, thickness, density and damping values are assumptions, not measurements from the clip.

The inspected action anchors are 0, 2, 5, 8, 11, 14, 17 and 19.96 seconds. `task.json` defines closing/hanging the bow pouch followed by picking/hanging the purple comb card. Its four distance conditions must all begin false; the final measured values are recorded with the gate below. Isaac export and replay are not exercised by this live-page validation.

## Retrofit

- **`pink_bow_pouch_seal` (`rss.seal`)**: Added `rss.seal('pink_bow_pouch_seal', 'pink_bow_pouch', break_force=1.5, points=3, state='open')` to model the press-seal closure on `pink_bow_pouch`. In the first phase of the clip (`0.0s–4.8s`), the operator presses across the open upper lip of the pink pouch (`lip=0.030`, `lip_angle=0.06`) to seal the `black_floral_bow` inside before hanging the pouch on `bow_hook`. The pouch starts in `state="open"` and is checked for `mechanism_state == "closed"` in `task.json`. A `break_force` of `1.5 N` per point (`points=3`, `4.5 N` total across the seal) matches a press-seal/adhesive pouch closure and comfortably exceeds the 2 N minimum rule (the deformable cloth bow inside weighs ~0.03 N, and the rigid combs in the scene have mass `0.025 kg` for `purple_comb` and `0.012 kg` for `stock_comb_0..5`). `pink_bow_pouch` and `black_floral_bow` already run on the `superdex` bag backend in `scene.py`.
- **Other pouches (`hanging_pouch_0..2`, `empty_pink_pouch_0..1`)**: Not operated by the task (`hanging_pouch_0..2` remain hanging on the display hooks throughout the clip, and `empty_pink_pouch_0..1` remain untouched on the counter), so no seal mechanisms were added to them per the rule to join only what the task operates.
- **`purple_comb` and `purple_comb_card`**: In the clip (`10.6s–20.0s`), the operator picks up the already-assembled comb-and-card unit and hangs it on `comb_hook` without snapping, unclipping, peeling, or otherwise operating a join between the comb and its paper backing card. Furthermore, `purple_comb_card` is a deformable `rss.paper` body rather than a rigid body, so `rss.snap`/`rss.join` do not apply, and `rss.stick` is for peeling or pressing a sheet onto a rigid body (which the task does not perform). Both remain free bodies as built.
- **Hanging on `bow_hook` and `comb_hook`**: Hanging the pouch and card openings over the static display rods is geometric contact/placement through the punched header slot rather than a snap, latch, or adhesive mechanism, and is evaluated by the existing distance checks in `task.json`.
- **Verification**: Ran `./ctl check --camera phone --steps 100 --object pink_bow_pouch --object black_floral_bow --object purple_comb_card --object purple_comb`: `builds`, `finite`, `camera`, `objects`, `penetration` (0.00 mm), `rest` (max 0.06 mm drift), and `finite_after` all PASS.

