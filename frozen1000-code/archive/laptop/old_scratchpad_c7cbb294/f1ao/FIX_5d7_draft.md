# 019ff5d7 seg_2 -- FIX notes (draft, fixer1ao 2026-11-14; stages only after tape->stick deploys)
## Bag: unchanged (no widening)
Clip measurement (SLEEVE_MEASURE_5d7.md): real sleeve ~60 x 83-88 mm, real cord band ~20 x 60-65 mm beside the housing.
The twin bag (125 x 95 mm, cells (12,9)) is already larger than the source sleeve, so the conditional widening approval does not apply.
## Goal layout tweak (intent kept: "arrange its coiled tether beside it", sealed in the sleeve)
spring_cord goal = layout B (cordbeside_1ao.py): the 24 jointed cord segments packed compactly at the ring end, beside the housing.
Joint gaps 0.000 mm, housing/ring penetration 0, label 0.02 mm, cord self-overlap <= 0.12 mm (wire contact dia 1.6 mm),
assembly 77.4 x 68.9 x 15.0 mm in the 114 x 74 mm interior. No check dropped, no threshold changed, cord stays a jointed soft rod.
THREADING NOTE: the cord stays threaded through the eyelet once (Gauss linking number |Lk| = 1, link_1ao.py), but the sign
flipped from -1 (twin start) to +1 during the solve, i.e. the solver path passed the cord through the ring tube once on the way
(ring penetration peaked at 1.5 mm at homotopy step 10). The goal state is a valid single threading; it is not continuously
reachable from the start along the solver path, and a planner must not assume it is.
Device flat label up, bonded label carried rigidly with the device; bag translated onto the tray stock layer; seal closed.
Goal builder mk_5d7_goal_1ao.py (assembly centre and seal x computed, not hard-coded).
## Label
Distance check parked on tape->stick (fixer1zb); filled in when that deploys.
