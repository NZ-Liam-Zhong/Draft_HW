# Rubric applied to 10 scenes

Tiers: C = CORE, D = DETAIL, P = PROCESS. "Now" is where the check sits today: L1 = `success.checks`, L2 = `level2_checks*`. Indices are the positions in those lists. Flags are defined in RUBRIC.md.

---
## 1. egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 (VALID)
Task: pack four cartons into each of three black mailers, fold their flaps closed, stack the parcels on the right, and lay out the next empty bag.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0-3, 5-8, 10-13: carton_k in mailer_07/06/05 ≥ 0.95 (12) | L1 | C | Without names: ≥ 4 distinct cartons in each finished mailer, each ≥ 0.95 | "Packed". The notes say cartons and mailers are interchangeable. |
| L1 4, 9, 14: mailer_07/06/05 in finished_stack_region ≥ 0.9 | L1 | C | Centroid in region and ≥ 0.8 of vertices | "Stacked on the right". Film edges overhang. |
| L1 15: mailer_04 in packing_region ≥ 0.9 | L1 | C | Centroid in region and ≥ 0.8 of vertices | Named in the instruction ("lay out the next bag"). See open question 3. |
| L2 0-2: flap tip to inboard target ≤ 25 mm (×3 mailers) | L2 | **C** | Tip past the fold line and ≤ 40 mm (open state 83 mm, flap 41 mm) | "Fold flaps closed" is the closure. It went to L2 without user OK (handover: ASK USER). |

**What changes:** the three flap closures return to L1 at a looser, meaning-based limit. L1 must be re-run. The scene may flip to NOT_VALID if the goal's flaps aren't folded.
**Flags:** FLAG-W: the named carton/mailer IDs must be made permutation-invariant. The notes say the candidate was "NOT physically validated" at authoring; check that this is superseded.

---
## 2. egoinfinity__GX011141_255317012516 (VALID, provisional)
Task: fold the blue strap, put it in the clear bag, seal the flap, and place the package beside the gray package.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0: blue_strap in bag_1 ≥ 0.95 | L1 | C | ≥ 0.9 (cloth) | "Put it inside". |
| L1 1: dist(bag_1, gray_bag) ≤ 0.14 m | L1 | D | – | Same meaning as the region check ("beside"). |
| L1 2: bag_1 in finished_package_region ≥ 0.9 | L1 | C | Centroid in region and ≥ 0.8 of vertices | "Place beside the gray package". |
| L1 3: mechanism_state(bag_1_seal) == closed | L1 | C (with L2 0) | Must hold together with the flap check | Passes 3/3 while the flap sits 53 mm away, unfolded. |
| L2 0: seal_lip to seal_landing ≤ 9 mm | L2 | **C** | ≤ 20 mm and lip past the fold line (open 53 mm, flap 26.5 mm) | "Seal the flap" is the outcome. 9 mm is DETAIL-tight. |
| (unchecked) strap folded into a bundle; package parallel | – | D | – | Folding is how it fits. Parallel is cosmetic. |

**What changes:** the flap closure becomes an L1 gate at 20 mm instead of 9 mm. The released goal fails it (53 mm, never folded), so the scene becomes NOT_VALID until the goal folds the flap.
**Flags:** FLAG-W on L1 3: the seal mechanism reads "closed" with the flap open. FLAG-T: the goal lacks a folded flap.

---
## 3. egoinfinity__GX011136_48ba5de1c9ed (VALID, provisional)
Task: inspect the foot roller, seal it in the plastic bag, put the bagged roller into its carton, close the end flaps, and leave the box on the table.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0: foot_roller in cardboard_box ≥ 0.95 | L1 | C | keep | "Into the carton". |
| L1 1-3: lid / left / right flap hinge ≥ 1.45 rad | L1 | C | keep (rigid hinge, ≈ 7° from flat) | "Close the end flaps". |
| L2 0: bag_seal closed | L2 | **C** | Lip gap ≤ max(5 mm, 10% mouth) over 80%, or a validated mechanism | "Seal it inside the bag". |
| L2 1: foot_roller in plastic_bag ≥ 0.95 | L2 | **C** | ≥ 0.9 (mouth gathered over the end) | "Seal it inside the bag". |
| L2 2: plastic_bag in cardboard_box ≥ 0.9 | L2 | **C** | ≥ 0.85 of film vertices | "Bagged roller into the carton". |
| (unchecked) inspect phase | – | P | – | A pure action. |

**What changes:** three CORE checks return to L1. The restored checks fail 3/3 (the released goal leaves the bag open and unpacked), so the scene becomes NOT_VALID.
**Flags:** FLAG-T: the fixer analysis shows the 330×170 mm bag can't be folded into the 248×94×90 mm carton without a crease or ~7% extra film. That is a twin sizing or crease problem, not a tier question. This conflicts with the 11-14 "film folds = L2" ruling (open question 1).

---
## 4. egoinfinity__GX011116_745262965fe7 (VALID, provisional)
Task: open the collapsed box blank, fold and tuck both ends closed, and place the box on the left stack.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0: blank centroid to point (-0.49, 0, 0.08) < 0.12 m | L1 | D | – | Same meaning as the region check. |
| L1 1: blank in stack region ≥ 0.95 | L1 | C | keep (z-floor tweak is fine) | "Place on the left stack". |
| L2 0, 1: end0 / end1 tuck to receiving lip < 25 mm | L2 | **C** | keep 25 mm (already "end closed" level); tuck depth = D | "Tuck both ends closed". |
| L2 2: sleeve opening height > 35 mm | L2 | **C** | ≥ ~60% of design wall height, respelled | "Open the blank" (erected). |

**What changes:** today L1 passes a *flat blank lying on the pile*, so the main outcome is skipped. That breaks the hard rule. With the rubric, erected and both ends closed gate L1. The restored checks fail 3/3 (lips 91 mm off), so the scene becomes NOT_VALID.
**Flags:** FLAG-U on L2 2 (the height check has the wrong measure args). FLAG-T: the goal has no closed ends. The 25 mm limit is not over-specific; the twin is simply far from it.

---
## 5. openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193 (VALID, provisional)
Task: put the yellow flower package in the right tray, then bag and seal the purple card with its tassels.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0-2: purple_card, purple_butterflies, purple_lower_butterfly in clear_bag ≥ 0.95 | L1 | C | keep | "Bag the card". |
| L1 3-4: purple_tassel_0/1 in clear_bag ≥ 0.95 | L1 | C | ≥ 0.9 (cloth) | "With its tassels". |
| L1 5: dist(yellow_package, right_tray) ≤ 0.17 m | L1 | D | – | Same meaning as L1 6. |
| L1 6: yellow_package in tray region ≥ 0.95 | L1 | C | Centroid in region and ≥ 0.85 (film) | "Into the right tray". |
| L1 7-8: yellow_card, yellow_flower in tray region ≥ 0.95 | L1 | C | keep | The twin split the package into three parts. |
| L2 0: clear_bag_seal closed ("held above the tray while pressed") | L2 | **split** | "Mouth closed" = C (lip gap rule); "held above tray while pressing" = P | "Seal" is in the instruction. Holding is process. |

**What changes:** the mouth-closed part returns to L1. The released goal (goal_noseal, lips 30 mm open) fails it, so the scene becomes NOT_VALID until there is a closed-mouth goal.
**Flags:** FLAG-S: the clip ends during closure (open question 2). FLAG-S: the yellow package is decomposed into loose parts, and no check puts the card into the yellow sleeve. The scene asks for "parts in tray", not "package in tray".

---
## 6. egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3 (VALID, provisional)
Task: pack six eraser holders and their refills into six resealable pouches, press each closed, and put them in the white bin.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0, 5, 10, 15, 24: seal_01-04, 06 closed | L1 | C | Lip-gap rule; mechanism only if validated | "Press each pouch closed". |
| L1 1, 6, 11, 16, 20, 25: pouch_k in bin region ≥ 0.95 (×6) | L1 | C | Centroid in region and ≥ 0.85 | "In the bin". Film mouths overhang. |
| L1 2-4, 7-9 … 26-28: holder / refills in pouch ≥ 0.95 (×18) | L1 | C | keep | "Packed". |
| L2 0: seal_05 closed | L2 | **C** | Same as its five siblings | Moved only because the twin breaks it. |

**What changes:** seal_05 rejoins L1. Each run has two seal_05 joint breaks, so the scene becomes NOT_VALID until the seal fix (fxprox) lands.
**Flags:** FLAG-T on seal_05. FLAG-W: the status note says "seals not verified closed", so mechanism_state may read closed over open lips. Use the geometric (proximity) seal.

---
## 7. egoinfinity__8b05e381eb0b419486478931465e9359 (NOT_VALID)
Task: arrange the hangtag bundles in a neat row with black at far left, bind half the loose stack with the band, and put the new bundle at the left end of the white row.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0: black_bundle in far-left slot ≥ 0.99 | L1 | C | Leftmost of row and ≥ 0.9 in the row band | "Black at far left" is order. The exact slot is D. |
| L1 2-5: white_bundle_1-4 in slots ≥ 0.99 | L1 | C | In the row band ≥ 0.9, order kept; slot fill ≥ 0.99 = D | They start scattered, so "in a row" is an outcome. "Neat" is D. |
| L1 1: loose_half_a in new-bundle slot ≥ 0.99 | L1 | C | Between black and the first white, ≥ 0.9 | "At the left end of the white row". |
| L1 6: band bound to loose_half_a | L1 | C | encircles ≥ 0.9 (user dropped "tight", 11-20) | "Bind". |
| L1 7: dist(loose_half_a, loose_half_b) ≥ 0.2 m | L1 | C → respell | half_b not encircled by the band; 0.2 m = D | "Only half" means the other half is unbound. Distance is a proxy. |

**What changes:** the slot limits relax from 0.99 to 0.9 plus order. Exact slots, spacing and straightness are scored only. The status stays NOT_VALID until the band re-export (user option a).
**Flags:** FLAG-U on L1 6 (bound can't be measured on the 11-14 export). FLAG-T: banded fans don't rest in fresh exports (fxre3).

---
## 8. openaoe__raw_139350_seg_19__t0094 (VALID)
Task: spread the flower petals, press the brown center in, set the flower down, and clear the small scraps.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0: dist(flower_center, flower) ≤ 35 mm | L1 | C | ≤ center radius from the flower *particle centroid* | "Press the center in". |
| L1 1-5: scrap_k more than 0.25 m from flower | L1 | C | Outside the work-area region | "Clear the scraps". The goal is the area, not distance from the flower. |
| (unchecked) petals spread evenly | – | D | – | Cosmetic, judged visually. |
| (unchecked) glue / press | – | P | – | Adhesion isn't modelled. |

**What changes:** L1 gating stays the same. Two respellings are optional.
**Flags:** FLAG-W (mild): the 35 mm uses the rod's first-segment frame, not the flower centroid (the notes admit it).

---
## 9. eval_3 GX011574_5ebbae78be99 (NOT_VALID; package not_ready)
Task: lift the box of steel pins, pour them into the bowl feeder, and return the empty box to the stack. Checks come from the fxre5 staging `staged/doab/task_rss.json` (convert_eval from the package). The older RSS-MPM checks are listed for reference.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| fxre5 0-9: metal_pin_001-010 in bowl band, z 0.164-0.188 (24 mm) ≥ 1.0 | L1 (staged) | C | Inside the cavity: floor to rim, within the wall radius | "Into the bowl". The band rejects upright pins (goal v1 scored 1/10). |
| not converted: onTop(wooden_box, box_stack) | – | **C (missing)** | Supported by the stack, ≥ 50% footprint | "Return the box to the stack" is in the instruction. |
| not converted: robot not touching; upward contact impulse | – | generic settle rule | – | Not task-specific. |
| RSS-MPM: fill_fraction(pins in bowl) ≥ 0.9 | L1 (old) | C | – | Same meaning as fxre5 0-9. FLAG-U (MPM). Superseded by the rigid route (user, 11-20). |
| RSS-MPM: dist(box, stack) ≤ 0.105 m | L1 (old) | C | – | The box-return outcome. Carry it into the eval task. |
| RSS-MPM: upright(box) ≥ 0.97 | L1 (old) | D (C at ≤ 25° tilt) | – | "Returned" implies roughly upright. 14° is tight. |
| RSS-MPM: speed(box) ≤ 0.01 | L1 (old) | D | – | Generic at-rest. |

**What changes:** add the box-return CORE check and widen "inside" to the cavity. The scene stays NOT_VALID (package not_ready: overlap_q fails by 4 mm).
**Flags:** FLAG-W: the floor band. FLAG-S: only 10 of 64 pins are required ("one per grasp"), against "pour the pins" and "box empty" (open question 5). The CORE box-return check is missing.

---
## 10. openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068 (VALID)
Task: insert the brown lead into the terminal, tighten its screw, and twist the stripped ends of two leads together.

| Check | Now | Tier | Tolerance | Reason |
|---|---|---|---|---|
| L1 0: wire_a start ≤ 6 mm from the slot-1 point | L1 | C | Stripped end inside the slot cavity (respelling optional) | "Insert the lead". |
| L1 2: terminal_screw_1 seated | L1 | C | keep | "Tighten its screw" as an end state. |
| L2 0: terminal_screw_1 joint ≥ π/2 | L2 | P | keep | "Turned" is history. |
| L1 1: wire_a end ≤ 4 mm from wire_b end | L1 | C | ≤ 5 mm, or stripped segments in contact | "Twisted together" as an end state. The twist itself is P. |
| (unchecked) enclosure supported, parts case closed | – | D | – | Preservation. |

**What changes:** nothing.
**Flags:** FLAG-W (mild): endpoint proximity is not a twist. Accept it as the "joined" end state. Confirm that "seated" can't be set without the lead in the slot.

---
## Net effect on these 10
- **No change:** 139350, 019fd4de.
- **Limits relaxed:** 8b05e381 (slot fill to order and row band) and parts of 6dd5c6df and GX011141.
- **CORE checks restored to L1 (likely VALID → NOT_VALID until the twin or goal is fixed):** 6dd5c6df (flaps), GX011141 (flap), GX011136 (bag, seal, bag-in-box), GX011116 (erected, tucks), 019ff0a1 (mouth closed), d69e (seal_05).
- **CORE check added:** GX011574 (box return).
