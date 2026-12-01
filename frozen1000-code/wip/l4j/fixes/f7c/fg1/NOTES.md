# f7c film-material fix: comparison notes for fg1 (goal rework on the real film)
Written 2026-11-15 by fixer f7c. Exporter fix = pkg6 (gs://rss-frozen1000-sync/scratch/f7c/pkg6/): real SuperDex film
(E/nu/h measured), 64 shell solver iterations, bending calibrated to that count, shells start from their built (rest) shape.
Old = live exporter (soft film: bending ~800x too low, 16 iterations). L1 = level1 check count; "u" = unstable, "bN" = N joint breaks.
Each scene: OLD vs NEW L1 (3 runs where listed), cause, and the goal checks that fail more often on NEW (count of runs).
Full per-scene table: fc_table.txt. Per-check diff (all 36 scenes): diffails.txt. Raw results: gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfcNN/.

## GOAL REWORK (worse on the real film; goal/placement authored on the soft film)
### egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2  (f7cfc08)
- L1 old 12/18 x3 -> new 9/18 x3. check ok both.
- Cause: the real (stiff) bag film no longer sags into the goal shape; bags tip (upright score 0.52-0.55 vs 0.68 old) and one
  rubber band per bag ends 75-83% inside. Isolation: same scene with 16 iterations or bending x0.12 gives 12/18 again -> it is the
  correct stiffness, not a contact bug.
- New-only fails (3/3 runs): containment:band_003/bag_1, band_006/bag_2, band_009/bag_3. (upright:bag_1..3 and bag containment
  in the region fail in BOTH arms.)
- Goal work: bag pose/upright target and band-in-bag placement for a stiff bag (bands deeper in, or bag opened wider).
### egoinfinity__77a9ce61eed145f58b82feb627697e8c  (f7cfc15)
- L1 old 8/7/8 of 12 (b1) -> new 6/5/5 (b2).
- Cause: empty bags made of real film keep their built (open) shape instead of collapsing; bands placed in them slide out.
- New-only fails: containment:source_band_04/bag_empty_2 (3/3 vs 0/3), source_band_03/bag_empty_2 (3/3 vs 0/3),
  source_band_00/bag_empty_1 (2/3 vs 1/3).
- Goal work: band placement inside bag_empty_1/2 for a stiff open bag.
### egoinfinity__bec580c84f284541a2bdf99997ce1c5b  (f7cfc18)  -- USER SAFEGUARD: VALID today, do NOT re-export before goal is redone
- L1 old 20/20 x3 stable -> new 20/20 x3 but UNSTABLE x3.
- Cause: goal bags were hand-shaped on the soft film; with the real film + real rest shape they spring back toward the built shape
  and throw case_4 3.6 cm (instability flag). All checks still pass.
- Goal work: re-settle the bag shapes in the goal on the real film so nothing is pre-stressed.
### egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8  (f7cfc02)
- L1 old 69/72/73 of 115 -> new 68/66/66 (unstable in BOTH arms).
- Cause: stiff pouch film; ties placed in pouches end outside. Also seal joints (twin seal strength) - sourced seal value in
  scratch/f7c/seals/seals.json (seal type for this scene still to be confirmed by the film agent from the clip).
- New-only fails: containment:tie_008/pouch_1 (3/3 vs 1/3), tie_027/pouch_2 (3/3 vs 0/3), tie_020/pouch_1 (2/3), plus single-run
  tie_007/009/010/015/016 in pouch_1. Full list diffails.txt.
- Goal work: tie placement inside pouch_1/pouch_2 for a stiff pouch.
### egoinfinity__GX011507_26a25e1d2475  (f7cfc07)
- L1 old 2/2/2 of 4 -> new 1/1/1. Rest check fails in both arms (pouch containment 0.34 old -> 0.52 new).
- New-only fail: containment:pouch_1/destination_crate (3/3 vs 0/3): the stiffer pouch does not fold into the crate region.
- Goal work: pouch pose in destination_crate for a stiff pouch.

## Other parked film scenes (no goal rework found)
- 6dd5c6df40c84704 (f7cfc05): old 2/19 u x3 -> new 4/19 stable x3; new rest check fails (existing_payload_07 46 mm): twin packed_film is 1 mm thick
  at shell_young 2e8 (board-like) -> twin material fix (film agent), not goal. New-only: containment:carton_11/mailer_05 (3/3); old-only mailer_06/finished_stack_region.
- d678405760db (f7cfc10): 12/15 (u in 2/3) -> 12/15 stable x3. Better.
- b0d62d1d5d9e (f7cfc17): 6 -> 8/21 (1 run). Better (new fails upright bag_1/2 + band_10/bag_3 but more checks pass overall).
- 61ffc4dcfbd0 (f7cfc13/13s): with the sourced seal (14.4 N/pt) 11/13 x3 both arms. Seal-twin re-export.
- 00be8c5b (9/15), 6899141a (16/22 x3), 91ab9c25 (14/18), cb12f671 (0/20), raw_88898040 (0/12 x3), 8c34603b (5/17 x3, felt test twin): same.
- c03acad4, 0953fb97, 45867f5c, 63eb4b3d: same with the sourced-seal test twins (see fc_table.txt).
- 84d6a129: L1 1/3 both arms (same fails); new rest check flaky (repeats running).
- raw_019ff5d7 seg_2: L1 same-or-better; isaac_check throw is flaky in BOTH arms; cord drifts ~+1.5 cm at rest on new. HOLD.
