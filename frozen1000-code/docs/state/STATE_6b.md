# fixer6b state (2026-11-14 ~02:00Z). VMs: l4h (~/rss/fixes6/<sid>) and l4m (~/rss/fixes/fx6b/<sid>). Tools: scratchpad fx6b/ + fx6/.
Predecessor notes: fx6/STATE_6.md (all of it still applies).

## Tools (fx6b/)
- claim6b.py: claims rows as fixer6b. appendq.py: append-only queue row (flock, temp file, os.replace).
- gen1116.py: GX011116 erect-box goal generator. Copy on l4h exp/.
- gen063.py: 063f1648 goal/task/cfg generator. Copy on l4m ~/rss/fixes/fx6b/.
- e3rows.py: L2 moves for EM1-0770, EM1-0796 and Video_206a. Copy on l4h fixes6/.
- Diffs sent to owners: usd_export_clamp.diff (fixer 1z) and doab_eval_plane_offset.diff (evaluator).
- Staging: fx6 run6.sh / stage6.py / up6.sh (agent field "fixer6"; set to fixer6b when staging).

## GX011116 (l4h fixes6/egoinfinity__GX011116_745262965fe7/exp)
- Roundtrip gate (RT rc=1) on out_s0: the settle-0 export writes the left finger joint state/target at 0.047502 against upperLimit 0.0475.
  - MuJoCo then throws the fingers 24.8 mm (rest drift 0.0248 > 0.02).
- Fix = clamp q/target into the joint limits in rss_isaac_export/usd_export.py (base 61ec8ea4).
  - Overlay test (ovl_clamp -> out_s0c, scene.usda a76f334e): export ok, RT ok (4e-7), Isaac STRICT x3 (stock 88 mm < 0.1 tol; RSS build noise vs out_s0 79 mm), grain ok.
  - Fixer 1z ACCEPTED it and deploys right after its screw exporter (01271686). It sends the md5.
  - Fixer 1z said: HOLD staging until then and re-export through the deployed exporter (--settle 0). No overlay build.
- Check 2: K cannot measure "along the broad_bottom normal".
  - New height method plane_offset (a_set broad_top, b_set broad_bottom) was ACCEPTED by the evaluator a61367a into Release N, written as proposed.
  - Start reads 1.6 mm; a centroid distance would read 61 mm (passes a flat sleeve).
  - New check 2: {"measure":"height","args":{"a":"cardboard_blank_1","b":"cardboard_blank_1","method":"plane_offset","a_set":"broad_top","b_set":"broad_bottom"},"op":">","value":0.035,...}. Waits on the N md5.
- Goal: gen1116.py -> exp/goal_g1 (blank_usd.npz from out_s0c; USD point order == net order == rest shape).
  - Edge lengths kept (2.6e-9). 0 vertex pairs < 1.2 mm.
  - Analytic readings: c0/c1 21.9 mm (< 25), c2 plane 53.9 mm, c3 11 mm. Box on the pile, bottom at z 0.0415 (pile top 0.0395).
  - Construction:
    - The long flap folds only on mesh rows. The wall is 48.1 mm, then a 9.6 mm angled band, then the tip under the opposite panel, 0.75 mm below it.
    - The short opposite flap folds down OUTSIDE the wall, 12 deg short of 90. Geometry forces this: the tip must pass under that panel's edge.
    - The dust flaps are over-folded 20 deg inward.
  - Risk: the end wall cannot over-fold (the side-wall edges block it), so its ~14 deg springback is held only by the tuck. The tip set has a 3 mm margin. Empirical L1.
- Next, after crease_runtime (fixer 7b/1z md5s) + the usd_export clamp + Release N:
  1. Re-export --settle 0 with the deployed exporter, then the gates.
  2. Regenerate the goal (blank_usd from the new export).
  3. Goal JSON {"deformable_points": {"cardboard_blank_1": {"file": "cardboard_blank_1_goal.npy", "frame": "world"}}}.
  4. Task change (check 2 plane_offset; checks 0/1 already alias particle_set_a/_b).
  5. L1 x2 + start. Then stage with VERIFY per_scene_export_override {settle: 0, why: see STATE_6}.
  - If the tucks spring out: report the numbers to the coordinator. No interlock.

## 063f1648 wallets/mailers (l4m ~/rss/fixes/fx6b/egoinfinity__063f1648ccfb4da4b8e02acc91acf566)
- Superseding claim row appended (fixer6b).
- Prior goal: wallets dropped on top of flat mailers -> went through the films (NOT SHOWN). The goal was wrong.
- Task: +14 checks containment(wallet_i, mailer_i) >= 1.0. This is the K bag-pocket test: the wallet's centre is between the films, no film runs through it, and the film supports it.
- Goal: mailers stacked flat on the runner/right region at a 28 mm pitch. Each wallet is yawed 90 deg so it lies along the 0.28 m bag interior.
  - Packed by the deployed packer fx4h/isaac_pack_b911.py under fx4f/isaac.lock (pack.sh).
  - pack1/pack2: tent 1.6 mm clear of the NEXT bag's wallet (the inter-bag pitch limits it, not clear_m) -> pack3: pitch 29 mm, default clearance (running ~02:35Z).
  - If the start pile top exceeds the z_range 1.15 after settle: minor region tweak z max 1.20 (record it), or compaction handles it.
- After the pack gate + L1 pass: stage (fin4h-style: VERIFY, FIX.md, npys + goal_used). Then re-score after Release M via l1rs inject.
  - Note: mailer folds ("fold its opening closed") are not checked; film folds are L2 (user decision).

## Three ignored-args rows (claimed fixer6b; l4h fixes6/<sid>)
- caryx__EM1-0770: c3/c4 'after' -> L2 unchanged (level2_checks_fixer2); L1 keeps the static forms.
- caryx__EM1-0796: c0/c1/c5 (any_past_interval) and c2-c4 (require_open_then_place) -> L2 unchanged. L1 keeps the c2/c3/c4 terminal states and c6.
  - c3 surface_offset_b 0.01 -> point_b [0,0,0.01] in the tabletop frame (tabletop top: half z 0.010), absolute kept.
- egoinfinity__Video_206a839b8614: c4 visited_range -> L2 unchanged; L1 keeps q >= -0.008. c0/c5 sequence unchanged (evaluator defers them).
- DONE 02:20Z: all three staged ACCEPTED (stage6b.py/up6b.sh on l4h; L1 r2/r3 PASS, start agrees); status rows + queue resolved; release agent told.
  - Video_206a RELEASED (task.json); injected into l1rs inject.tsv.
  - EM1-0770/EM1-0796 HELD by the release agent for a COORDINATOR decision: every remaining L1 check holds at the start (L1 trivially satisfied; meaning is all L2).

## Re-scores
- 8256 / GX011187 / 019fd53f t0201 / GX011579: all in l1rs orch "want" on the released md5s (queued 19:2x-19:46 EST). Results are not in yet. Nothing to do.
- GX011566 + EM1-0316: wait for Release M (EM1-0316 staged tweak ready, l4h fixes6/caryx__EM1-0316).

## raw_df2bca5499d8
- The pose-map rebuild (pm_df2b.sh, 5400 s limit, DOAB_NO_WARM=1) started ~01:15Z. Next: pm.log "PM <s> <err>".
- BUILT (2294 s, 204 entries). L1 r3 on the real map: FAIL. The ambiguous clip links (upper/lower at the same origin) resolve to 'upper' for clips 1/3, and those clips end 0.16/0.11 m off.
  - Evaluator fixed it in Release N (doab_eval e72315cd staged: an ambiguous same-articulation tie -> the articulation parent). Their test: pass, stable.
  - After N deploys: re-run L1 x2 + start (DOAB_NO_WARM=1), stage twin_info.json as the twin-file fix, release, inject.

## UPDATE ~03:20Z (handback)
- RELEASED: Video_206a task.json (and injected into l1rs).
- STAGED ACCEPTED, release pending:
  - EM1-0316 (mode volume, M)
  - 20747e74 (fixer4b user decision, verified on M)
  - 063f1648 __fixer6b (M, 42/42 x2). fixer4g's 11-13 K package exists too; the release agent picks one.
  - EM1-0770 and EM1-0796 v2 (L2 copies converted at L2g's request). Both HELD by the release agent for a COORDINATOR decision: every remaining L1 check holds at the start.
- BLOCKED:
  - GX011116 needs three deploys: crease_runtime (fixer 7b/1z md5s), the usd_export clamp (fixer 1z, after 01271686) and Release N (plane_offset). Next steps are above.
  - raw_df2bca waits on Release N (the articulation-tie fix e72315cd staged). Then L1 x2 + start with DOAB_NO_WARM=1 on staged_twin (twin_info.json, 2294 s map), stage twin_info.json, release, inject.
- Unchanged parked items from STATE_6: 8b05e381/raw_7543/GX011574 (fixer 7 deploys), z095, GX011127, fc14daef. GX011566 is being re-scored by the evaluator on M.
- Note: fixer 6's claim/resolve helpers write claimed_by in place (fixer 6 precedent). New rows were appended (063f1648).

## UPDATE ~02:35Z (second handback)
- Coordinator: EM1-0770/0796 v1 RELEASED as ROUND-TRIP; the fix queue is APPEND-ONLY from now on (including claims and resolutions). Use fx6b/appendq.py only; claim6b.py and resolve6.py are retired.
- EM1-0796 v2 (L2 copies point_b) staged at fixes_staged/caryx__EM1-0796__v2 (DIFF vs NAS 990d8c50 -> 9ec7f137).
- 20747e74 re-staged in E layout (local l4m ~/rss/fixes/fx6b/E20747; everify20747.py). RELEASED (E-RETROFIT row 21:27 EST) and injected into l1rs.
- Still waiting on deploys (checked 02:30Z: doab_eval 9187b244 = M, usd_export 61ec8ea4, no crease_runtime.py). Owners will message the md5s:
  - fixer 1z: clamp (after 01271686)
  - fixer 7b/1z: crease_runtime + level1 hook
  - evaluator: Release N
- Then GX011116 and raw_df2bca per the steps above.

## UPDATE ~03:35Z
- Release N live (doab_eval 7bc4ab57, level1 9df9422c, measure_start 85838bd0, twin_info 8b7a634c).
- raw_df2bca: L1 n1/n2 PASS 6/6 on N, start agrees. Staged ACCEPTED (twin_info.json 60fcdcce); queue row appended; release agent told. After release: inject into l1rs.
- GX011116: N is done (plane_offset). Still waiting on the clamp (fixer 1z) and crease_runtime (fixer 7b/1z). At 03:15Z usd_export was still 61ec8ea4 and crease_runtime.py was absent.
- 03:40Z raw_df2bca RELEASED (TWINFILES, twin_info 60fcdcce on the NAS); injected into l1rs (DOAB_NO_WARM=1).
- 03:45Z fixer 1z: screw exporter deployed (usd_export 01271686, roundtrip 3f7e7c80). Clamp rebased (candidate bc00902d) is in comparison on l4h; deploy in ~2.5 h (~06:15Z); md5 by message. GX011116 waits on the clamp + crease_runtime.
- 04:20Z z095: re-exported fixer2 twin with the deployed screw exporter 01271686; gates ok; L1 22/22 x2 on N; start agrees. Staged ACCEPTED fixes_staged/<sid>__fixer6b; release agent told; queue row appended. After release: inject into l1rs. Other screw-exporter waits (ba0295/019fe5ee = fixer 3d, 74b66 = fixer 2n) are not mine; fixer 1z already re-exported them and is notifying their owners.
- 05:15Z coordinator rows:
  - 019ff07c: staged files uploaded from l4m and RELEASED by the release agent.
  - 9eb78310: re-staged as a second E release (shipped = live NAS, holds_at_start annotated, L1 7/7 + start 7/7 on N); ACCEPTED; release agent told.
  - GX011440: md5s match the NAS; on N, L1 2/3 (n1 flicker of bracket containment in the hold window). ACCEPTED NOT re-confirmed; reported.
- 06:05Z GX011440: option c done; goal re-pack 6/6 on N; staged __fixer6b ACCEPTED; release agent told. GX011116: re-exported on usd_export b55b3531 (clamp), roundtrip ok; Isaac checks rerun (ic1116.sh, ic2.status); crease still pending from fixer 1zb.
- 06:10Z GX011116 out_d (usd_export b55b3531, settle 0; scene.usda 4c637cc9): roundtrip ok (4e-7), Isaac STRICT x3 (stock 90.7 mm < 0.1 tol, blank 38 mm), grain ok. Ready for goal + L1 once crease deploys (rebuild blank_usd.npz from out_d first).
- GX011440 goal RELEASED (96af7ff2/d953ed75); injected into l1rs.
