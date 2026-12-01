fixer1am state, 2026-11-14 ~06:00Z (hand-back). NOTHING RUNNING; l4m idle (GPU 0 MiB). Stop it if no one else needs it. F-bucket NOT_VALID rows from nv161/plan.csv. Machine rss-fix-l4m, work dir ~/rss/fixes1am.
Evaluator on l4m: Release N (doab_eval 7bc4ab57, level1 9df9422c). Shared packer: 71a8cdae until 05:38Z, then 3d017466 (fixer 1al deploy).
Every Isaac job runs under flock ~/rss/fixes/fx4f/isaac.lock (one GPU job at a time).

Tools (l4m ~/rss/fixes1am; laptop copies in scratchpad/f1am/):
- pack.sh SID TAG [GOAL] [CFG] [args]: shared packer (PACKER=... overrides the path) -> SID/TAG, pack-session L1.
- l1.sh SID GOAL OUT [N]: standalone level1 xN on SID/acc_bundle -> SID/OUT, OUT2, OUT3. l1more.sh adds runs 2 and 3.
- stage1am.sh SID GOALDIR L1PREFIX "kind" [accept]: needs SID/FIX.md; checks 3 runs pass+stable+no joint breaks; uploads VERIFY.json,
  FIX.md, goal_used.json, *.npy (top level, next to the goal), results/pack, results/level1{,_run2,_run3}, ACCEPTED.
- dump_b0d6.py OUT.json <level1 args>: level1 wrapper that dumps final bag/band points (from the t0239 L1 agent's dump_run.py).
- scratchpad/f1g/claim1am.py ID "note" [family class]: append-only queue row (flock+temp+os.replace). CLAIM_AS env sets claimed_by
  (used for "fixer1am blocked: ..." park rows).
- Each SID dir holds acc_bundle/isaac (= current NAS release, md5 checked), twin, ref_doab (from_gcp L1 agent folder).

RESULTS
ACCEPTED + released by the release agent (all goal-only; twin/isaac unchanged):
1. eb65af8a: shared packer + release_settle (p2) on the FILM rebase 9ac7fc9f. Pack L1 + 3 standalone runs: 17/17 stable. Released with 8 npys.
   Rebase onto 3d017466 (coordinator FYI): p2r gate FAIL (1 film pt in case_1); A/B showed variance, not a regression
   (old packer p2b FAIL, new p2r2 PASS). p2r2 (goal e80da799) standalone L1 x3: 17/17 stable -> fixes_staged/<sid>/results/rebase_3d017466/,
   FIX.md updated. The released goal (p2, 75c5cb55) is a fixed file, unaffected; no re-release needed.
2. 019fe16c t0239: pens moved 12 mm toward the sleeve closed end, so the seal strip joints (2 N) no longer break. 12/12 x3, seals closed. Released.
3. z140: goal mechanisms screw_*_joint = loose (row 195, fixer 1z finding). 13/13 x3 on the B+MOVE release. Released.
   Fixer2's held package was moved to fixes_staged/<sid>/_superseded_fixer2_20261113T0711Z/ (sub-folders got flattened).
4. 019fd6c0 t0249: no change; the L1 agent goal passes 6/6 x3 on the shipped bundle ddd5a432. Released.
   Worst body pile_clip_058 at 16 mm (bar 20). If a re-score flakes: settle clip_058 in the goal.
PARKED (queue rows appended, claimed_by "fixer1am blocked: ..."):
5. GX011151 (rows 265/266): FEM TetMesh pink_tube collapses (tet volume ratio 0.48) when written bent; straight control fine.
   Evaluator/exporter item. Options for the coordinator: quasi-static bend in level1 / tube as a rod / plastic coiled rest shape (twin change).
6. 84d6a129 (row 271): with fixer4f's Kabsch goal under N, the rigid inner_shell_1 <-> soft outer_case_1 snap pair blows up (shell and
   finished_case_05 thrown). Exporter soft-attachment collision/filter gap (f1zb).
7. cb12f671 (rows 272/274): wallets pass through the sleeve film (10-16 pts inside the aabb) = film-vs-rigid contact (f1zb family).
   Packer refuses (tent 0.51 mm clear, stretch 2.2): it keeps the seams flat, but a wallet fits in reality only with the seams drawn in.
   Capacity OK, no geometry change.
9. GX011507_26a25 (rows 288/289): on the shipped export the disc falls through the pouch film even when laid on top of it (L1 agent control);
   the film re-export was never accepted. Film agent / f1zb.
8. b0d62d1d (row 309, PARKED): exporter FEM-band vs particle-film contact (same family as 77a9ce61).
   GOAL DEFECT also found: after the FILM rebase each bag is a flat film ~1.6 mm apart at the centre; the L1 agent's band poses put all 12
   bands 4.5-10 mm off the film plane = outside the bags at write time, and they fell to the box floor (dump d1).
   Draft fix g1 (l4m ~/rss/fixes1am/<sid>/g1/goal.json, b0d6fix.py): bands translated onto the local film mid-plane, each bag's cluster centred.
   Packer standing:true on g1 (s1; s2 + release_settle): gate fail. Dump d2: the bands slide to the bottom seam and 41-71% of the
   vertices of 3/4 bag_1 bands end 11-14 mm beyond the film plane while the film stays put = passing through. Next, once the exporter
   contact is fixed: re-run pack s1 (cfg/<sid>.s1.json) + L1 x3.

RE-SCORES: the 4 GOAL releases (z140 05:03Z, eb65 05:21Z, 019fd6c0 05:22Z, t0239 05:24Z) were not in orch want/run at 05:54Z, so 4
targeted rows were appended to l1rs/inject.tsv (scene_id names). Check that they land in doability_l1_rerun_20261113_results.csv.
FIX QUEUE rows appended by me: 258-261 (claims eb65, t0239 new, z140, 019fd6c0), 265/266 GX011151, 271 84d6a129, 272/274 cb12f671,
273/309 b0d62d1d, 288/289 GX011507. Accepted rows (eb65, t0239, z140, 019fd6c0) were NOT given a "resolved" row; the re-score updates them.
