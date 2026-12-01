# egoinfinity__GX011526_83140aaf8abb

## What still differs from the reference

This is a functional scene approximation, not a close visual reconstruction. The complete untreated cycle is staged, not the already-treated bottle held in the literal first frame. The plastic bag is a flat simulated pouch and renders almost white, unlike the crumpled transparent sack. Its inventory is reduced to three loose spare pads beside it. Six separated discarded paper discs replace the dense pile. Bottle artwork, bronze cap finish, pitcher lid/handle, gloves, purple storage bin and factory wear are absent. The neutral overhead light lacks the reference's sharp glossy highlights and uneven green finish. Camera perspective is approximate; the reference has more roll and a closer work area. No human body, robot routine, take or scripted object movement is delivered, as requested.

## Shortcuts and departures from the reference

`adhesive_pad` is a shape-retaining rigid 2 mm composite disc, approximating the rubber's compliance. `release_liner` is a circular flexible paper membrane, not a rigid wafer. `liner_adhesion` has 193 actual SuperDex node bonds, each breaking at 0.05 N; a liner can peel progressively. `pad_bottle_adhesion` is the batch-prescribed initially separate snap, with explicit bottle-relative mating pose `(0,0,-0.0014,0,0,0,1)` and 8 N break force. This is a lumped adhesive assembly approximation: it can re-form and does not measure pressing force, adhesive chemistry, or whether the liner was removed before assembly. The evaluator must require BOTH mechanism goals. The prior missing-adhesion failure is addressed by explicit active peel bonds and an initially inactive assembly joint, not just pad/bottle proximity. Full peel and assembly transitions were not robot-tested.

Bottle cap remains integral because it is never operated. Selected pad is accessible beside the bag mouth rather than buried inside a full sack. Bag has no seal: the reference bag is open. Conveyor is a stationary support, not a driven belt. Robot stands on a separate plinth at the operator's side. No rigid part is fixed to the world to imitate attachment; the bottle, pad, spare pads and pitcher remain dynamic. No photograph is used as a scene texture or backdrop. The label prints are omitted.

## Readings judged

Reference: `ref/contact.jpg` covers the entire 13.2 s; phase stills and `run/phase_details.jpg` were inspected. Contact details at 2.5 s, 4 s and 7 s establish liner peel, disposal and base application. `ref/timeline.json` records the phases.

Opened both `run/cmp_001_beside.png` and `run/cmp_001_look.png`. Orange color key: size 0.81x, centre 7 px left / 73 px high, IoU 0.03. The key also selects the person's hand; these numbers are not a reliable tray metric. Visually the tray lacks worn corners and liner stock; behind it is a plain green worktop rather than the marked glossy surface. The bag and bottle detail mismatches remain substantial.

First gate: PASS builds, finite, camera (1280 x 720, 61 degrees; reference 1920 x 1080), all fifteen free objects present, penetration 0.01 mm (1 mm bar), rest 0.00 mm over 100 steps (2 mm bar), finite_after. Final rebuild and reset-based check are recorded in `run/check.json` and `run/log.jsonl`.

`run/initial_predicates.json` records `liner_adhesion=stuck`, all 193/193 bonds active, and `pad_bottle_adhesion=separate`. Liner bounds x [-0.115,-0.055], y [-0.065,-0.005], z [0.752933,0.752947] are wholly outside the disposal region. Bottle base (-0.400,0.450,0.761) is wholly outside the right-conveyor region. All four task goals are false initially. Mechanism presence and initialized bonds are verified; completed manipulation is not claimed. No strip exists because this batch excludes routines and takes.

## Assumptions

Bottle height 190 mm, maximum diameter 92 mm, mass 280 g; pad diameter 62 mm, thickness 2 mm, mass 4 g; liner radius 30 mm. Orange box inside approximately 250 x 300 mm. Sizes inferred from hand and bottle proportions, with no calibrated ruler. Worktop 750 mm high. Void-cell coordinates are metres in the world frame. The return region is x [0.03,0.40], y [0.29,0.64], z [0.755,0.97].

`rss.bag` uses a thin polymer membrane on SuperDex (0.15 mm nominal thickness, 140 g/m², 1.5 mm collision radius). `rss.sheet` with PAPER parameters supplies the liner and discarded paper; it is elastic under SuperDex, without verified permanent paper creasing. Bottles/pads/pitcher are rigid; conveyor, worktop and tray walls are static. `rss.SEAL_500HZ` couples MuJoCo rigid contact and SuperDex membranes. Liner bond strength and pad attachment force are assumed, not measured from video. Task containment does not alone enforce uprightness; upright placement remains part of the instruction and requires an evaluator orientation check if desired. Isaac export/rest has not been executed here.
