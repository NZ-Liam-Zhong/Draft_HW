# Bobby-pin card packaging

## What still differs from the reference

Spring clamping of bobby pins onto paper is not modeled by the library. The scene provides six selectable pins, the backing card and a functioning pouch seal, but cannot certify the physical clipping operation. Forty separated pins replace the dense uncounted pile. The target card rests in front of the bins rather than in a person's hand. Four existing packages represent the crowded display stock. They are laid flat on four added carton shelves rather than standing upright: the upright arrangement failed the independent Isaac rest check. This is a substantial display-layout departure. No person or robot routine is supplied, as requested.

The white handled bins, blue display carton, grey paneled backdrop, brown side panel, cream counter and pink timer are reconstructed geometry. The camera is stationary; the clip's head camera moves. Surface wear, film crinkles, fine print, countertop wrinkles and exact lighting remain approximate. The renderer's neutral overhead light differs from the reference's broad, warmer illumination.

## Shortcuts and departures from the reference

- Pins are free rigid flat U shapes with three collision pieces, without springs or artificial card attachments. Card slotting and finger-level pin adjustment are omitted. The task's pin-distance checks establish proximity, not spring clamping.
- The target `packaging_bag` is a dynamic `rss.bag`. `pouch_seal` is an initially open, three-point `rss.seal`, 0.8 N break force per point. It approximates the adhesive flap as a reversible press seal. The task explicitly requires `mechanism_state == closed`; that condition is false initially.
- The four background packages are dynamic bags and paper sheets. Their pin silhouettes are printed appearance, not separate rigid pins, and their incidental mouths have no seal mechanisms. They remain outside the scored packaging task.
- Paper uses `rss.sheet` on SuperDex. Its numerical thickness is 1 mm, with 165 MPa Young modulus and 0.32 kg/m² areal mass; this approximately preserves the bending stiffness of the initially assumed 0.45 mm, 1.8 GPa card. Contact radius is 1.1 mm. Film is a 0.1 mm membrane, 1.5 mm contact radius on the target and 2.2 mm on background bags. Background bag slip regularization is 0.1 mm/s, with ordinary friction coefficient 0.3, to remove slow creep.
- The YAM bimanual robot remains mounted at the bench and starts with hands outside the bins, where it can approach the work. Bins, display carton, counter and room are static fixtures because the clip does not move them. The timer is never operated.
- All textures are generated locally: butterfly card motifs, background pin silhouettes, a carton barcode label, timer digits and film roughness. No reference photograph or crop is projected onto the scene.

## Readings judged

Inspected the full 24-frame `ref/contact.jpg` and all extracted phase frames, including insertion at 55 s, flap pressing at 59 s and display placement at 63.5 s. The visible clip shows one long pinning cycle followed by packaging, despite the dataset notes describing two cycles.

Judged final `cmp_005_beside.png` and `cmp_005_look.png`, plus `cmp_004_beside.png` and `cmp_004_look.png` for the flat shelf layout, plus `cmp_003_beside.png`, `cmp_003_look.png` and the side view `snap_002.png`, as well as earlier `cmp_001_beside.png`, `cmp_001_look.png`, `snap_001.png`, `snap_001_vs_ref.png`, `cmp_002_beside.png` and `cmp_002_look.png`. The first blue key selected only a label fragment and was rejected as a size instrument. The later mask covers the visible carton front, while render segmentation includes its walls; its final 1.90× area ratio and IoU 0.07 are occlusion-dependent and not full-object scale measurements.

Initial geometry passed the local gate (0.00 mm penetration, 0.03 mm drift over 100 steps) and strict Isaac rest/finite/USD checks (`run/isaac_initial.txt`). After display stock was added, the full gate passed penetration and finite state but found 4.59 mm maximum drift in the background stock. The correction passed the final full gate: builds, finite, camera, objects, penetration 0.00 mm, rest 1.97 mm over 100 steps (2 mm bar), and finite_after. The independent Isaac check rejected the upright stock: maximum soft motion 61–265 mm despite finite state and valid USD. Stock packages were then laid flat on separate support shelves. The flat layout passed rest at 0.38 mm over 100 steps and finite state. Its lowest shelf overlapped the carton floor by 1.50 mm; the entire shelf stack was raised 2 mm. The final rebuild landed (generation 10). The full gate PASSED: builds, finite, camera, all free objects present, penetration 0.00 mm, rest 0.38 mm over 100 steps, finite_after. Final independent Isaac result at the deadline: still running; check again in a minute.

`run/seal_probe.json` verifies the previously missing mechanism. Temporary compliant lip probes separated the mouth by 12.8 mm and pressed it back without writing mechanism state. All three points closed and stayed closed for 60 steps after probe removal: 0.081 mm maximum gap, 0.127 N maximum point load, below 0.8 N. The probes were removed and the scene reset to open. `run/seal_probe.py` documents this diagnostic; it is not a task routine. The first six-pin payload diagnostic was invalidated by diagnostic teleport synchronization: collider mirror history was not reset after inserting the test payload. Pins were ejected before the sealing phase. Corrected six-pin retention diagnostic: retained_all=False, finite=True. See run/payload_probe.json. This test does not demonstrate robotic task performance.

No take or strip was made, per the batch instruction. Final `run/initial_predicates.json` confirms: seal open; target card height 0.76293 m; selected pin/card centroid distances 112.6–129.5 mm; card-in-pouch and pouch-in-display fractions both 0; no missing task object names. All ten success checks are false at the delivered start.

## Assumptions

No physical scale was supplied. Assumed dimensions: card 115 × 78 mm; target pouch 145 × 105 mm plus a 16 mm flap; pins 55 × 5.5 × 1.4 mm, 0.7 g each; supply bins 245 mm long; display carton 255 × 210 mm. The counter is treated as a rigid work surface; its cloth-like wrinkles are not reconstructed.

Card/pin success distances are centroid distances. The height check is world-frame card centroid z ≥ 0.81 m, against a bench surface at 0.75 m, to distinguish an upright/raised package from one lying on the carton floor. `display_region` names the carton interior and space above its low front wall. Exact six-pin arrangement and spring purchase still require visual judgment. All success checks are designed to be false at the authored start.

## Lint

The upright configuration had clean lint. The flat shelf version found `rigid_overlap`: lowest shelf / carton floor, 1.5 mm. The stack was raised 2 mm. Final lint after the last physics change and before the last Isaac export: 0 errors, 0 warnings, 0 notes (`lint.json`). No finding remains.
