fixer1ac state, 2026-11-14 ~01:15Z (successor of fixer1w; read STATE_1w.md for history). Work files: scratchpad/f1ac/ (claim1ac.py,
  patch*.py, dpts.py, bbox.py, strips.py, l1sum.py). On l4h ~/rss/fixes1g: q1acA..M.sh/.out, cfg1ac_a..d/, l1n_1ac.sh (L1PY=... selects
  the level1 script), l1sum1ac.py <sid>/<run> (L1 summary), summ1w.py, strips1ac.py, bbox1ac.py, dpts1ac.py.
CLAIMS: all 17 fixer1w rows re-claimed as fixer1ac (flock, 0664). Out of scope (report to coordinator, not worked): GX011112, 019fe0df,
  019ffb05, ce2ee245, 019fdbd0(staged), 019feb95, 019ff122, 019ff5d7, 019ff5e2, GX011422, fe814b8a, 019fd5ca, GX011141(staged).
VM: l4j busy with Level 2 gap jobs (run_gap.py, load ~34) -> used l4h fixes1g only. Bundles = bucket film_reexport/out (md5 verified):
  f36866f8 97c12590, bec580c8 9068a97c, 8c34603b 20cc0dfc, 019fe1f5 95a3f961. None staged.
PACKER COPIES (l4h fixes1g; deployed isaac_pack_new.py = cd9a565b untouched):
  1ac  e59819f5 = cd9a565b + at the release re-attach every OTHER deformable written at its live shape (was: silently reset to the export
       shape -> stock bags re-relaxed under the released items = f36866f8's "constant pull", 3 s kick) + other films must settle too
  1ac2 1829caca = 1ac + every seal/stick strip pose of a packed bag written into the goal
  1ac3 73a3fc43 = 1ac2 + cfg release_settle.other_deformables "live"(default)|"start" (start: reset to export shape, not in goal)
  1ac4 102da5e9 = 1ac3 + cfg release_settle.strips_as_level1 (strips re-attached where level1 would put them for the film)
  1ac2d/1acd = diag (pen_points_diag.json)
FINDINGS:
 f36866f8: pull = release bug above (other deformables reset). With 1ac2: settles 3.0 s, speeds <1 mm/s, gate T. Deployed L1 standalone
   fails (case_1 21 mm, bag_1 creeps 3-5 cm) because level1.apply_deformable_points RE-PLACES seal strips by best fit from the export
   pose (1-7 mm off the settled strips) even when the goal poses them. Test copy ~/rss/isaac_doab/level1_1actest.py (skip strips the
   goal poses) -> a2 standalone PASS, all motion < 4 mm. Evaluator change = coordinator/release decision. Packer-only alternative 1ac4
   (strips_as_level1) FAILED: strips moved 2-7 mm at release tug the lips, gate F (8-9 film pts per case). a2 + test L1: standalone
   4/4 PASS (a2_l1t, a2_l1t2..4). CANDIDATE once level1 keeps goal-posed strips: goal ~/rss/fixes1g/f36866f8.../a2/goal.json (packer 1ac2).
 bec580c8: no frame mismatch (bundle xforms identity, world goal). Root cause: (1) packed bags at the stock bags' own level (bottom .763)
   inside the loose layer of 12 stock bags covering left_bin; (2) export stock bags not at rest (puff 38 mm; bundle isaac_check shows
   the same 33 mm); writing their puffed shapes into the goal makes a fresh L1 explode. Fix: cfg1ac_c = cases+rings +7 mm (onto the
   stock layer) + other_deformables=start (packer 1ac3): a3 gate T, standalone L1 4/5 PASS (fail: case_4 2.5 cm; in-session L1 also
   unstable on 4/5). case_4's bag straddles the stock_bag_7/8 seam -> cfg1ac_d moves case_4 to (0.6425,0.53) on stock_bag_11: queue M a4: release
   unsettled at 4 s, cases 1/2 tumble 97-147 deg, gate F. Live mode cfg1ac_e (settle 3-6 s) a5: release exploded (case_1 58 cm), gate F.
   Isolation (a2 live shapes): stock bags alone stable (2 mm), stock + packed bags stable; adding the cases explodes -> reattach with
   cases on non-export films is the trigger, not yet understood. Best so far: a3 (cfg1ac_c, start mode) 4/5 standalone. Also: old w2 goal (packer 1w2) passes standalone L1 once (x1_w2l1).
 8c34603b: bags 3/4 sit on the 6 packed_stock_bag wrappers (bin floor has room for bags 1-2 only). cfg1ac_a (bags 3/4 +8 mm): no change.
   cfg1ac_b (+8 mm, +30 mm x, wholly on wrappers): rings 4/5 now PASS gate; plastic_box_3 worse (64 film pts inside, box dropped 2 cm
   on the wrapper at release). Not solved. Next idea: other_deformables=start or hold box lower; or ask coordinator.
 019fe1f5: still held for Release L; could not confirm L is live (ledger shows only K-era deploys 23:3x). Not re-gated.
