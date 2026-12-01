# Bobby-pin display-card packing station

## What still differs from the reference

The initial tabletop arrangement is rebuilt. The person is omitted, and the YAM arms are parked outward rather than reproducing the hands' first-frame pose. The bin has straight walls and square corners instead of the reference's tapered, rounded moulding. Its stock is arranged in three loose layers rather than the dense, tangled pile. There are twelve loose cards and three finished example cards; their fanning and the total stock count are estimates. The isolated carton printing is incomplete and the original panel wear is absent. The carton contents and shipping sticker are simplified, and the foam packing box lacks its small recesses and printed papers. The card illustration is a recreation, with the print visible on both faces even though the reference initially shows a blank back.

The room is represented by a grey back panel, grey worktop, carton and packing box. The light uses a neutral overhead panel and dome. The reference's directional soft shadows, wall wear, tape residue, warm carton colour variation and glossy sleeve highlights are approximations. No task motion or take is supplied, as requested for this batch.

## Shortcuts and departures from the reference

- All 117 stock pins and 15 pins on the finished examples remain individual free rigid bodies. Their detailed U meshes use flat box collision proxies, including for contact with deformables. Those proxies fill the small U gaps. The three active task pins instead use the shipped flexible rod/cable kind on SuperDex, with actual U centreline geometry.
- The active wire is 1.1 mm in diameter with a 2.8 mm centreline gap. The two card slits are widened to 1.2 mm. These contact features and the effective 2 GPa rod modulus are assumptions; spring clamping force and insertion retention have not been calibrated.
- Paper uses `rss.paper` with CARDBOARD-derived bending and plastic hinges, 0.5 mm recorded thickness and a 0.35 mm collision radius. Every card is unpinned. The two transparent sleeves use `rss.bag`, with two sewn membrane layers, 80 micrometre recorded film thickness and a 0.4 mm contact radius. Sleeves are separated on the table for stable resting contact.
- The unmoved plastic bin, carton walls, foam box, lid, back panel and worktop are rigid fixtures. The carton is represented as rigid walls because no hand deforms it. The three retail packets inside it are free rigid proxies. No free object was fixed or removed to pass the gate.
- The YAM mount is at work-frame `(0.10, -0.50, 0.025)`, turned 90 degrees toward the work. The first home joint is parked at +1.50 rad on the left and -1.50 rad on the right to clear the phone view. The bench extends beyond the photographed area to support the bases. Side views check the mounts and nearby fixtures.
- Rigid bodies use native double-precision MuJoCo; paper uses VBD with self-contact; rods and bags use SuperDex. Paper coupling is one way and SuperDex wrench feedback to rigid mirrors is disabled. This arrangement establishes a resting scene; a future insertion's reaction forces are not validated. There are no routines, scripted object trajectories, attachments, latches, extra finger shapes or motors on props.
- `assets/openaoe019ff022_carton_ink.png` contains isolated, recoloured printing from the carton side in `ref/t000.00.jpg` (the left part of the image, approximately x=0–700). The printed face was rectified, non-ink pixels replaced with generated kraft grain, and large dark regions discarded. It is applied only to that carton wall. The card art (`assets/openaoe019ff022_card_print_landscape.png`) and shipping sticker (`assets/openaoe019ff022_shipping_label.png`) are generated locally. The final wall and unprinted carton faces use plain colours; the earlier procedural wall/kraft textures are unused. No scene photograph is projected onto a surface.
- `task.json` uses three initially false pin-to-card distance checks. These are proximity tests; they cannot prove threading or secure retention. The success description requires visual or topological verification as well.

## Readings judged

Reference: `ref/contact.jpg`, anchors at 0, 3, 6, 10, 16, 24 and 24.96 s, and `ref/contact_details.jpg`. The close-ups show repeated bobby-pin insertion across the card's long slits. Three insertion passes are inferred; the dataset's wording about wrapping one clip is not used literally.

The first colour key merged the white bin with the cards. Subsequent comparisons use the drawn, amodal `ref/pin_bin_mask.png`. The full gate in `run/final_check_100.json` named all 155 free things and passed: builds, finite, camera, objects, penetration (0.10 mm, 1 mm bar), rest (maximum 1.51 mm in 100 control steps, 2 mm bar), and finite_after. At 60 Hz, 100 steps cover 1.667 s. This reading uses the final physics and sleeve layout. A subsequent display-only save removes two background texture bindings and gives the labels unique filenames; its final build and pictures are verified separately below. No physical geometry, free-body status or material mechanics changed in that display-only save. Earlier failed stability checks were used to fix contact settings, self-contact, duplicate contact geometry and sleeve overlap, rather than accepted as valid rest behavior.

Final pictures judged: `run/cmp_007_beside.png`, `run/cmp_007_look.png` and `run/snap_006.png`. The bin reading is width 1.00×, height 1.08×, centre level horizontally and 19 px low (1.0% of the frame), IoU 0.71. The mask is amodal while the rendered stock occludes parts of the bin, so its overlap includes that difference. The final plain wall and carton sides no longer show the earlier unrelated texture-cache lettering. The final file rebuilt successfully in 188.3 s after the display-only edit; a fresh eval returned finite=True, routines=[], and no missing task names.

No take or strip exists because the batch explicitly excludes a robot routine.

## Assumptions

`ref/camera.json` explicitly says it contains intrinsics only and no per-frame poses. The phone camera uses its 1920×1080 image size, fx=735.22052 px, fy=700.00004 px, principal point (960,540), and 75.29524 degree vertical field of view. Pose and absolute scale are inferred, not supplied measurements. A 280×200×50 mm bin was assumed, and the camera pose fitted to four rim corners. This gives a camera roughly 433 mm above the grey worktop. The worktop is at world z=0.775 m on `bench_075`.

Other unsettled dimensions: display cards 75×110 mm; slits 65 mm long; pins about 60 mm long; stock pin mass 0.8 g; sleeves 115×145 mm; packing lid 330×340 mm; foam box 300×306×100 mm; carton about 456×446×370 mm. The clip provides no independent metric scale, material measurements, exact counts, hidden pin positions or card thickness. The three active pins are separated along the front of the bin instead of hidden under the searching hand.

The card's green flower, fruit, cup and “cookie” print are inferred from the contact frames. The final assembled card is still held in the clip; setting it down is outside this segment. The task therefore asks for three pins secured on that card, without inventing a placement phase.

Initial centroid distances measured with `./ctl eval` (`run/initial_state.json`) are hair_pin→display_card 0.4060 m, hair_pin_2→display_card 0.3404 m and hair_pin_3→display_card 0.2853 m. All three task thresholds are ≤0.055 m and `holds_at_start` is false. Every task object name was checked against `sim.names()`; none is missing.

Effective material parameters are also assumptions: 500 g/m² card stock, 75 g/m² film, 20 MPa film shell modulus, film mass damping 10/s, and friction coefficients 0.4 for stock/cards, 0.55 for the bin, about 0.71 for active wire and 0.3 for film. The final render uses key_intensity 1.6 and neutral ambient 1.2, chosen by eye.
