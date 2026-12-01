# fixer2j state, 2026-11-13 ~21:15Z (claim: compartment-onedge, all 6 rows claimed_by fixer2j; claim tool f2j/claim.py on laptop scratchpad)
Tools on l4h and l4g: ~/rss/fixes2/f2j/{comp_ord_prose.py (comp_ord + --map prose ordinals, per-container _view, --floor-tol), e_conv_doab.sh, l1j.sh, map_*.json}
DONE
- c65d, c780: L1 with the STAGED task_rss.json on the released bundle (NAS == staged, byte-identical): 16/16 and 10/10 stable. Released, ACCEPTED.
- c5a5: STAGED + ACCEPTED (see E/<pkg>/FIX_f2j.txt). Status row added. Release agent queued it with b646 for the 2026-11-14 08:00Z cycle.
- b646: ACCEPTED 18:09Z, not on NAS yet; the release agent confirms it is queued (same cycle).
OPEN
- e77b: NEEDS USER DECISION, see f2j/FIX_e77b.md (parts 20 mm thick vs 16 mm pile discs; the C5 row of 5 does not fit). Package E/eval_1__e77b... converted (no f2j edits yet) on l4h and l4g.
- 112768: package E/eval_1__112768... on l4g (staged == NAS). Planned:
  1. mass: only /World/asset_0006 (cardboard_box) has value-blocked centerOfMass/diagonalInertia. Apply the a176 fix (author schema fallbacks); fold in fixer 5's patch when it arrives. The doab "parts fall through / flung" may be this (the box holds part_3/4).
  2. checks: comp_ord_prose with map_1127.json (part_1/2 ordinal 5 of bin_1, view +y facing the left shelf; part_3/4 ordinal 1 of bin_2, view -y facing the right shelf; decision (A)). Caveat: bin_1's mesh is yawed 26 deg in its body frame, so the compartment AABBs overlap by ~24 mm before the shrink. Quantify the false-positive area; record it.
  3. OnTop(yellow_bin_1, left_shelf) region: the converted box forces the bin onto bin47. Planned minor tweak: origin x in shelf hull shrunk by the bin's 0.0746 half-width ([-0.523,-0.217] world), with a z window at the native |base-surface| <= 3 mm. Record it.
  4. If parts still pass through the bins: colfix (b646 precedent) on part_1..4 (+ --hullonly bins).
  5. Goal: bin_1 at (-0.509, 0.030, 0.5646) with yaw so its long axis is along y (doab goal); parts on edge or flat in the right compartments.
- Release-agent note: staged scenes that differ from NAS go through the review_json physics branch. The c5a5 BENCHMARK_STATUS has the same structure as b646 (requal_native --scene-changed).
Note: the l1j.sh summary heredoc is disabled (py3.10 f-string); read the results directly.
