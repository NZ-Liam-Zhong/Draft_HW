fixer1n state, 2026-11-13 ~22:52Z (successor: read this, then STATE_1l.md, STATE_1k.md)
Work files: scratchpad/f1n/ (claim1n.py, claim_one.py, patch_stand.py, patch_defitem.py, patch_carried.py, pack_1n4.py, pg1n.sh, l1n.sh,
  prep1n.sh, mkl2.py (seal mechanism_state -> L2 + goal_noseal), mkl2d.py (flap-seal distance a==b -> L2), stage1n.sh, pr.py, q*.sh, fix/*.FIX.md).
Ssh quoting: never put an apostrophe inside ssh '...'; write files locally + scp (FIX.md especially). Never overwrite pg1n.sh/l1n.sh while a queue runs.

CLAIMS: 28 film-bag-pouch rows -> fixer1n (25 from fixer1l + GX011141, c06c7816, 61ffc4dc) + 8c34603b (plug-snap-joint row, from fixer4g/4f
  via coordinator). Bag-specific rows are with the parallel bag fixer, now fixer 1p (a391a7326f1ff0f8e; was 1m a96409d4e26472818, then 1o ad954ebe079459e79).

PACKER: DEPLOYED isaac_pack_new.py md5 99c81933 on l4g fixes1c + l4h fixes1g (backups .bak_1n = 3ce23105). Fixer 1p told (it will rebase wrap/roll modes on it).
  Adds cfg standing, cfg carried {item: carrier} (riders may be non-bag items), and ungated: deformable non-bag items padded by restOffset,
  boxed from their points, never kinematic (base made soft cards kinematic). Regression (l4g fixes1c/reg1n.out): 449cf569 identical;
  3cf90ff gate+L1 identical, tent +0.5 mm / +1 mm (its 5 cards are soft, now padded/draped).

STAGED + ACCEPTED (1): 019feb95 (open_bag_seal -> level2_checks_fixer2[seal_closed]; L1 4/4 stable on accepted 6b9b2ce7 with goal_noseal + twin_l2).
  Status row appended (Desktop/frozen1000_fixes_status.csv via f1g/status_row.py).

QUEUES RUNNING on l4h ~/rss/fixes1g (serial; gate load < 30 / < 25). Outputs: qS.out, qT.out, qU.out, qD.out. Results land in <sid>/<run>/ (pr.py <sid>/<run>).
 qS (in order): [done 8c34603b c1, 019feb95 l2ref] 019ff5e2 pack c1 (twin_l2 + noseal goal + extra_items label), 019ff0a1 L1 l2ref (twin_l2 held_closed + noseal),
   019ff5d7 L1 l2ref (twin_l2 + noseal), c03acad4 h1 (clear 4.5 mm), 019fe1f5 c2 (stack + clear 4.5), 019fe1eb j1 (stack on soft sachet),
   bec580c8 i1 + f36866f8 i1 (carried rings; f368 twin_l2 3 seals), 39fc7ea2 g1 + 81aae g1 (standing + grid), 019fe1f5 c3, 6dd5c6df i1 (plain).
 qT: 5c4a7756 t1 (plain), b9f27076 t1 + 26552dad t1 (standing). qU (after qT): GX011141 L1 l2ref (twin_l2 flap seal -> L2), c06c7816 u1 pack.
 qD: 61ffc4dc ref-goal triage L1 still running (ref1n).
 For each PASS: standalone L1 is the l2ref run (reference-goal rows) or re-run l1n.sh on the pack goal (<sid>/<run>/goal.json) on the accepted
 bundle before staging; write FIX.md locally, scp, then stage1n.sh SID GOAL L1DIR TWINDIR accept (STAGE_INTO_EXISTING=1 where a dir exists:
 81aae, 019ff0a1), then status_row.py.

PER-ROW FINDINGS / OPEN
- 8c34603b c1: keep-length everywhere, rings carried in cases; gate: box3 3 film pts, bag4 rings film_supports_item False; L1 finds 7-14 film pts
  in each case at goal application (gate saw 0-3) + case 1.4 mm into the bottom film. Same discrepancy as c03acad4 (articulated hinged cases).
  Next: see c03acad4 h1 (clear 4.5 mm); if that fixes it, rerun 8c34603b with clear_m .0045.
- 019fe1f5 c1 (1x1x4 stack): L1 PASS but gate FAIL (2-11 film pts in packets) -> c2/c3 test clearance/drape. Do not stage a gate-failing goal.
- 019fdbd0 (59 mm hair-tie loop, 66 mm sleeve interior; source: tie 52 mm centreline + 5.6 cord, sleeve 115x85) and c1bce19b (26 mm-tall nail
  brackets, lifted tent -1.58 mm; bundle film_reexport/fixer1g 1363f336) and 019ff122: capacity/film-length limits -> coordinator.
- 019ff122: >=15 % of a soft paper bundle inside the sleeve, partial insertion, final_state says still held. Its ONLY check is the held clause:
  moving it to L2 leaves L1 empty -> coordinator decision.
- 6dd5c6df: also has flap-fold self-distance checks distance(mailer_0N, mailer_0N) on point sets 210-218 vs 158-166 -> needs a fold step after
  the pack (goal tooling like fold1i) -> coordinator.
- 81aae: chains are 25-50 mm thick lumps; standing g1 may still fail -> may need chain reshaping (coordinator).
- GX011112: NOSNAP measurement (l4g fixes1c/<sid>/nosnap): at rest without snaps, pos_err bottom 0.15 mm, top 1.36 mm (pos_tol 2 mm), stable.
  With snaps all 4 break even at 0.15 mm, so the suggested 1.5-2.3 mm mated-offset change does not match -> coordinator before any twin edit
  (mated frames are baked into the USD joints -> a change needs a film re-export).
- 019fd5ca: film agent re-exporting with all 9 bags as real film (hook fr_skinsurface.py) to film_reexport/fixer1n/<sid>/ on l4f; will message.
- 898c69ae: eval package with no RSS twin -> BLOCKED (needs the rebuild route).
- c1bce19b: film agent re-verifies once a packed goal exists (then out/).
