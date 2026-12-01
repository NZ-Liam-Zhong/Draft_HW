# RSS library / exporter backlog (2026-11-06)
Done today: buttons/switches on moving devices; rss.stick(restick=True) (deployed, retrofit lane mech1).

| # | Item | Blocks | Notes |
|---|------|--------|-------|
| 1 | Snap/join where one part is soft (gaskets, O-rings, cords unplugged, clips on paper) | ~14 delivered scenes | next candidate; extend the restick node-patch machinery |
| 2 | DEPLOYED 2026-11-07 (cable-solver coupling: rods on MuJoCo as ball-joint capsule chains + `rss.rod(attach=)`; patches 08/09, prompt 10) -- Rigid part dragged onto the soft solver by a cable jointed to it | ~10 scenes | fixed in the library; retrofits of caryx EM1-1076, 019fd4f6, 019fd9ec pass Isaac strict but await hand review of their mated seats (guard REVIEW; staged on E dev/cable/deliver, deliver with deliver_cable1107.sh --reviewed); z140 hand fix delivered (Isaac relaxed); pending backlog #3 / hand re-seat: 019fd4de, 019fe064, 019ff39f, ccc77899 (left as delivered) |
| 3 | Exporter: snaps on an articulated link move 23.8 mm in Isaac | c1026f6a | joint-frame offset in the exporter |
| 4 | SuperDex foam stand-off (settle packs pads tighter than authored) | 019fe9aa | |
| 5 | VBD per-material self-contact distance (or exporter stand-off) | 019ff123 | fan strips need 0.4 mm, stock strips 1.1 mm |
| 6 | XPBD towel goes non-finite during the export settle | 019ff276 | debug XPBD, or move towel + rings to VBD |
| 7 | Liquids: exporter lacks MPM containment (project_outside/gap) | 019feb4e (parked) | or exempt liquids from export/grain check |
| 8 | Layout rebuild (not library): interpenetrating authored layout | reka de0956b4 (parked) | rebuild, not a fix |
| 9 | Sheet-to-sheet adhesion (liner on tape, flap on bag) | ~5 scenes | needs ties across two SuperDex actors |
| 10 | Linkages (button -> chuck), seal coupling | ~7 scenes (+043d8f03: pouch zip seals slip 7 mm at rest in Isaac) | small, scene-specific |
| 11 | DEPLOYED 2026-11-06 (rss.latch), retrofit lane running -- Electronic state latch (printer/copier wake-sleep: button press toggles an awake/asleep state, screen look changes, mechanism_state check; exporter carries the state) | ~67 printer scenes (scene-maker feedback 2026-11-06) | medium: library + exporter, then a targeted retrofit lane |
| 12 | Checker quirks: resting sheet flagged not simulated | few | |
| 13 | Parked screw scenes needing modelling: 019fe9a6 (chassis), reka 46e2faf5 (lid), z095 (frames) | 3 | parked by user |
| 14 | (found 2026-11-09, E fix of Video_3292c0be13c6) `rss.rod` routed to MuJoCo ignores `nodes=`: a coiled cable is built as a straight chain from its first node (it then hangs off edges and gets thrown) | every coiled/curved rod on MuJoCo since the 11-07 cable-coupling deploy (count not yet surveyed) | likely the ball-chain builder in the cable-coupling patch takes at/along/length only; fix to follow the node polyline |
