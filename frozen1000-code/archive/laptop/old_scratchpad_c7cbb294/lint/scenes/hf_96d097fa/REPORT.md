# Printer service twin

## What still differs from the reference

The printer is a metric reconstruction from primitives, with simplified scanner, controls, lower drawers, toner compartment and office fixtures. Fine printed labels, cables, loose documents, glass jar and the exact reflected lighting are not yet reproduced. Camera matching and rest/penetration validation are in progress. No robot routine or take is requested in this batch.

## Shortcuts and departures from the reference

The paper bundle is one free rigid body, following the benchmark's single-unit handling instruction; individual sheets and manual paper jogging are omitted. Printer casing and unaffected colour cartridges are fixed; top paper drawer and front toner cover have passive physical joints. The lower drawers and cabinet fronts are not operated in this clip and remain fixed. Original YAM bimanual geometry is relocated in front of the printer on a pedestal. No object pose animation or robot routine is used. Toner cartridges have a flattened underside for stable support, an explicit geometric approximation.

Three snaps: `installed_toner_seat` (20 N), `replacement_toner_seat` (20 N, initially separate with explicit mated pose), and `cover_latch` (75 N). `printer_power` is a 3 mm spring-return latching button requiring 3.5 N. The latch represents device state; the display is a static sleeping screen and does not change electronically.

## Readings judged

Viewed the 25-frame whole-clip contact sheet and start/end images, plus drawer and toner contact frames at 35, 63, 69 and 76 seconds. Selected phases are recorded in `ref/timeline.json`. Live build and gate validation pending; this report will be updated with actual results.

## Assumptions

No measured dimensions were provided. Assumed printer width 0.60 m, depth 0.64 m and height 1.24 m; A4 paper bundle 0.210 x 0.297 x 0.024 m and 0.60 kg; toner tube diameter 72 mm, length 0.47 m, mass 0.55 kg; cabinet top height 0.94 m. Drawer travel 0.38 m; cover opening 95 degrees. Snap forces and friction are engineering estimates. All handled parts are rigid except the drawer, cover and button mechanisms. No reference-image textures are used. End-state checks intentionally require replacing cartridge identity, not merely finding any cartridge already seated. Wake then sleep requires sequence history; a final asleep state alone does not prove it happened.

## Gate result (runner)

Attempts: build, repair, fresh; kept attempt 2 (fresh).

- 0 build: local -- 1 of 22 bodies and 0 of 2 deformables failed
- 1 repair: local -- 0 of 22 bodies and 0 of 2 deformables failed
- 2 fresh: pass -- passed (strict)
