# Six eraser sets packing twin

## What still differs from the reference
All principal object groups are present. Existing bin packs lack rigid contents and their closed seal mechanisms. The supply heap has 15 total empty pouches (six targets plus nine extras), an estimated count. Printed art, cover wrinkles, tray corner radii and carton print differ. The white paper is insufficiently folded. Holders number 12 versus an estimated 14 visible. Camera remains too wide and the robot appears at the upper corners. Artwork is an authored approximation; no reference pixels are used. No routine is required by this batch.

## Shortcuts and departures from the reference
No scripted object motion. Holders have detailed barrel/collar/clip visual meshes and flat band collision proxies for stable contact. Tray is made of fixed slabs because it stays in place. Film collision thickness exceeds actual film thickness. The robot replaces the person, with its bases at the near edge.

## Readings judged
Task description saved at the first build. Judged cmp_001_beside.png / cmp_001_look.png and cmp_002_beside.png / cmp_002_look.png. Latest full check: builds, finite, camera, objects, penetration (0.00 mm), finite_after PASS. Rest FAIL: blue_wall_cover 96.50 mm, blue_table_cover 7.32 mm, carton_03 2.57 mm, carton_05 2.36 mm, spare_pouch_06 2.17 mm over 100 steps; final correction pending. All holders <=0.42 mm. Six seals measured open; all target pouches outside bin, so task goals are false initially. Isaac check started, result pending.

## Assumptions
Holder length 110 mm, pouch 175 by 105 mm, tray 274 by 410 mm. Film: 80 micrometre polyethylene, Young modulus 200 MPa, 74 g/m², SuperDex rss.bag with self-contact. Six seals, seal_01 ... seal_06, 1.5 N per point, initially open. Blue cover: nonwoven cloth rss.sheet. One holder and two refills per target pouch inferred from the contact views. All loose objects remain dynamic.

## Lint
Latest lint: soft_gap ERROR, blue_table_cover / folded_white_paper 0.70 mm; authored gap increased in the final correction; the attempted domain-specific VBD spacing override was rejected as a third solver island and was removed. INFO rigid_in_soft: carton_01/02 1.3 mm into cover. INFO soft_contact_large at 1.1 mm on six bags. Final lint and direct deformable-point speed measurement are in progress. No independent Isaac PASS is available yet.

Final-support assumption: the blue wall covering is mounted around its perimeter, as a wall protective sheet, rather than hanging freely from only its top. The table cover remains free. The bag shell modulus is unchanged at 200 MPa. Bags use SuperDex; rigid props and cloth use VBD, robot MuJoCo. The SuperDex feedback velocity cap is 0.1 m/s to avoid extreme impulses into lightweight props. No robot routine or take was created, per batch instructions.

## Repair
The delivered Isaac rest test failed for carton_02 (411.61 mm) and carton_04 (157.27 mm). A fresh live check from reset reproduced instability: carton_04 moved 767.08 mm in 100 steps (run/check_before_repair.json). The outer column was centred at x=612 mm: its 630 mm outer edge overhung the table (620 mm), and its centre was outside the blue cover (610 mm). Bottom cartons also intersected the cover by 1.3 mm at their authored start.

Re-seated carton_01 ... carton_12 together, preserving the two-column, six-layer stack: x decreased by 20 mm for the inner column and 18 mm for the outer column, and z increased by 2.6 mm. This leaves 8 mm of table beyond the outer column and 2 mm between the inner column and bin wall; the bottom starts above the cloth contact envelope. Dimensions, appearance, mass (30 g each), friction (0.5), materials and all free-body states are unchanged. Nothing was removed, fixed or softened. The inner column also spans two rows of the existing cloth contact mesh; the first attempted position only spanned one off-centre row and tipped.

All twelve cartons PASS builds, finite, camera, objects, penetration (0.00 mm), rest (maximum 1.80 mm in 100 steps; 2 mm bar), and finite_after: run/check_repair_cartons.json. Visual comparison inspected: cmp_004_beside.png and cmp_004_look.png preserve the existing layout and appearance apart from the small carton re-seating. Final lint has 0 errors and 0 warnings; its sole INFO soft_contact_large concerns the unchanged supply pouches (1.1 mm contact radius). The two originally failing cartons also PASS from the reset start: carton_02 0.36 mm, carton_04 1.71 mm over 100 steps, penetration 0.00 mm and finite_after PASS (run/check_repair_reset.json). The side inspection run/snap_001.png confirms both columns rest on the covered table. Independent Isaac/PhysX verification PASS after 1.5 s: all 52 measured rigid bodies and all 24 deformables pass, all six mechanisms pass, finite state, zero rest or start-pose failures. Maximum rigid drift is 2.20 mm (carton_02); maximum start-pose error is 0.122 mm. USD validation and round-trip check also PASS. Evidence: run/isaac_repair/isaac_check.json, validation.json and roundtrip.json. The scene is left paused at its reset start.

## Gate result (runner)

Attempts: build, repair; kept attempt 1 (repair).

- 0 build: local -- 2 of 52 bodies and 0 of 24 deformables failed
- 1 repair: pass -- passed (strict)
