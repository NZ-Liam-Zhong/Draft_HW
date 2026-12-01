NOT SHOWN

Scene egoinfinity__00be8c5b61e74e00a2a598187f1d63e3, Isaac bundle `..._isaac`. One Level 1 run completed (the first attempt
waited its whole 10-minute window for an Isaac slot, "4 in use on this VM", and never started), so there was no budget
to iterate. It failed because of my goal construction, not because of a demonstrated scene or check defect.

## Goal (`goal.json`, built by `make_goal.py` + `relax.py`)
`prior_goal.json` could not be used as is: it referenced `bag1_goal.npy` etc., which do not exist, and it put the
cases flat on the bin floor with no bag around them. So I built bag goal shapes myself:
- closed case box measured from the USD: base x -0.026..+0.023, y +-0.0215 about the case origin (its bottom), closed
  height 0.0146 (lid mated at +0.0125); white_bin floor top taken as z = 0.7606.
- cases 1-3 at x = -0.105 / 0 / 0.105, y = 0.262, z = 0.7636, hinge 0, `case_latch_i` snapped; rings at case centre
  + 2.8 mm; `bag_seal_i` closed.
- each bag's 262 sim points (two layers split at z 0.7518) mapped onto a pillow round the case: 30 film points under
  and 30 over the case footprint, relaxed to the start edge lengths (strain -3.1 % .. +2.1 %), film above the floor.

## Start state (`start/measure_start.json`)
All 15 checks are false at the start (containments 0.0, latches separate, seals open), matching `holds_at_start: false`.

## Final run (`level1/level1_result.json`): pass false, stable false, finite true
The written bag shapes matched the goal (aligned error p95 8-10 mm) but exploded on release: goal drift p95
bag_1 0.31 m, bag_2 0.22 m, bag_3 0.25 m. Seal joints broke (bag_seal_1 closed_0, bag_seal_2 closed_0/_2), and all
three cases, lids and rings moved > 20 mm (cases thrown ~0.2 m). Film/case interpenetration at write time: 0 / 0 / 8
points. The same failure was seen on sibling scene 45867f5c (same rss.bag + case design), also NOT SHOWN.

| check | value | pass |
|---|---|---|
| ring_1 in case_1 | 1.0 | yes |
| case_1 in bag_1 | 0.0 (case thrown out of the pocket) | no |
| bag_1 in white_bin | 0.996 | yes |
| case_latch_1 == snapped | separate (rot err 12.9 deg) | no |
| bag_seal_1 == closed | open (rot err 42.5 deg, closed_0 broke) | no |
| ring_2 in case_2 | 1.0 | yes |
| case_2 in bag_2 | 0.0 | no |
| bag_2 in white_bin | 1.0 | yes |
| case_latch_2 == snapped | separate in window (snapped at end, rot err 1.5 deg) | no |
| bag_seal_2 == closed | open (rot err 31 deg, joints broke) | no |
| ring_3 in case_3 | 1.0 | yes |
| case_3 in bag_3 | 0.0 | no |
| bag_3 in white_bin | 1.0 | yes |
| case_latch_3 == snapped | separate in window (rot err 5.9 deg) | no |
| bag_seal_3 == closed | closed | yes |

Still open: whether a closed 49 x 43 x 14.6 mm case can rest stably inside this 90 x 75 mm film bag in PhysX. It
should fit geometrically (bag half-perimeter ~75 mm vs ~64 mm needed). Next step: get the bag goal shape from a
simulated, settled insertion (or relax it in Isaac with the case held fixed) instead of an offline mapping.

Files: `goal.json`, `make_goal.py`, `relax.py`, `dump.py`, `bag_{1,2,3}_{start,faces,goal}.npy`, `level1/`, `start/`.
