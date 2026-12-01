# GX011422 twin change (fixer1ag, 2026-11-14) -- coordinator ruling: (a) bag capacity fix APPROVED; (b) box/device change NOT approved
scene.py: plastic_bag size (.23,.22) -> (.33,.30) m, at y .185 -> .188 (keeps 8 mm clear of the device AABB y<=.030); cells (30,28),
lip, film, entity protective_bag (crease rest mesh) unchanged. Footprint x .025-.37, y .038-.338: on the table, clear of device/box/cable.
Why: source t000/t006/t012 (twin ref/): the bag fully encloses the device with margin (t006: bag ~1.35x the device width) and the bagged
device goes into the product box. Twin bag 230 mm < device 241 mm (scale inferred, not calibrated) -> capacity defect (6dd5c6df precedent).
task.json: containment black_device in plastic_bag moved UNCHANGED to level2_checks_fixer2[bagged_in_box] + native_coverage_fixer2.
"user decision 2026-11-14: film folds are Level 2; bagged-in-box needs film folds (fixer analysis attached)": the carton fits the
device snugly (interior 186x246 vs device 181x241, 2.5 mm/side), so a bag 1.35x the device must fold around it inside the box
(GX011136 precedent). Level 1 keeps: device in box, cable in box, closure <= -1.45 rad; bag left unpacked.
Pipeline: film agent re-export (flat rest, full VERIFY) -> L1 goal = prior_goal rigid part (device/cable in box, closure) -> L1 -> stage.
