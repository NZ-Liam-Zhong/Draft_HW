# GX011422 fix (fixer1ag, 2026-11-14)
Row: "The clear bag cannot hold the black device." (L1 SCENE DEFECT, re-score 2026-11-13: device 181x241x30 mm vs bag 230x220 mm.)
Coordinator rulings:
(a) APPROVED, capacity geometry fix (6dd5c6df precedent): plastic_bag 0.23x0.22 -> 0.33x0.30 m (start y .185 -> .188; cells, film,
    entity unchanged). Source frames (twin ref/): t000.00 (empty bag held up beside the device), t006.40 (the bag encloses the whole
    device with margin, bag width ~1.35x the device), t012.00 (the bagged device goes into the product box). Twin scale was inferred.
(b) NOT approved: box and device unchanged (source: the carton fits the device snugly).
Level 2 move: containment(black_device, plastic_bag) >= 0.9 moved UNCHANGED to task.json level2_checks_fixer2[bagged_in_box] +
native_coverage_fixer2. "user decision 2026-11-14: film folds are Level 2; bagged-in-box needs film folds (fixer analysis attached)":
a bag 1.35x the device folded around it in a carton with 2.5 mm/side clearance (interior 186x246 vs device 181x241) is a film-folded
state (GX011136 precedent).
Level 1 (rigid part, bag left unpacked at its start): device in box, cable in box, box closure <= -1.45 rad.
Film re-export of the changed twin: out/<sid>/isaac scene.usda 7ec8523e, ACCEPTED (VERIFY all gates; rest: 0 bodies over tol,
max rigid drift 0.02 mm; bag peak point motion 46.6 mm within deformable tolerance).
Goal: the doability L1 prior goal (device + coiled cable in the box, closure -90 deg, tabs folded; no bag pose).
