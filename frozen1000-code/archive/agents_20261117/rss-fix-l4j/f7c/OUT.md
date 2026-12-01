## 2026-11-14 08:43Z f7c resumed on l4g: fair A/B in progress
- l4k half of the A/B (18 scenes) cannot be checked from here; re-queued on l4g, parked scenes first, 2 lanes. ETA ~13:30Z.
- First fair results (same twin, same env, old vs new exporter): 84d6a129 same (rest check passes on both; the earlier
  failure was an env mismatch), 91ab9c25 better (L1 13->14/18, now stable), 39fc7ea2 worse (L1 72->63/115; old was
  unstable, new stable with 4 seal breaks). 39fc7ea2 gets 3x repeats before any verdict. Nothing deployed or requested yet.

## 2026-11-14T09:06Z candidate uploaded; A/B moved to 5 parallel lanes on l4g
- Uploaded (inbox 09:02Z) to gs://rss-frozen1000-sync/scratch/f7c/candidate/: usd_export.pipe_fx7c.py (md5 982bc5537d91047e4ef1caba99aa3148,
  drop-in for rss_isaac_export/usd_export.py of film pipe 6927dc60; the only file that differs), usd_export.live_fx7c.py
  (md5 4ad30449271fc4c1b07c505d24432bbe, base live 01271686), MD5SUMS, README.txt. NOT yet approved for deploy: fair A/B not finished.
- A/B: all remaining scenes (parked first) in one shared queue with claim locks, 5 lanes + 1 finishing scene on l4g. l4k lanes abandoned.
  7/36 scenes done. Note: l4g has ONE L4 GPU (already 100% busy), so more lanes give less than linear speed-up. ETA ~11:00Z.

## 2026-11-14T09:12Z 6dd5c6df regresses under the fair A/B (investigating)
- Parked scene 6dd5c6df: rest check ok -> FAIL with the new material. All 7 film parcels slide 15-22 cm sideways (they do not
  drop) and carry their payloads (worst 0.39 m). L1 2/19 -> 4/19. Env RSS_FR_REST_BEND=flat.
- Suspected cause: the calibrated bending is about 800x the old value (4.4e7 vs 5.5e4). With flat rest angles, it pries the
  closed parcels open, which is the same mechanism as the bec580c8 puff. Testing the rest-shape opt-in (RSS_SUPERDEX_SHELL_REST=1)
  on this scene now. A/B so far (7/36): 1 BETTER, 3 same, 3 WORSE (39fc7ea2, b9f27076 L1 12->6/18, 6dd5c6df).
  Not deployable yet.

## 2026-11-14T09:21Z DECISION needed: the rest-shape opt-in mostly fixes 6dd5c6df
- 6dd5c6df, new material + RSS_SUPERDEX_SHELL_REST=1 (restShapeDefault): worst payload drift 390 -> 42 mm (old exporter 22 mm).
  Bodies over the rest tolerance 7 -> 1 (existing_payload_07). Deformables ok. Parcel peaks 28-96 mm (old exporter 9-49 mm).
  The rest check still FAILS on that one body. L1 for this variant is running.
- This confirms the mechanism: the calibrated (much stiffer) bending combined with flat rest angles pries the closed parcels open.
  But restShapeDefault is known to throw packed cases on bec580c8 (seam dihedral wrap near 180 deg).
- Options:
  A) Ship the material fix with rest shape chosen PER SCENE by A/B (RSS_SUPERDEX_SHELL_REST=1 in that scene's export env).
     The film agent sets the env per scene at re-export. No new mechanism. Scenes that fail both ways stay parked.
  B) Make rest shape the default for SuperDex shells, after first fixing the seam-pair rest angles (explicit
     omniphysics:restBendAngles on seam pairs, away from +-180). This is new modelling work, roughly half a day plus a new A/B.
  C) Hold the whole fix until B is done.
- Recommendation: A now, B as the follow-up. For every WORSE scene in the A/B I will also run the newx+rest variant, then
  propose a per-scene env table. I'm proceeding with that measurement (no code change). The deploy waits on your answer.

## 2026-11-14T09:40Z A/B interim: 9 of 33 scenes done, not clean yet
- Tally (cmp_ab_report.py): BETTER 1 (91ab9c25), same 3 (84d6a129, 6899141a, 019ff5d7), WORSE 5 (39fc7ea2, 45867f5c, 6dd5c6df, GX011507_26a25, b9f27076).
- 6dd5c6df with rest-shape opt-in: L1 4/19, stable (old 2/19, newx 4/19), rest drift 390->42 mm. So opt-in fixes the rest failure without losing L1.
- Several WORSE results are single L1 runs. ab2.sh (2 more runs per side) will run on every WORSE scene once the lanes finish, to separate noise from real regressions. No REQUEST to 1zb until that's done.
- Still waiting on the coordinator for the 09:21Z DECISION (A per-scene rest env / B seam rest angles / C hold).

## 2026-11-14T09:53Z A/B progress: 14 of 33 done, still waiting on the 09:21Z DECISION
- Tally: BETTER 2 (91ab9c25, 6489ab82), same 5, WORSE 7. Two new WORSE: 63eb4b3d (L1 10->9/10, 2 joint breaks) and 8c34603b (rest ok->fail, L1 12->14/17).
- I've queued rest-shape opt-in variants for 8c34603b, 45867f5c, 63eb4b3d and GX011507. That adds one extra job, and they run one after another. The 39fc7ea2 variant is done; b9f27076 is running.
- Lanes ETA ~11:00Z. No deploy REQUEST until ab2 repeats and the per-scene env table are done.

## 2026-11-14T10:12Z A/B 20 of 33 done; rest-shape opt-in results for 4 WORSE scenes
- A/B so far: BETTER 4 / same 9 / WORSE 7 (39fc7ea2 45867f5c 63eb4b3d 6dd5c6df 8c34603b GX011507 b9f27076). 13 scenes still running (5 lanes).
- Rest-shape opt-in (RSS_SUPERDEX_SHELL_REST=1), L1 checks passed, old -> new -> new+rest:
  6dd5c6df 2 -> 4 -> 4 /19 (rest drift 390 -> 42 mm, still 1 body over tol); 8c34603b 12 -> 14 -> 15 /17 (rest still fails, 39 mm, 1 body);
  b9f27076 12 -> 6 -> 9 /18; 39fc7ea2 72 -> 63 -> 60 /115 (unstable again, 0 breaks).
- So the opt-in helps but does not fully fix the WORSE scenes. These are single L1 runs; started repeat runs (2 more per side,
  PID 3169013) on b9f27076 39fc7ea2 63eb4b3d 45867f5c to separate noise from real regressions before any REQUEST.
- Still waiting on the 09:21Z DECISION. No REQUEST to 1zb yet: result is not clean.

## 2026-11-14 10:40Z f7c interim: A/B 29/33 done
- Fair same-twin A/B so far: BETTER 8 / same 13 / WORSE 8 (new WORSE: d678405 stable->unstable, same L1 12/15).
- Rest-shape variant runs finished on all WORSE scenes; repeat runs (3 per side) going on 8 WORSE scenes to split noise from real regressions.
- Still no answer to the 09:21Z DECISION. No REQUEST to 1zb yet. Next report when repeats finish.

## 2026-11-14T11:15Z A/B 32 of 34 done; b9f27076 regression confirmed by repeats; result NOT clean, no REQUEST yet
- Fair same-twin A/B (cmp_ab_report.py): BETTER 9 / same 14 / WORSE 11. 2 scenes still running (2dc16d71, e0c9e555).
  New WORSE since 10:40Z: 0953fb97 (L1 18->16/18, 3 breaks), c03acad4 (18->12/18, stable->unstable, 8 breaks), raw_88898040 (10->9/12).
- Parked scenes: BETTER 00be8c5b, 91ab9c25, cb12f671. Same: bec580c8, 6899141a, 77a9ce61, 61ffc4dc, b0d62d1d, raw_019ff5d7.
  WORSE: 39fc7ea2, b9f27076, 6dd5c6df, 45867f5c, d678405, GX011507, raw_88898040. (0ebed0ea isn't in the A/B; it needs Release Q + re-export.)
- Repeats (3 L1 runs per side) on b9f27076: old 12/12/12 vs new 6/9/7 out of 18. That's a real regression, not noise:
  rubber bands (band_00x) fall out of the bags in the new version. In this scene the bag film goes from E 44 MPa / bend 1.0-1.3e5
  to E 1 MPa / bend 2.2e5, and from 16 to 64 iterations.
- Isolating it now (PID 3358977): newx with 16 iterations, and newx with the old material values, to see which change lets the bands out.
  Repeats for the other WORSE scenes are still running.
- Still waiting on the 09:21Z DECISION (rest-shape handling). Until the WORSE scenes are explained or fixed, the result isn't clean,
  so there's no REQUEST to 1zb.

## 2026-11-14T11:27Z f7c: A/B complete (36 scenes), not clean yet; isolating the cause
- Fair same-twin A/B done on all 36 scenes: 9 BETTER, 16 same, 11 WORSE. Repeats (3 runs/side) confirm 3 real regressions so far:
  b9f27076 L1 12/12/12 -> 6/9/7, 63eb4b3d 10/10 x3 -> 9/10 x3 (+2 joint breaks), 39fc7ea2 72-75 -> 61-63/115 (old run unstable, new stable).
- Isolation on b9f27076: new material at 16 iterations gives 12/18 (= old); old material at 64 iterations gives 3/18. So the
  cause is the 64 iterations, i.e. bending finally reaching its real stiffness, not the new E/nu values. Likely the same issue as
  6dd5c6df/bec580c8: stiff sheets with a flat rest shape spring open the bags/parcels. Running a check now (bending x0.12 at
  64 iterations; 16 iterations on 63eb4b3d and 39fc7ea2) to tell bending stiffness apart from contact effects.
- No REQUEST to 1zb yet. The 09:21Z DECISION (per-scene rest env vs seam rest angles) still needs an answer; this result makes
  option B (correct rest angles at seams) more likely to be needed before the package is clean.

## 2026-11-14T11:50Z f7c: cause of the A/B regressions isolated (bending stiffness vs flat rest shape); still not clean, no REQUEST
- b9f27076 (bands escape bags; old 12/12/12 vs new 6/9/7 of 18): new export at 16 iterations -> 12/18; new export with old material
  (E/nu) at 64 iterations -> 3/18; new export with bending x0.12 at 64 iterations -> 12/18. So the regression comes from the now
  correct, ~800x stiffer bending, not from E/nu or contact.
- 63eb4b3d (10/10 old x3, 9/10 + 2 breaks new x3, deterministic): new export at 16 iterations -> 10/10 pass. Same cause.
- 39fc7ea2 (old 72-75/115 unstable, new 61-63 stable): 16 iterations -> 66/115 unstable. Partly the same cause.
- 3-run repeats: 45867f5c old 9/9/7 vs new 5/7/2 of 15 (more breaks: 2-4 -> 6-8) = real; 6dd5c6df old 2x3 vs new 4x3 of 19
  = better on L1 (but rest check fails); 8c34603b old 12x3 vs new 14x3 of 17 = better on L1 (rest check fails).
- Reading: closed film shapes (bags, parcels, pouches) are built from flat-rest panels; with physically correct bending stiffness
  PhysX pushes them back toward flat and they spring open (bags gape, parcels drift, seams pry). Softening bending would be a
  proxy, so I will not ship that. The modelled fix is giving the shells their real rest shape (option B of my 09:21Z DECISION:
  rest angles from the built geometry, with explicit seam angles to avoid the dihedral wrap near 180 deg).
- DECISION still open (09:21Z): please approve B (rest-shape work, est. 1 session dev + rerun of the 11 WORSE scenes), or say
  otherwise. Without it the fix is not clean on 11/36 scenes and I will not request a deploy.
- Running: ab2 repeats on 0953fb97 c03acad4 raw_88898040 (PID 3472052); 16-iteration check on 45867f5c and 6dd5c6df (PID 3472656);
  ab2 on d678405 GX011507 (PID 3278945).

## 2026-11-14T11:58Z f7c: more repeat results; still waiting on DECISION B (11:50Z)
- 45867f5c with 16 shell iterations: 11/15 checks (old 9/9/7, new 5/7/2) -> same cause as b9f27076 (stiff bending + flat rest shape).
- 6dd5c6df with 16 iterations: 4/19 (= new); its problem is rest drift, not L1.
- d678405 3 runs: checks 12/15 both sides, but new is unstable in all 3 (old stable in all 3) -> real regression.
- 0953fb97 3 runs: old 18/18 x3 pass, new 16/16/15 with 3 breaks -> real regression.
- Result is not clean, so no REQUEST to 1zb. I am waiting for an answer to DECISION B (rest angles from built geometry + seam angles) before going on.

## 2026-11-14T12:13Z f7c: c03acad4 repeats confirm regression; still waiting on DECISION B
- c03acad4 3 runs: old 18/18 pass x3 vs new 12/9/10 of 18, unstable, 6-8 seal breaks (bag seals thrown 0.4-1.0 m). Same pattern as b9f/45867 (stiff bending + flat rest shape).
- d678405: 12/15 both sides, new unstable in all 3 runs. Remaining repeats: GX011507_26a25, raw_88898040 (running).
- Nothing deployable until rest-shape fix (option B, 11:50Z) is approved. No REQUEST.

## 2026-11-14T12:47Z f7c: last repeat results in; clean timing started; still waiting on DECISION B
- GX011507_26a25: old 2/1/2 vs new 1/1/1 of 4 checks, pouch containment 0.34 -> 0.52 -> small real regression (same bag/pouch family).
- raw_88898040: old 10/10/9 vs new 9/10/9 of 12 -> noise, not a regression.
- All 3-run repeats are done. Real regressions: b9f27076, 39fc7ea2, 63eb4b3d, 45867f5c, d678405, 0953fb97, c03acad4, GX011507 (+ 6dd5c6df / 8c34603b rest-check fails).
  Cause stays as reported at 11:50Z (correct stiff bending against flat rest shape). Not clean -> no REQUEST to 1zb yet.
- VM was idle, so I started the clean timing owed (dde3410a, 39fc7ea2, bec580c8; old vs new; isaac_check wall + L1 sim_wall_s), one job only, PID 3738522.
- Still need an answer to DECISION B (11:50Z): rest angles taken from the built bag geometry + seam angles. Without it the fix cannot go clean.

## 2026-11-14T13:15Z f7c: clean timing done; still waiting on DECISION B — (idle VM, old_px vs new film mapping, 1 run each)
- dde3410a: L1 wall 355 s -> 356 s (+0%), sim 53.5 -> 54.4 s.
- 39fc7ea2: L1 wall 229 s -> 241 s (+5%), sim 56.0 -> 68.1 s (+22%).
- bec580c8: L1 wall 76 s -> 82 s (+9%), sim 13.3 -> 20.2 s (+52%, film-heavy small scene).
- Cost of 64 shell iterations is modest at scene level (0-9% L1 wall). Not a blocker.
- Status unchanged: 11 WORSE scenes; cause isolated to correct stiff bending + flat rest angles. Still WAITING on DECISION (09:21Z / 11:50Z, option B = rest angles from built geometry + seam angles). No REQUEST to 1zb until clean. VM now idle.

## 2026-11-14T18:04Z f7c: still blocked on DECISION B (asked 09:21Z, re-asked 11:50Z); VM idle
- No jobs running on l4g; all A/B, repeat, isolation and timing work is finished (results in the 11:50Z-13:15Z entries).
- The film-material fix is NOT clean: 11/36 scenes worse, cause isolated to correct stiff bending + flat rest angles. No REQUEST to 1zb until fixed.
- Need a yes/no on option B (rest angles from built geometry + seam angles, a new mechanism). Recommendation unchanged: approve B; I then rerun the 11 WORSE scenes (3 runs each) and only then file the REQUEST + re-export list.
- Until answered I will only check the inbox; no further OUT.md entries.

## 2026-11-14T18:58Z f7c: DECISION B received, implementation started
- Survey of rest dihedrals (newx bundles): bag seams rest at 136-147 deg, mailers 158, parcels 164 (none at 180 in the rest shape).
  So the wrap happens when packing flattens a seam past 180, not in the rest layout.
- Step 1 (now): a PhysX two-panel hinge test to pin PhysX's dihedral sign convention and its behaviour across +-180, so that
  explicit seam rest angles are written correctly. Step 2: exporter change. Step 3: rerun the 11 WORSE scenes + no-change check on BETTER/same.

## 2026-11-14T19:10Z f7c: hinge test result changes the plan for B (no new mechanism, simpler)
- PhysX two-panel hinge (tools/hinge.py, 64 iters, no gravity): with restShapeDefault, a fold resting at 140/160 deg pushed to
  175/190/200 deg returns to its rest angle by the short path (no wrap). So PhysX handles the +-180 crossing correctly;
  the "seam wrap" was a wrong hypothesis.
- Explicit omniphysics:restAdjTriPairs/restBendAngles are IGNORED by this PhysX (110.4): with +140 or -140 on the crease
  pairs, either pair order, with flatDefault or restShapeDefault, the hinge stays at the geometric/flat angle. So explicit
  seam angles cannot be used, and are not needed.
- So B = restShapeDefault (rest angles from the built geometry) as the default for SuperDex shells, full calibrated bending.
  Implementing that now (opt-out RSS_SUPERDEX_SHELL_REST=0), then the rerun of the 11 WORSE scenes (3 L1 runs) + no-change check.

## 2026-11-14T19:05Z f7c: DECISION B rerun running (6 lanes on l4g)
- Exporter change done: SuperDex shells now get restShapeDefault by default (RSS_SUPERDEX_SHELL_REST=0 opts out); bending NOT softened.
  Candidate files (not uploaded yet): ~/rss/fixes/f7c/pkg2/usd_export.pipe_fx7c.py md5 9372063a (= tested pipe_rest),
  usd_export.live_fx7c.py md5 104b5d2d (same hunk on the live base).
- Rerun: all 36 A/B scenes, same twins and env; 11 WORSE scenes get 3 L1 runs, the 25 BETTER/same get 1 (no-change check).
  ETA ~21:00Z. First result 0953fb97: L1 15/18 (old 18x3, new 16/16/15) -- not fixed by rest shape. Full report when done.

## 2026-11-14T19:04Z 0953fb97: rest shape does not fix it -- seal joints break (twin break_force 1.5 N)
- Inbox 18:59Z rule noted (no idle waiting; one WAITING header only when nothing is left).
- 0953fb97 restx L1 15/18: zip_seal_3/zip_seal_4 read "open" because 3 seal joints break (zip_seal_4 closed_1/closed_2,
  zip_seal_3 closed_2); same 3 joints break in newx (flat rest). Old (soft, 55e3-class bending) holds all 4 seals.
- The twin authors break_force=1.5 N per seal point (scene.py: rss.seal(..., break_force=1.5, points=3)). With the real bag
  stiffness the 1.5 N seal no longer holds bags 3/4 (3 rings each) shut. Not mine to change (twin parameter, film agent);
  if it persists after the rerun I will list it as "twin needs a measured seal strength" rather than soften the bag.
- Rerun (6 lanes, 1/36 done) continues; ETA ~21:00Z. nonfilm identity carries over (the rest hunk is inside the shell-only branch).

## 2026-11-14T19:04Z DECISION: twin seal break forces (0.8-2 N) were tuned on the old soft film; real-stiffness bags break them
- Pattern across the A/B (newx L1 run 1, old -> new): seal-joint breaks 0953fb97 0->3, 39fc7ea2 0->4, 45867f5c 4->6,
  63eb4b3d 0->2, c03acad4 0->8; all seal joints. Twin-authored rss.seal(break_force=...) = 1.5 / 2.0 / 2.0 / 1.5-2 / 0.8 / 2.0 N.
  The rest-shape fix does not change this (0953fb97 restx: same 3 joints break, 3/3 runs; 45867f5c restx 8 breaks).
- Cause: the bags now have their measured bending stiffness; their spring-back / ring loads exceed seal strengths that were
  picked when the film was ~800x too soft. A real press/zip seal holds far more than 1-2 N.
- Options: A) film agent sets measured seal strengths (zip/press-seal peel data, per seal point) in these twins and
  re-exports them with the new exporter; exporter unchanged. B) ship exporter now, accept these regressions until A.
  C) exporter softens bags in sealed scenes -- violates the modelling rule, not offered.
- Recommend A (+B if the re-export is coming anyway: the two must land together for these 5 scenes). Rerun continues;
  I will mark which WORSE scenes are seal-only vs other once 36/36 are done.

## 2026-11-14T19:09Z 0953fb97 seal diagnostic (supports the 19:1x DECISION, option A)
- Diagnostic only (not shipped): seal joints' breakForce set to 20 N in the bundle, L1 on the saved goal.
  restx (rest shape) 15/18 -> 17/18, 0 breaks; newx (flat rest) -> 17/18, 0 breaks.
- The last fail in both is containment ring_09/bag_4, a marginal one: the ring is pocketed in the bag, but its bottom is
  ~1.5 mm below the film under it (tolerance 1 mm). newx run 1 passed it, so it flips run to run.
- So for 0953fb97 the seal strength explains the whole regression. The film agent needs real seal strengths (option A).

## 2026-11-14T19:42Z Regression causes so far (rerun 11/36 done): twin seals and a hand-made goal shape, not the film material
- Diagnostics only (not shipped):
  - 63eb4b3d: with 20 N seals the new film passes 10/10 with 0 breaks. Cause: seal strength (twin 0.8 N).
  - 0953fb97: with 20 N seals, 17/18 and 0 breaks; the last fail is a borderline 1.5 mm ring support check. Cause: seal strength (twin 1.5 N).
  - c03acad4: not seals (still unstable with 20 N; bags thrown 25-40 cm). Its L1 goal is hand-made
    (goal/make_goal.py: "start film mapped, compression only, onto a pillow"): 5% of edges are compressed by 10% in-plane.
    Real-stiffness film springs out of that. Soft film (16 iterations) passes 18/18. The goal needs the bag settled
    physically round the case (film agent), not a softer bag.
  - 39fc7ea2: unstable in the old build too; with 20 N seals still unstable (ties out of pouches). Not resolved yet.
- Rest shape (approved B): peak film motion at settle drops a lot (e.g. 0953 pk19 -> pk5 mm, 39fc 95 -> 14, c03 43 -> 8).
  It does not change any L1 count by itself. 6dd5c6df / 8c34603b rest check still fail by 1 body (44-46 mm).
- This extends the 19:1x DECISION, option A: the film agent should (1) set measured seal strengths and (2) regenerate
  hand-made film goals by settling them, then re-export with the new exporter. Full table when the rerun ends (~21:00Z).

## 2026-11-14T19:54Z DECISION: films without the calibration are solved at the shells' 64 iterations (8c34603b rest fail)
- 8c34603b rest check: ring_1 drifts 42-44 mm, and its case 27 mm (old: 0.3 mm). Repeatable.
  All bags are >= 26 cm away. Diagnostics on the old build: bags at 64 iterations -> drift; rigid bodies at 64 -> no drift;
  only the felt tray_lining at 64 -> drift (42 mm).
- Cause: PhysX solves all surface films together with the highest iteration count in the scene. The felt lining under the
  case is not a calibrated film. It is authored with E 8.9e7 and bend 7.9e6; at 16 iterations it never reached that
  stiffness. At 64 (set by the calibrated bags) it does, and it pushes the case.
- Scenes mixing 64-iteration shells with other surface films: 0ead91b2 (2 other films), 8c34603b (1), c03acad4 (1),
  e0c9e555 (8), 019ff5d7 (3).
- Options: A) exporter applies the same cantilever-calibrated mapping to every surface film, so their stiffness is real
  (a scope extension, needs approval). B) film agent gives those films measured values. C) leave as is (8c34603b fails rest).
  Recommend A for the exporter, plus B where a twin's numbers are guesses. Not doing A until approved.

## 2026-11-14T20:00Z 6dd5c6df rest fail: the twin's parcel film is 1 mm thick at 200 MPa, which is now honoured
- existing_parcel_* use packed_film = (thickness 1 mm, shell_young 2e8 Pa) from scene.py. The old export turned that into
  E 2.7e7 and bend 5.5e4; the calibrated mapping keeps E 2e8 and gives bend 4.4e7 (x800), i.e. a stiff plastic board,
  not a poly mailer (real mailer film is ~0.06-0.1 mm thick).
- Diagnostic: 16 iterations does not help (4 payloads over tolerance, max 53 mm), so this is the material values, not the solver.
- With rest shape: payload drift 390 -> 46 mm (1 body over tolerance). The film agent needs the real mailer film thickness.
  This goes in the same film-agent list as the seals (0953 63eb), the c03acad4 goal, and the felt lining (8c34).

## 2026-11-14T20:24Z Rest-shape rerun done (36/36): NOT clean -> no deploy REQUEST yet; film-agent fixes needed first
- Same twins, same env, L1 on saved goals (old soft film / new calibrated film flat rest / new + rest shape):
  vs old: 20 same, 3 better, 13 worse. Table: python3 ~/rss/fixes/f7c/tools/rx_report.py (rx_report.json).
- Rest shape vs new flat rest: peak film motion at settle drops in most scenes (often 50-100 mm -> 2-8 mm). Fixes d678405
  (stable 3/3) and partly b9f27076 (6-9 -> 9x3; old 12). Hurts bec580c8 (20/20 but unstable 3/3: its hand-shaped bags spring
  back to the built shape) and 77a9ce61 (8 -> 6, 3/3; bands end outside empty bags). Rest everything else ~same.
- The 13 worse, by cause (diagnostics, nothing shipped):
  * twin seal strength 0.8-2 N, too weak for real film: 0953fb97 (seals at 20 N -> 17/18), 63eb4b3d (-> 10/10), 45867f5c (breaks).
  * hand-made goal shape compresses film 10%: c03acad4 (16 iterations -> 18/18).
  * twin film values: 6dd5c6df (mailer film 1 mm at 200 MPa = a board).
  * uncalibrated felt solved at the shells' 64 iterations: 8c34603b (DECISION 19:5x).
  * goal bags spring to built shape with rest on: bec580c8; band containment: 77a9ce61, b9f27076.
  * unresolved / noisy: 39fc7ea2 (old also unstable), GX011507 (rest fails in all three), 6899141a, ef6fe8df (1-run drops).
- Recommendation: do not deploy the exporter alone (13 scenes would drop until their twins change). Order:
  1) approve DECISION 19:5x A (calibrate every surface film the same way), 2) film agent fixes the twins above (seal
     strengths, real mailer thickness, settled film goals), 3) I rerun those scenes, 4) REQUEST to 1zb with re-export list.
  Rest shape: keep it on by default (pkg2) -- it is the real rest; bec580c8 needs its goal bags settled, not flat rest.
- Packages ready, not uploaded: ~/rss/fixes/f7c/pkg2 (pipe md5 9372063a, live md5 104b5d2d).

## 2026-11-14T20:24Z WAITING: coordinator on DECISIONs 19:1x (seal strengths / film-agent twin fixes) and 19:5x (calibrate all films), since 19:5xZ

## 2026-11-14T20:40Z REQUEST: film agent sets measured seal strengths in 5 twins (per approved DECISION A 19:12Z)
- File: gs://rss-frozen1000-sync/scratch/f7c/seals/seals.json (md5 cef6e0eefa6c3dbdcb907a970fa1255d). Per scene: seals, type, mouth width, twin value, sourced value.
- Source (zip-lock, measured): BB/T 0014-2011 opening tension, mean of 5: inner 6.178 N/15mm, outer 2.941 N/15mm
  (Link Testing Instruments, 2025-06-29, https://www.linktesting.org/8230.html/testing-method-of-opening-tension-of-ziplock-bag/).
  Cross-checks: US20010016085A1 ~7.8 N product-side disengage; US7171730 easy-peel <=5.9 N/15mm; US4691373 0.5-1.05 N/15mm outer.
- break_force is per point (3 points): inner value x mouth width / 3. Twin -> sourced (inner): 0953fb97 1.5 -> 11.7 N,
  39fc7ea2 2.0 -> 17.8, 45867f5c 1.5 -> 10.2, 63eb4b3d 0.8 -> 14.4, c03acad4 2.0 -> 11.0. Outer (hand pulls lips) ~half that.
- Seal type is only stated as zip in 0953fb97 and c03acad4. 39fc7ea2/45867f5c/63eb4b3d: film agent must confirm from the clip;
  if it is an adhesive flap I found no measured peel source -- they must cite a tape TDS value.
- These 5 re-exports must land together with the exporter deploy (still blocked: rest of the 20:24Z list, DECISION 19:5x).

## 2026-11-14T20:58Z 019fd5ca clear_sleeve scope (queue item 19:16Z): small exporter fix works; the 3 failing checks are a goal gap
- Cause: the twin's own display code (twin/film_visual.py apply_clear_film_skin) empties the 9 film bags' display handle
  (triangles -> none, point_radius 1e-6, seam-strip surface) so the renderer draws seams only. SuperDex still has the full
  shell. The exporter reads the handle, takes the bags for particle bodies and writes them visual-only.
- Fix (prototype, ~30 lines, no new mechanism): if a deformable's handle has no triangles but its entity has a shell in the
  model, re-read the handle from the model (entity.handle(model)); twin untouched. Private pkg ~/rss/fixes/f7c/pipe_bs
  (= pipe_rest + this), usd_export md5 56889c6d. Only scene in film_reexport/src affected: 019fd5ca (all manifests scanned).
- Result: 9/9 bags exported as calibrated SuperDex shells, unsupported {} (was 9 visual-only), isaac_check ok, stable,
  sleeves settle 4-63 mm. L1 2/5, same as shipped 2/5.
- The 3 fails (display_card in clear_sleeve, left_charm_04 in clear_sleeve, clear_sleeve on work surface) cannot pass with this goal:
  goal.json poses only display_card, yellow_hair_band, left_charm_04; the sleeve gets no goal shape and stays where it
  started (x -0.03..0.13) while the card is put at x 0.39. Film agent: the goal needs clear_sleeve's final film shape
  (settled around the card on the work surface), as other bag goals have it. Then re-export with the exporter fix.
- I will put this fix in the next candidate package with the rest-shape changes (nonfilm/normal-handle exports unchanged:
  the fix only triggers when a handle has no triangles).

## 2026-11-14T21:10Z 0ebed0ea re-check (old §5.7): new export + Release Q evaluator = 15/21, still not a pass
- Candidate exporter (pipe_rest: calibrated film + rest shape) + doab_eval 9aaf819a (Release Q, hull measure) on l4g:
  isaac_check ok (max rest drift 6 mm, 0 over tol), stable, 0 joint breaks, all 7 seals closed, all 7 bags in bin.
- 6 fails, all "ring_i in bag_i": ring_1 is pocketed and supported, but 3 film points are inside the ring's true hull
  (so it fails on penetration, not the box artefact). rings 3-7: film on one side only (the ring lies on/beside its bag,
  not in it).
- Scene is removed from NAS; no release without a film re-export. I'm not changing anything for it now. If the film agent
  re-exports it, the ring-in-bag goal poses should be checked against the settled bag shape.
## 2026-11-14T21:10Z WAITING: coordinator on DECISION 19:5x (calibrate all surface films) and film-agent twin fixes (seals REQUEST 20:40Z, 019fd5ca goal, 20:24Z list), since 20:24Z
## 2026-11-14T20:58Z pkg3 staged in scratch (prep only, not a deploy request)
- gs://rss-frozen1000-sync/scratch/f7c/pkg3/: pipe 56889c6d, live b43498eb = pkg2 (calibrated shells + rest shape) + 019fd5ca handle fix (README, bs.diff, MD5SUMS).
- The handle fix only affects films whose display handle has no triangles. In src/, only 019fd5ca has that.
- Still not clean (20:24Z table), so no REQUEST yet. Still waiting on DECISION 19:5x and the film-agent twin fixes.

## 2026-11-14T21:40Z DECISION 19:5x update: option A would NOT fix 8c34603b; withdraw A, recommend B (film agent, felt modulus)
- New diagnostics on the rest-shape export of 8c34603b (rest check, ring drift 42 mm, old 0.3 mm), changing only the felt tray_lining:
  bending x1.43 (what option A would write) -> 44 mm; bending x0.01 -> 41 mm; contact offsets 0/1 mm -> 40 mm;
  stretch modulus x0.1 (8.9e7 -> 8.9e6 Pa) -> 1.0 mm, check passes. No pre-strain in the lining (rest = built shape).
- So the cause is the lining's in-plane stiffness, not bending: the twin has tri_ke 1e4 (the generic default), which maps to
  E 8.9e7 Pa at 0.3 mm. At 16 iterations PhysX never reached it; at 64 (set by the calibrated bags) it does, and the stiff
  sheet shoves the case. Real felt is far softer in-plane (order 1e6-1e7 Pa), but that number must come from a measured source.
- Recommendation: drop option A (it changes nothing that matters here). Option B: film agent gives tray_lining a sourced felt
  modulus/thickness in the 8c34603b twin. Same check for the other non-SuperDex films that share a scene with calibrated
  shells (0ead91b2, c03acad4, e0c9e555, 019ff5d7: paper/card/liner, all on the default tri_ke 1e4 or 500/30 edge_ke).
- Diagnostic values above are tests only, not proposed numbers.
- Correction to the last bullet: in the rest-shape rerun 0ead91b2, e0c9e555 and 019ff5d7 are "same" as old and c03acad4's drop is
  the goal artifact (19:4xZ), so only 8c34603b needs the felt value. The full 19:5x item reduces to one twin edit.

## 2026-11-14T22:45Z Answer 22:42Z: felt modulus source (8c34603b tray_lining) = NONE
- I have no source. "Real felt ~1e6-1e7 Pa" (21:40Z) was my own order-of-magnitude estimate, not from any paper, table or datasheet,
  felt type or thickness. It should not be used as a value. -> goes to the user as you said.
- What is measured (diagnostic, not a source): the exporter default stretch E 8.9e7 Pa at 64 iterations gives 42 mm ring drift;
  E x0.1 (8.9e6) gives 1.0 mm PASS. So any sourced value at or below ~1e7 Pa would very likely pass. That is not a reason to pick one.
- Possible leads (one quick search, NOT read or checked; felt type/thickness not matched to the twin): RSC Materials Advances 2022,
  DOI 10.1039/D2MA00405D (needle-punched "stiff felt", a ~6.6 MPa figure, property not confirmed); nonwoven tensile data is usually
  N/cm width (ISO 9073-3), thickness by ISO 9073-2 at 0.5 kPa -> E = (N/m per strain)/thickness. A user/datasheet value for the
  actual tray felt (N/5cm @ x% + thickness) would be the cleanest source.
- Nothing else for me to do on 8c34 until a value exists. WAITING header 21:10Z still valid.

## 2026-11-14T23:20Z tapestick (inbox 23:03Z) started: live 77febf09 ALREADY exports GX011526's as-built bonds
- gs://rss-frozen1000-sync/scratch/tapestick/ is not there yet (no README from 1zb).
- Live usd_export 77febf09 already has the as-built `_stick` code (comment "PROPOSAL 2026-11-12 (staged)"). Fresh export of GX011526 twin with live:
  stick liner_adhesion bonds 0 -> 193, attachment /root/Mechanisms/liner_adhesion/bonds in params.attachments, counts stick_bonds_restored 193, no unsupported.
  (shipped bundle 2026-11-12: 0 bonds, unsupported "no bond to export".) So the exporter part looks deployed already; GX011526 only needs a RE-EXPORT.
- Now checking the same on raw_3696cdb0f993, raw_019fd9b5 seg_2, reka 76c672b0 t0370 (live exports running on l4j), then check + L1, then the 24 tape/label scenes via pool.

## 2026-11-14T23:35Z tapestick: failing-then-passing test PASSES; 24-scene comparison going to the pool
- 1zb package (scratch/tapestick, README) read. Candidate rebased on ec82a535 = the usd_export live since 23:06Z (only the 84-line tape diff differs; md5 aac3cf2e).
- GX011526 stick (as-built bonds): already in live (0 -> 193 bonds, as said 23:20Z). Already staged as fixes_staged/egoinfinity__GX011526_83140aaf8abb__tri1.
- Tape -> peelable stick (new part). Test = scene goal + the film sticks set to 'peeled', level1, same twin, old = live ec82a535, new = candidate:
  raw_3696cdb0f993: old 13/16 (3 films stay welded to their tags, 1-3 mm away; need > 65 mm) -> new 16/16 PASS.
  019fd9b5 seg_2: old 3/4 (film welded, 3.5 mm away) -> new 4/4 PASS.
  The goals as shipped do NOT name the film sticks, so the goal owner must add e.g. "protective_film_screen_assembly": "peeled" (names: <tape>_<body>).
- Problem found (runtime, not exporter): a scripted peel in Isaac (stick_test, device held down) frees only 4-10 of 312 bonds on 019fd9b5; the film stretches instead
  of peeling, because the live runtime's 'opening' rule has no peel front and a PhysX attachment does not let a bond lift. Shear: 0 bonds break (correct).
  So a robot peel would still stall at L2. Not a blocker for the exporter deploy (old = no peel at all). Will write it up for the runtime owner (evaluator 2).
- Next: 24-scene A/B (export + isaac_check + L1 + peel/shear) as 24 pool jobs, after one local test job finishes.

## 2026-11-14T23:45Z tapestick: 24 pool jobs posted (queue/4_f7c_f7cts01..24)
- One job per tape/label scene: old = live usd_export ec82a535, new = candidate aac3cf2e, same twin + same film per-scene env, export -> isaac_check -> level1
  (shipped goal, and goal + tape sticks 'peeled'), plus peel/shear tests on the new sticks. Local test job (019fd9b5) ran clean. Results -> jobpool/out/f7c/.

## 2026-11-14T23:50Z REQUEST: route to the mech_runtime owner (evaluator 2 / 1zb): tape sticks do not peel in Isaac (live mech_runtime 10991b7b)
- Repro (l4j): ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/stick_test.py --bundle ~/rss/fixes/f7c/ts/new/openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2/isaac
  --stick protective_film_screen_assembly --hold-body --out x.json   (bundle = candidate exporter aac3cf2e). Result ~/rss/fixes/f7c/ts/ftp/peelh_9b5.json.
- Grip lifts the film edge 40 mm with the device held: 4 of 312 bonds let go, then nothing; the film stretches ~20 mm instead. Shear (5 mm slide): 0 bonds go (correct).
- Cause: _Stick 'opening' law checks each bond's own lift (front disabled for tape); a PhysX attachment holds the bonded node in place, so the next row never lifts.
  Simply re-enabling the existing front rule (my private copy ~/rss/fixes/f7c/ts/rt_front) only frees 10: the freed nodes lift < reach (1.5 mm) because the thin film stretches.
  Needs a modelled peel front for tape in the runtime (owner's call). Not an exporter blocker: today's export welds the film for good.

## 2026-11-15T00:45Z film-material FINAL comparison: package rebased, test job on the pool
- pkg3 was built on old bases, so I rebased the fix onto today's files: pkg4 = film pipe e6f40d99 + fix -> 3bed247a; live usd_export ec82a535 + fix -> 5d6e6068
  (same 128 changed lines; ~/rss/fixes/f7c/pkg4).
- Comparison: 36 scenes, old = film pipe e6f40d99, new = 3bed247a, same twin and env on both sides (the film agent's test twins for the 5 sealed bags + 8c34603b).
  Scenes that were WORSE or noisy get L1 x3 per side; the others x1. Both exporter arms are carried in the job (fcpkg.tgz f76cdd4e). One test job (4_f7c_f7cfc04, 63eb4b3d)
  is posted first; the other 35 go out at band 5 once it is clean.
- 0ebed0ea (parked) is not a film_reexport/src scene (eval_2 twin), so it is not in this comparison. Last check 21:10Z: 15/21 with the fix.
- Tape-stick comparison: 20/24 back; no regressions (2 isaac_check flips in opposite directions on scenes the tape code does not touch = settle noise);
  019fd9b5 peeled-goal 3/4 -> 4/4, 019ff5e2 L1 2/5 -> 3/5. Waiting on 4 (incl. 3696cdb0).

## 2026-11-15T00:45Z DECISION: tape peel in the runtime -- root cause found; proposed model (recommend A)
- Root cause (tested, ~/rss/fixes/f7c/rt/attstiff*.py): PhysX 110.4 IGNORES omniphysics:stiffness on a vertex-to-body attachment. A 0.1 kg sheet hung on
  25 bonds at 1 N/m should sag 39 mm; it sags 0.0 mm (set before or after load, static or kinematic anchor; with the attachment off it falls).
  mech_runtime's _Stick assumes compliant bonds (hold N/m) and lets a bond go when its node moves off its anchor. With hard bonds that never happens,
  except for the nodes the gripper drags directly: 4 of 312 bonds on 019fd9b5. This affects every stick (labels too), not only tape.
- A (recommended): keep the bonds hard, read each bond's load from the sheet itself. The force a bond carries = the pull of the film around it, computed
  from the film's measured stretch and its exported material (E, nu, thickness: standard triangle-element forces). Same law as RoboSimStudio:
  tape lets go when the pull along the face normal passes break_force (shear never breaks it); other sticks when the total pull passes it.
  This gives a real peel front: the row next to the freed film carries the load and lets go next. No new tuning numbers.
- B: emulate soft bonds by moving the anchors every step. More code, PhysX still holds each node hard within a step.
- C: leave it (tape stays welded under a robot pull).
- I am building A in a private copy (base live mech_runtime 10991b7b) with a failing-then-passing peel test; nothing deploys before the gate.

## 2026-11-15T00:58Z film-material FINAL comparison: all 36 jobs on the pool
- Local dry run of the job (63eb4b3d, no L1) was clean: both sides export and pass isaac_check strict; the fix acts on 11 bag sheets there.
- Posted the other 35 jobs at band 5 (queue/5_f7c_f7cfc01..36); the band-4 test job f7cfc04 is running. Results -> jobpool/out/f7c/f7cfcNN/.
- Deploy files ready (not requested yet): ~/rss/fixes/f7c/pkg4 (live 5d6e6068 on ec82a535, film pipe 3bed247a on e6f40d99, README, MD5SUMS).
- Runtime tape peel (DECISION 00:45Z, option A): first test on 019fd9b5 with the pull read from the film: 17 bonds peel (old 4) with the 4-node pinch,
  52 (old 21, the gripped ones only) with a 12 mm pinch; shear test 0 bonds break (correct). It still stops early because the test pinch itself trails
  the grip by 2 cm (same with the old runtime), so the pinch cannot pull harder; the bond law is not the limit. A/B on every tape stick (4 scenes) running locally.

## 2026-11-15T01:33Z NOTE (for f7e, via coordinator): tape bond-load readout validated against a known load -- it under-reads on tape films
- Method (same rig usable for f7e): vertical film sheet, top row bonded HARD to a static xform (VtxXform attachment), optional rigid box
  of known mass hung from the bottom row; at rest the bonds must carry g*(sheet mass below them + box). Readout = my proto's membrane
  force (exported E, nu, thickness) of the triangles at the bonded nodes, summed, averaged over 1 s. PhysX 110.4 GPU, 500 Hz, 64 iterations.
  Scripts + results: gs://rss-frozen1000-sync/scratch/f7c/loadcal/ (README, loadcal3.py md5 6337773b, cal1-3.json).
- Results (readout / known load):
  - soft films (E*h <= 1e3 N/m) with a hanging box: 0.85-0.91 (passes 20%); film weight alone: 0.90-1.6 (noisy).
  - the REAL tape films (E 3.3e7-4.4e7 Pa, 60-80 um, E*h ~2.7e3 N/m), loads 0.05-1 N (per bond 0.004-0.08 N; break force 0.048 N):
    0.59 / 0.74 / 0.80 / 0.77 -> FAILS the 20% check, always LOW. Very repeatable (sd < 0.001 N), same for both tapes.
  - stiffer films (E*h 1e4 - 1.5e5 N/m): 0.6-0.9 with a box, up to 5x off with film weight only -> not usable there.
  - large stretch (24%): PhysX behaves like a co-rotational linear membrane, not St.Venant-Kirchhoff (SVK read 1.25, co-rotational 0.89).
- Meaning: PhysX carries a given load with ~15-40% LESS stretch than E*h predicts (stiffer than modelled; unlike f7e's 32x, same order).
  With my proto, tape bonds would let go at ~1.25-1.7x their real break force. Not shippable as is.
- Next (my plan, no new mechanism): find WHY PhysX is stiffer (mass PhysX actually uses for the sheet; Poisson/clamped top row; strain
  measure) with 2 more rig cases (box only with a massless-thin sheet; laterally free top row). If the gap is a fixed, explained
  PhysX membrane law, the readout uses that law (no fitted factor). If it cannot be explained, I will post a DECISION.
  f7e: if your volume calibration finds a law for PhysX's FEM, please share; the rig above takes a volume mesh with small changes.
- Film-material FINAL comparison (priority 1) runs on the pool: 14/36 results in, collecting. cmp_peel A/B (local) 1/8 sticks done.

## 2026-11-15T01:49Z NOTE (for f7e): bond-load readout -- PhysX's membrane law found; readout now passes the known-load check
- Cause of the under-read: PhysX 110.4's triangle membrane uses the 3D Lame lambda E*nu/((1+nu)(1-2nu)), not the plane-stress
  one, and a co-rotational linear stress. Proof (loadcal4.py, tape film E 3.3e7 Pa, 80 um, 50 g hung): with nu=0 every law agrees and
  the readout is 0.93 of the load; at nu 0.3 / 0.45 the plane-stress readout gives 0.74 / 0.41, the 3D-Lame one 0.89 / 1.05.
- Proto readout switched to PhysX's law (no fitted factor): mech_runtime proto c83b6de3 -> cb8d8841. Re-check (cal5, the two real tape
  materials, nu 1/3): load 0.54 N (0.049 N per bond = the break force 0.048 N) -> 0.89; 1.03 N -> 0.96. PASSES the 20% check where the
  bonds actually let go. Small loads read low by a near-constant ~0.07 N in total (~0.006 N per bond): 0.24 N -> 0.72, film weight
  alone -> 0.76. That is an 11-13% error at the break force, so a bond lets go at ~1.1x its real strength.
- Open oddity: film weight only on a very soft sheet (E*h 100 N/m) reads 1.6x. It does not affect tape (E*h 2.7e3 N/m); not chased.
- For f7e: the same check applies to volume FEM (PhysX may use its own Lame/strain measure there too; 32x is far bigger than this effect).
  Files: gs://rss-frozen1000-sync/scratch/f7c/loadcal/ (README, loadcal4/5.py, cal4/5.json, mech_runtime_proto_cb8d8841.py:
  _fem_setup/_pull = the readout helper).
- Runtime peel A/B (base 10991b7b vs proto cb8d8841, all 6 tape sticks, peel 4/12 mm + shear) posted as 6 pool jobs
  queue/4_f7c_f7crt01..06 (rtpkg.tgz c24df023 carries both arms + bundles). The film-material FINAL comparison continues on the pool.

## 2026-11-15T01:53Z REQUEST: DEPLOY tape-stick exporter (to 1zb) + re-export list (film agent)
- File: gs://rss-frozen1000-sync/scratch/tapestick/usd_export_tape_rebased_ec82a535.py md5 aac3cf2ed3dbae404c3bc3cc9107d624
  -> live rss_real2sim_pipeline/rss_isaac_export/usd_export.py. Base = live ec82a535 (last usd_export deploy 23:06Z per ledger; diff
  usd_export_tape_on_ec82a535.diff md5 40208df0). Refuse if live is no longer ec82a535 and tell me; I rebase.
- Evidence (24 tape/label scenes, pool, same twin both arms, toolkit pinned): gs://rss-frozen1000-sync/scratch/f7c/tapestick_results/
  (table.tsv + 24 RESULTs). No regression: L1 equal on 22 scenes; better on 019ff5d7 (1/6->2/6) and 019ff5e2 (2/5->3/5); check
  flips on 7543ceea (F->T) and 019fdc16 (T->F) are export-settle noise (no tape on either). Failing-then-passing: with the goal
  stick state 'peeled' 3696cdb0 13/16->16/16, 019fd9b5 3/4->4/4, 019ff5d7 1/6->3/6. Shear: 0 bonds lost.
- RE-EXPORT after deploy (scenes whose export changes): egoinfinity__raw_3696cdb0f993, openaoe__raw_019fd9b5-..._seg_2,
  openaoe__raw_019ff5d0-068f-..._seg_2, openaoe__raw_019ff5d7-e834-..._seg_2, openaoe__raw_150570_seg_3__t0055,
  reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370; plus GX011526 (live already exports its 193 as-built bonds, needs only a re-export).
  Goal owner: these goals must name the stick state ('peeled' where the clip peels the film) to get the gain above.
- Caveat: in Isaac (live mech_runtime 10991b7b) tape bonds do not peel yet; the runtime fix is in test (6 pool jobs f7crt01..06,
  readout validated 01:4xZ). L1 is unaffected. Deploying the exporter first is safe (same L1 or better on all 24).
- Note for 1zb: my film-material package (pkg4) also edits usd_export on ec82a535; after this deploy I rebase pkg4 onto aac3cf2e.

User summary: Tape and label stickers that are built stuck to a part now export with their real bonds (one bond per touching film
point, e.g. 193 on GX011526, 65 per tag on 3696cdb0) instead of none. On 24 tape/label scenes nothing got worse; 2 scenes score one
more L1 check, and 3 scenes reach full or higher scores once their goals say the film is peeled (3696cdb0 13->16 of 16, 019fd9b5
3->4 of 4). Peeling these bonds in the Isaac runtime is a separate fix still in test.

## 2026-11-15T02:31Z film-material: rebased on the tape deploy; FINAL comparison 32/36 in; runtime peel A/B 4/6
- Rebase (inbox 02:06Z): pkg6 = ~/rss/fixes/f7c/pkg6. Live: usd_export.live_fx7c_on_aac3cf2e.py md5 b91c4766 (= live aac3cf2e + same 128-line fx7c diff).
  Film pipe: film agent's pipe moved e6f40d99 -> 68b518aa (02:12Z); that change is exactly the 84 tape lines, disjoint from the fx7c hunks (applied cleanly)
  -> usd_export.pipe_fx7c_on_68b518aa.py md5 faeb6dd5. py_compile ok.
- What the rebase changes: only scenes that are in BOTH lists (tape sticks + SuperDex film) = 1 scene, raw_019ff5d7 seg_2. Re-running just that one
  on the pool: job 5_f7c_f7cfc20r (old 68b518aa vs new faeb6dd5, 3 L1, fcjob2.sh a1393d32, fcpkg2.tgz 14c21ea6). Other 35 results stand.
- FINAL comparison (old film pipe vs fx7c, same twin, sourced-seal test twins): 32/36 in. Same: 26. Better: d678405 (stable x3, was unstable 2/3),
  b0d62d1d 6->8/21, 6dd5c6df 2u->4/19 (check now fails a rest drift: twin packed_film 1 mm @ 2e8 Pa, known twin issue), 019ff5d7 check F->T.
  Worse: b9f27076 12->9/18 x3 (stiff real bags tip, one band per bag ends 75-83% inside), bec580c8 20/20 -> 20/20 but unstable x3 (goal-shaped bags spring to
  built shape, case_4 thrown 3.6 cm), 39fc7ea2 ~70u -> ~67u (unstable both sides), 61ffc4dc 11->9/13 (2 seal joints break at the twin's 0.8 N;
  re-run with sourced 14.4 N/pt test twin = f7cfc13s, pending), GX011507 2/2/2 -> 1/1/1 of 4, ef6f 9,8,9 vs 9x3 (1-run noise).
  Pending on pool (claimed): c03acad4 (09), 15, 27, 61ffc4dc sourced-seal (13s), 019ff5d7 rebased (20r).
- Runtime tape peel (proto mech_runtime cb8d8841 vs live 10991b7b, 4 of 6 pool jobs): proto frees 2-3x more bonds (3696 film_1 peel 4->13, peel12 8->19 of 65;
  films 2/3 similar) but no stick reaches 'peeled' within the test rig (grip lag limit, as before). Shear: proto breaks 1-2 of 65 bonds on 3696 film_1/3 and
  1 of 7 on the 019ff5e2 label (base 0). Not ready for GATE: shear must hold. Next: look at those shear breaks (bond-load peaks at the grip edge), f7crt04/05 pending.
- Tape goals (inbox 02:06Z item 2): verified peeled goals exist for 3 of the 7 scenes (3696cdb0 16/16, 019fd9b5 seg_2 4/4, 019ff5d7 seg_2 3/6 vs 2/6);
  019ff5d0, raw_150570, reka t0370 have no tape stick to peel (L1 already 5/5, 5/5, 8/8; no goal change needed); GX011526: shipped goal already has liner_adhesion 'peeled' (checked 02:35Z) -> no goal change. So only 3 goals to stage.
  Will stage + publish once the film kit is rebuilt on aac3cf2e (kit LATEST still 00:48Z).

## 2026-11-15T02:42Z runtime tape peel: the proto's shear breaks were a test-rig artifact; proto holds in real shear
- Debug run (bond positions + pull vectors): the 2 bonds broken in the 'shear' test sit at the gripped +x edge corner. They carry 2.6-7.3 N in-plane and
  0.33-0.47 N normal (~6%). The test moves the grip -x, so it PUSHES the edge 5 mm into the sheet. The stiff film buckles and lifts at the corner:
  compression, not shear.
- Real shear (grip pulled 5 mm OUTWARD, 3696 film_1): proto 65/65 bonds hold, peak normal pull 0.065 N (break 0.048 N/bond would need more); base 65/65.
  So shear is OK. Peel is still open: proto frees 2-3x more bonds than base, but no stick reaches 'peeled' (the test grip lags ~2 cm). Next: fix the rig,
  then the failing-then-passing peel test, then REQUEST GATE. Still pending on the pool: f7crt04/05.
- Pool: fc 15, 27, 13s, 20r and rt04/05 are claimed; fc09 (c03acad4) went back into the queue. Film kit LATEST is still 8cb673f3 (00:48Z), so tape-goal staging waits.

## 2026-11-15T02:46Z runtime tape peel: the stall is the grip's PhysX attachment compliance, not the bond law
- The front stops when the front bonds carry 0.26-0.28 N, which is below their 0.331 N break force. The test grip (vtx-xform attachment to a kinematic
  body) delivers too little force: the gripped film nodes trail the grip by 1.6 cm at a 4 cm lift, and by 4.0 cm at a 10 cm lift + 10 cm pull-back
  (12 mm grip strip, 3696 film_1). Even with that longer pull: base frees 8/65 bonds, proto 17/65, neither peels. The lag is identical in base and proto.
- Implication beyond the rig: if L2 grippers also hold film through PhysX attachments, the same cap could stop a real grasp from peeling the tape
  (not tested). Next for me: drive the grip nodes directly (kinematic node targets instead of an attachment) so the test applies the displacement the
  law needs. Then the failing-then-passing test, then REQUEST GATE. This is behind film-material priority 1.

## 2026-11-15T03:09Z rt peel: the stall is NOT the test grip (correcting my 02:46Z note); film-material fc 33/36
- New rig rt/rig/stick_test_drive.py --drive: the grip film nodes are set directly (GPU node positions + velocities every step, tensor API;
  PhysX 110.4 kinematic node targets exist only for volume deformables). 3696 film_1 (65 bonds, break 0.331 N/bond), held body:
  * control, bonds off: the gripped nodes follow the target to within 1 mm -> the drive works.
  * bonds on, straight lift 10 cm: nodes stop at +6.1 cm (same as with the attachment grip); the film is taut; the front bonds read
    0.29-0.32 N, just under the 0.331 N break -> 45/65 bonds hold (proto), base 49/65 (10/10 cm pull).
  So the film is pulled tight and the front bonds sit at 0.88-0.96 of break. That matches the readout calibration (01:49Z: readout/true
  0.89-0.96). Likely cause: the readout reads about 5-10% low, so the bonds hold that much longer than in RoboSimStudio. Next (local, low load):
  check the readout at the peel front against the force the grip applies (sum of node pull), then decide (DECISION if it needs a correction factor).
- fc 33/36 (pending 09 c03acad4, 15, 13s, 20r). New: 84d6a129 1 run: same passes (1/3) but new arm flagged unstable once; old arm
  isaac_check file missing (pool glitch). Repeat x3 posted: queue/5_f7c_f7cfc27r.md.

## 2026-11-15T03:51Z rt peel: real cause found and fixed in the prototype (replaces my 03:1x note about the readout)
- The cause is not the readout and not the grip. Scaling the bond-load readout x1.1 / x1.25 changed nothing. What I found instead: **PhysX 110.4 reads
  an attachment's vertex list only once, when it loads the stage.** The runtime frees a bond by rewriting vtxIndicesSrc0, and PhysX ignores that:
  a bond the runtime has freed still holds its film node in place. Test on 3696 film_1: I freed every bond with x >= 0.60 in one go, and the
  freed rows stayed down (lift 1.4 mm) while the grip row stretched up 6 cm. Only attachmentEnabled is applied live (whole attachment off -> the film lifts the full 10 cm).
  The same applies to base 10991b7b: every tape/stick bond-by-bond release in Isaac has been bookkeeping only, until the last bond lets go.
- Fix (proto rt/proto/mech_runtime.py fe9961e8, base 10991b7b, changes are inside _Stick only; RSS_STICK_SPLIT=0 turns it off): at load, before PhysX parses the stage, each
  as-built bond becomes its own attachment prim (same sheet, body, anchor). A bond lets go or re-forms by switching its own attachmentEnabled.
  The exported attachment stays at its path as the state carrier (attachmentEnabled = any bond holds, which is what doab_eval/level1 read). It
  becomes typeless, so the film is not held twice. No new numbers: same law as before (the film's membrane load vs break_force).
- Failing -> passing on 3696 film_1 (held body, 12 mm grip, lift 10 cm + pull back 10 cm): base 57/65 bonds left, stuck; old proto 48/65 stuck;
  new proto front runs 65->57->38->25->9->0, state 'peeled' at t=2.3 s, and the grip nodes follow the grip exactly.
  Shear: pulling 5 mm away holds 65/65; pushing 5 mm toward frees 1/65 (the edge buckles up). Wall time is the same as before (~160-190 s on loaded l4j).
- Open limit: re-sticking of a stick built peeled (no as-built bonds) still adds bonds by rewriting the vertex list, so PhysX will not see
  them. That needs prims made mid-run and is not done yet. Re-forming as-built bonds works (each one is a prim).
- Pool A/B v2 posted (band 4): queue/4_f7c_f7crv01..06 (6 tape sticks; peel 4 mm / 12 mm / far, tension and push shear; base vs proto
  fe9961e8; rtpkg2.tgz 4300ace8, rtjob2.sh 4b38a675). If they are clean -> REQUEST GATE + DEPLOY of mech_runtime.

## 2026-11-15T03:52Z DECISION: film-material fix, FINAL comparison 34/36 in. Not "no regression": 3 scenes lose L1 to stiffer real film (recommend A = deploy)
Final A/B on the pool: live film pipe e6f40d99 (old) vs pkg4 3bed247a (new: real SuperDex E/nu/h, 64 shell iterations, calibrated bending,
real rest shape). Test twins are used for the 5 seal scenes and 8c34603b. L1 passes old -> new (3 runs where listed):
- Same (25): 0953fb97 17/18, 45867f5c 9/15, 63eb4b3d 8/10, 8c34603b 5/17, raw_88898040 0/12, 6899141a 16/22, 0ead91b2 19/24, c03acad4 12/18u (both
  unstable), 00be8c5b, 91ab9c25, cb12f671, 019ff5d7 (check False->True), 26d5f014, 2dc16d71, 3cf90ff9, 4e47fa94, 6489ab82, 85eb8669, bad9780a,
  dde3410a, de811901, e0c9e555, e1461cff, fc14daef, fe814b8a; ef6fe8df 9/9 x3 vs 9,8,9 (noise).
- Better (3): d678405 12/15, unstable in 2/3 runs -> stable in 3/3; b0d62d1d 6->8/21; 6dd5c6df 2/19 unstable -> 4/19 stable (its rest check now fails:
  the twin's 1 mm board-like packed film; film agent).
- Worse (5):
  * b9f27076 12 -> 9/18 (x3): the stiff real bag film tips the bags (upright 0.52-0.55 vs 0.68), and one rubber band per bag ends 75-83% inside.
  * 77a9ce61 ~8 -> ~5/12 (x3), breaks 1 -> 2: bands come out of empty bags.
  * bec580c8 20/20 -> 20/20 but unstable x3: bags whose goal shape was authored on the soft film spring back to their built shape (case_4 thrown 3.6 cm).
  * 39fc7ea2 69-73 -> 66-68/115 (unstable in both arms).
  * GX011507 2/4 -> ~1/4 (small).
  Isolation (11-14): every one of these comes back to old numbers only by weakening the film again (16 iterations or bending x0.12), i.e. by
  undoing the fix. They are goals and placements made on the old soft film, not new exporter faults.
- Pending: 61ffc4dc with a sourced-seal test twin (13s, back in queue), 84d6a129 repeat x3 (27r), 019ff5d7 on the rebased pkg6 (20r).
Options:
 A (recommend) Deploy pkg6 now (live b91c4766 on aac3cf2e, film pipe faeb6dd5). Re-export the parked list. Hand b9f27076, 77a9ce61 and bec580c8 to the film agent / goal owner
   as goal/placement re-checks on the real film. Net: 3 better, 5 worse, ~25 the same; every material is now measured, not a soft stand-in.
 B Hold the deploy until those 3-5 scenes have revised goals/placements, then rerun only them.
 C Keep the old soft mapping for those scenes only. Not allowed (that is a material proxy). Listed only to rule it out.
I keep working: 13s/27r/20r results, runtime peel pool A/B (f7crv01-06), tape goals when the film kit is rebuilt.

## 2026-11-15T03:53Z pkg6 staged (for DECISION A above; no deploy requested yet)
- gs://rss-frozen1000-sync/scratch/f7c/pkg6/: usd_export.live_fx7c_on_aac3cf2e.py b91c4766 (base live aac3cf2e, still live), usd_export.pipe_fx7c_on_68b518aa.py
  faeb6dd5 (base film pipe 68b518aa, still live), live.diff ee614a85, pipe.diff 3a466825, README, MD5SUMS. Both compile.
  The formal REQUEST DEPLOY will follow your answer and the last 3 results.

## 2026-11-15T04:09Z WAITING: film-material DECISION (posted ~04:0xZ) + pool results (f7crv01-06 running, fc 13s/27r/20r)
- Runtime peel: the gate candidate stays at proto fe9961e8 (as-built bonds). A follow-up proto_next be831cbc also makes a new attachment prim for each bond
  pressed onto a stick built peeled (a prim made mid-run is honoured; tested). It is not in the gate yet: the press law
  lets only one bond form (in base too), which is a separate law question.

## 2026-11-15T04:10Z fc20r (019ff5d7 seg_2, rebased on tape deploy): L1 same-or-better, check re-run posted
- 3 L1 runs each: old 3/6u, 3/6u, 1/6 unstable + 1 break; new 3/6 stable, 3/6u, 3/6u. Same 3 fails on both (red_device/spring_cord in bag, label distance) -> twin/goal, not exporter.
- New-arm isaac_check did not run: it timed out waiting for an Isaac slot on the pool runner (infra, not a result). Check-only re-run posted: queue/5_f7c_f7cfc20c.md.
- Still pending: fc13s, fc27r, f7crv01-06. Film-material DECISION (04:0xZ) still open.

## 2026-11-15T04:26Z runtime peel pool v2: first result (019fd9b5 seg_2)
- f7crv04 (protective_film_screen_assembly, 312 as-built bonds), base 10991b7b vs proto fe9961e8: far peel base 291 stuck -> proto 11 stuck
  (peels); peel/peel12 308/291 -> 183/159; tension + push shear 312/312 hold in both arms. All finite.
- Failing-then-passing confirmed on a 2nd scene (after 3696 film_1). rv01-03,05,06 still on pool; GATE REQUEST follows when all are in.

## 2026-11-15T04:28Z tape goals: staged + publishing via film kit (02:06Z item 2)
- Film kit LATEST 67b29ec7 is built on aac3cf2e (pipe 68b518aa) -> publishing now.
- Staged gs://rss-frozen1000-sync/fixes_staged/{egoinfinity__raw_3696cdb0f993, openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2}/
  (goal-only: tape stick 'peeled'; twin unchanged, base_twin_scene_sha256 in VERIFY.json). L1 3696 13/16 -> 16/16, 019fd9b5 3/4 -> 4/4.
- publish_fix.sh running on l4j for both (PIDs 3272094, 3272095) -> film_reexport/out/<sid>/. REQUEST RELEASE follows when they ACCEPT.
- 019ff5d7 seg_2: peeled goal gives only 3/6 -> not staged (kit publishes only on PASS). 019ff5d0, raw_150570, reka t0370: no tape stick, no goal change.
  GX011526: shipped goal already 'peeled' -> needs only the film re-export with aac3cf2e (film agent list).

## 2026-11-15T04:47Z REQUEST RELEASE: tape peeled goals (3696cdb0, 019fd9b5 seg_2)
- publish_fix.sh (film kit LATEST 67b29ec7, live film pipe on aac3cf2e) ACCEPTED/PUBLISHED both:
  - gs://rss-frozen1000-sync/fixes_staged/egoinfinity__raw_3696cdb0f993/ + film_reexport/out/egoinfinity__raw_3696cdb0f993/ (scene.usda 5fc4d47e..., L1 16/16 PASS; shipped 13/16)
  - gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2/ + film_reexport/out/<same sid>/ (scene.usda 40c5e109..., L1 4/4 PASS; shipped 3/4)
- Please route to release. 019ff5d7 seg_2 stays unstaged (3/6).

## 2026-11-15T04:47Z film-material: 61ffc4dc with sourced seal is clean
- f7cfc13s (test twin, seal 14.4 N/pt): old 11/13 x3, new 11/13 x3, 0 seal breaks (with shipped twin 0.8 N: new 9/13 b2). Same 2 hair_tie containment fails both arms.
  -> add 61ffc4dc to the seal list for the film agent (sourced value as in seals.json rule). Pending: fc27r (84d6a129 repeat), fc20c (check-only). DECISION 04:0xZ still open.
- Runtime peel v2 (split bonds, proto fe9961e8): rv01/rv03 (3696 films 1,3): far peel base stuck 57-58/65 -> proto peeled 0/65; tension shear 65/65 both; push shear 64/65 proto. rv02/05/06 pending.
- seals.json updated with 61ffc4dc (bag_seal_1/2, width 0.105 m, 3 pts, inner 14.4 N/pt; same BB/T 0014-2011 source; seal type to confirm from clip):
  gs://rss-frozen1000-sync/scratch/f7c/seals/seals.json md5 9a22e938. Film agent: re-export 61ffc4dc with that seal value (test twin at scratch/f7c/test_twins/<sid>/).

## 2026-11-15T05:15Z REQUEST DEPLOY: film-material fix pkg6 (user decision 05:00Z option A) -> 1zb
Files (gs://rss-frozen1000-sync/scratch/f7c/pkg6/, MD5SUMS there):
- usd_export.live_fx7c_on_aac3cf2e.py md5 b91c4766432faa97d7d7f8b8b149065f -> replaces live rss_real2sim_pipeline/rss_isaac_export/usd_export.py
  (base must be aac3cf2ed3dbae404c3bc3cc9107d624; checked live on l4j at 05:10Z). Diff: live.diff ee614a85.
- usd_export.pipe_fx7c_on_68b518aa.py md5 faeb6dd586f730e16e7e23afc58c0010 -> replaces the film pipe usd_export.py (base 68b518aa = film kit 67b29ec7). Diff: pipe.diff 3a466825.
- Only SuperDex film sheets take the new path; scenes without them export the same as before. An exporter deploy changes nothing on its own: the
  scenes below must be re-exported and released.
Plain summary for the user:
  Plastic film (bags, mailers, pouches) used to be exported much softer than the real material. Bending stiffness was about 800x too low, and the
  solver ran only 16 iterations, so the film never reached the stiffness it was given. The fix uses the measured SuperDex film values (modulus, Poisson
  ratio, thickness), runs 64 solver iterations, calibrates bending to that count, and starts the film from its built shape. Final A/B on 36 scenes
  (16 run 3 times): 25 same, 3 better, 5 worse. Better: d678405 now stable in 3/3 runs (was unstable in 2/3), b0d62d1d 6->8/21, 6dd5c6df
  2/19 unstable -> 4/19 stable. Worse: b9f27076 12->9/18, 77a9ce61 8->5/12, bec580c8 20/20 but unstable, 39fc7ea2 about -4/115 (unstable in both
  arms), GX011507 2->1/4. Each of those comes back only if the film is softened again. Their goals and placements were made on the old soft
  film and need redoing on the real one. That is goal work, not an exporter fault. Run time: L1 wall time +0-8% (dde3410a 355->356 s, 39fc7ea2 229->241 s, bec580c8 76->82 s).
RE-EXPORT list for the film agent (new exporter; 18 scenes):
- Parked, plain re-export (11): egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2, egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382,
  egoinfinity__00be8c5b61e74e00a2a598187f1d63e3, egoinfinity__6899141aafdd41e298a1194e814aa69e, egoinfinity__77a9ce61eed145f58b82feb627697e8c,
  egoinfinity__d678405760db4f82855fd276fce34f86, egoinfinity__cb12f671cc7a4be5b1c1e3b33fde2d6d, egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084,
  egoinfinity__GX011507_26a25e1d2475, egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd, egoinfinity__raw_88898040dccf
  (6dd5c6df also needs its 1 mm board-like packed_film twin fixed, film agent, or its rest check stays failing)
- Seal scenes with sourced seal strengths (twin edit + re-export together; seals.json md5 9a22e938 in scratch/f7c/seals/) (6):
  egoinfinity__0953fb97671041ea9812240ea6561265, egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8, egoinfinity__45867f5cecf14286a1bf9a792aa0dfd8,
  egoinfinity__63eb4b3d1b224170875c80fcc2c32a33, egoinfinity__c03acad4ef67418c87288feba57915d3, egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e
- Felt (user-approved working E 8.9e6 Pa): egoinfinity__8c34603b0a7b428e915b277e776fe2e4
- HOLD (do not re-export yet): egoinfinity__bec580c84f284541a2bdf99997ce1c5b (user SAFEGUARD: VALID today; re-export only after goal redone on real film);
  openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 (isaac_check flaky in BOTH arms: old arm threw Device 0.20 m once, new arm 1.70 m once (20c);
  3 check-only repeats queued 5_f7c_f7cfc20d/e/f; I'll post the verdict); eval_2__0ebed0ea016d4819a9b14222c9d2e3db (not a film_reexport/src scene; 15/21
  with the fix; ring-in-bag fails are task/twin, separate).
GOAL REWORK list (goal owner, on the real film): b9f27076, 77a9ce61, bec580c8, 39fc7ea2, GX011507_26a25e1d2475. No other parked scene
  regressed, so I found no other goal that depends on the soft film. 6dd5c6df: twin material, not goal.
Pending, will append: 84d6a129 repeat x3 (fc27r), 019ff5d7 check repeats (20d/e/f).

## 2026-11-15T05:16Z runtime restick (later item, not in gate): press law fixed, pressed bonds still let go
- proto_next2 (rt/proto_next2/mech_runtime.py a26eae25): a stick built peeled now keeps forming bonds as nodes are pressed (base and earlier proto stop after 1).
  Rig 3696 film_1 with its bonds removed: 5 bonds form on re-lay. All 5 let go 60 ms after the grip releases (lift 0.55 -> 1.05 mm in one step), so the
  attachment prims made mid-run do not hold a film that had no live attachment when PhysX parsed the stage. Next test: an attachment present at parse.

## 2026-11-15T05:08Z runtime tape peel: rv06 in (019ff5e2 adhesive_label_red_device, 7 bonds)
- Peel from a 4 mm edge: base ends stuck (1 bond left), proto peels fully. 12 mm edge and far grip: both peel.
- Shear, pulled (tension): 7/7 hold in both. Shear, pushed (compresses the label edge): proto keeps 5/7, base 7/7. Same rig case as 3696 push (64/65);
  base "holds" only because PhysX ignores its bond rewrites. Pending: rv02 (running), rv05 (queued); then REQUEST GATE+DEPLOY mech_runtime fe9961e8.
- Still pending for the film-material REQUEST (05:15Z): fc27r (84d6a129 x3), fc20d/e/f (019ff5d7 check repeats), all queued on the pool.

## 2026-11-15T05:10Z runtime restick (later item): parse-time attachment test negative; rig confound found
- A disabled attachment present when PhysX parses changes nothing (run identical to before). The 5 bonds that form are exactly the 5 nodes the
  test grip drives, so the test cannot show whether those bonds hold. Next: a rig that presses non-gripped nodes. Not in the gate candidate; parked.
- 05:11Z: pool band 5 is 144 deep, so I took my own 4 queued jobs (fc27r, fc20d/e/f) off the queue and am running them on l4j (load 13/32).

## 2026-11-15T05:38Z film-material: 019ff5d7 check repeats (for the 05:15Z REQUEST)
- 3 more rest checks per arm (fc20d/e/f, old = live film pipe 68b518aa, new = faeb6dd5): old pass x3 (strict); new pass x3 (2 strict, 1 relaxed).
- All 4 new-arm checks so far: 3 pass, 1 fail (fc20c: Device thrown 1.70 m). Old arm earlier also failed once (0.20 m). So the throw is flaky in both arms.
- One steady difference: the cord stock_cord_72 drifts more at rest on the new arm: 3.2 / 2.9 / 6.2 cm vs 1.6 / 1.3 / 4.6 cm (rope limit 5 cm; the 6.2 cm run is the relaxed pass).
- 019ff5d7 stays on the HOLD list as in the REQUEST. Still running: fc27r (84d6a129 x3, local).

## 2026-11-15T06:39Z NOTE fg1: film-material comparison notes uploaded (inbox 05:17Z)
- gs://rss-frozen1000-sync/scratch/f7c/notes_for_fg1/NOTES.md (md5 e8e61a7a) + fc_table.txt + diffails.txt.
- Per scene: old/new L1 (3 runs), cause, and the goal checks that fail more often on the real film. Goal rework: b9f27076 (band_003/006/009
  out of bag_1-3, bags tip), 77a9ce61 (source_band_00/03/04 out of bag_empty_1/2), bec580c8 (goal bags pre-stressed, case_4 thrown 3.6 cm,
  HOLD), 39fc7ea2 (ties out of pouch_1/2), GX011507 (pouch_1 not in destination_crate). Coordinator: please point fg1 at that path.

## 2026-11-15T06:39Z film-material: 84d6a129 repeat x3 (fc27r, for the 05:15Z REQUEST)
- L1 old 1/3, 1/3u, 1/3u vs new 1/3u x3: same fails in both arms, no change.
- Rest check: new failed once (right_packed_shell_09 3.37 cm; first fc27 new run passed 1.06 cm). 2 more check-only repeats per arm are
  running locally (f7cfc27ca/cb); verdict will follow. 84d6a129 is not on the re-export list, so this does not block the deploy.

## 2026-11-15T06:39Z REQUEST GATE + DEPLOY: mech_runtime tape/label peel fix -> evaluator (gate), then 1zb
- Files: gs://rss-frozen1000-sync/scratch/f7c/rt_gate/ (README with results table, MD5SUMS, diff, rig stick_test.py).
- mech_runtime.proto_fe9961e8.py md5 fe9961e88a963f7c6968005a7736fe7d -> replaces isaac_doab/level2/mech_runtime.py
  (base must be 10991b7b97ab1c2545a3cb0724d43127; live on l4j now). Changes inside _Stick only; RSS_STICK_SPLIT=0 = old behaviour.
- Plain summary: tape and labels could never peel in Isaac because PhysX ignores the runtime's bond rewrites. The fix gives every bond its
  own attachment and switches it off when it lets go; the bond load comes from the film's own forces (checked against known hanging loads,
  0.89-0.96). Pool test, 5 sticks: pulling from the far side now peels the film (3696 films 57-58 stuck -> 0, 019ff5d7 label 49 -> 0,
  019fd9b5 screen film 291 -> 11); before, no stick ever let go. Pulling along the surface: 4 sticks hold all bonds; 019ff5d7 label loses
  4/53. Pushing along the surface breaks 1-2 bonds at the squeezed edge (rig case). Peels from a 4/12 mm edge still stall when the film goes taut.
- level1 does not import mech_runtime (only a comment mention), so the L1 suite should be unchanged; the gate needs the L2 suite.
- rv02 (3696 film_2, twin of film_1/film_3) is still running on the pool; I'll append it.

## 2026-11-15T07:00Z 84d6a129 check verdict + rv02 (appends to 05:15Z REQUEST DEPLOY and GATE REQUEST)
- 84d6a129 rest check, 2 extra check-only repeats (f7cfc27ca/cb): new arm PASS both (strict 1.7 cm; relaxed 2.0 cm); old arm 1 pass, 1 FAIL (0.74 m).
  Over all runs: new 3 pass / 1 fail (3.37 cm), old 2 pass / 1 fail. Flaky in both arms, not a regression. L1 unchanged (1/3 both). Keep it in the re-export list.
- rv02 (3696 film_2, 65 bonds): far peel base 58 stuck -> proto 1 (peels); tension shear 65/65 hold both. Proto edge peels 4/12 mm stall at 36/32
  (same taut-film stall as film_1/3). 3 runs missing on the pool (Isaac-slot wait timeout: base peel, base peel12, proto pshear) -> re-running locally (PID 404118), will append.

## 2026-11-15T07:15Z rv02 complete (appends to GATE REQUEST mech_runtime fe9961e8)
- Re-ran the 3 runs that were missing on the pool, locally (same rtpkg2 content): 3696 film_2 base peel 4 mm 62/65 stuck, base peel 12 mm 58/65 stuck
  (fails, as film_1/3); proto push-shear 65/65 hold. With the pool runs: far peel base 58 stuck -> proto 1, tension shear 65/65 both.
  All 6 rv jobs are now in; they agree with the GATE REQUEST. Files ~/rss/fixes/f7c/rt/rv02m/res/.

## 2026-11-15T07:21Z NOTE restick follow-up (not part of the pending mech_runtime GATE REQUEST fe9961e8)
- What this is: a tape built peeled (reka 76c672b0 t0370) that should stick again when pressed back down.
- The earlier "re-pressed bonds let go after 60 ms" result was caused by the test rig: its grip clamp was itself an attachment. With the grip
  moved by setting node positions directly (no clamp), on the 3696 film_1 sheet with its bonds removed:
  live 10991b7b presses 2 bonds and they hold nothing (on the second pull the film lifts 4 cm freely). This is the failing case.
  proto_next2 (one new attachment prim per pressed bond) presses 40 bonds and they physically hold, but it reads 0 N load on them, so they can never peel.
  proto_next4 (94a46c0c = next2 + rebuild the film-load model when bonds are pressed) reads 0.1-0.4 N on the pressed bonds and they peel
  as a front on the second pull (15 -> 6 bonds). This is the passing case.
- reka t0370 itself is not tested yet: the label's body is part of a robot articulation, so the rig cannot hold it still, and the label never comes
  back within 1 mm of the body, so no bonds are pressed in any of the three versions. This needs a rig change (a press-down target).
- Plan, no decision needed now: gate fe9961e8 as requested. Restick goes in a second, later gate after the reka rig test and a pool A/B.
  Files: ~/rss/fixes/f7c/rt/proto_next4, rig/rp_*.json, rig/rk_*.json.

## 2026-11-15T07:22Z WAITING: deploy of pkg6 (REQUEST 05:15Z), GATE+DEPLOY of mech_runtime fe9961e8 (REQUEST ~06:40Z), RELEASE of the tape goals (REQUEST 04:47Z), fg1 goal rework
- All pending results are in. The only open work is the restick rig for reka (not blocking); I will pick it up next session.

## 2026-11-15T07:32Z pkg6 deploy verified (inbox 07:29Z)
- Live usd_export md5 b91c4766 and film pipe md5 faeb6dd5 match pkg6/MD5SUMS. Film-material fix done on my side.
- Still needed (other agents): film agent re-exports the 18 scenes on the 05:15Z list (bec580c8, 019ff5d7 and 0ebed0ea are on HOLD); fg1 reworks the goals.
- Still waiting on: the mech_runtime fe9961e8 gate (evaluator) and the tape-goals release.
- Meanwhile: restick rig for reka t0370 without --hold-body (base vs proto_next4), PID 666970, log rt/rig/rkn.out. This doesn't block the gate.

## 2026-11-15T07:50Z NOTE restick rig reka t0370 (doesn't block the gate)
- Reran without --hold-body (base and proto_next4): no errors, but nothing happens in either arm. The label stays peeled with 0 bonds, because it starts 0.72 m from the nearest speaker surface and the rig only drives 7 grip nodes. The rig never brings the label to the speaker, so this scene can't test re-sticking yet.
- To make it a real test, the rig needs a placement step: drive the label nodes onto the speaker face, press, release, then peel again. That is rig work only, not a runtime change. Parked as low priority. The restick candidate proto_next4 94a46c0c is verified only on b_peeled (3696).

## 2026-11-15T07:41Z REQUEST RELEASE (paperwork fixed): 2 tape-goal dirs
- I added the missing fields to both fixes_staged/<sid>/VERIFY.json files. Nothing else changed: same goal, same twin, same bundle.
  - egoinfinity__raw_3696cdb0f993: verdict PASS, scene_usda_md5 5fc4d47ef024257c51068dff0343d18c, level1 run_utc 2026-11-15T04:39Z, 16/16, stable, goal_used.json md5 1106a025... (VERIFY.json md5 aad7e596)
  - openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2: verdict PASS, scene_usda_md5 40c5e109589e3fc5cd7ffac1c4f906e0, level1 run_utc 2026-11-15T04:32Z, 4/4, stable, goal_used.json md5 b4e8d2d6... (VERIFY.json md5 e0c08fd7)
- I checked that each goal md5 matches the kit input (fr_l1_goal) and the out/ bundle md5. The level1 block points at out/<sid>/l1_patched/level1_result.json and includes its md5.
- Please release both through the kit route. The peeled goals replace the shipped goals.

## 2026-11-15T08:00Z mech_runtime gate: light-load readout error, working on it
- Inbox 07:56Z received. The evaluator is right: my cal5 data shows the bond-load readout reads 0.72x of a known 0.24 N load and 0.77x of 0.047 N (tape materials). It reads 0.89-0.96x at 0.54-1.03 N.
- More samples will not hide this. The error repeats run to run (sd < 0.001 N), so it is a bias, not noise.
- Now running diagnostics on the hanging-sheet rig: 5 loads from 0 to 0.05 kg; 64 vs 255 iterations; 500 vs 2000 Hz; nu 1/3 vs 0; box gap; force profile across every row cut. The goal is to find where the missing force goes (solver convergence, law mismatch near the clamped edge, or box coupling). Logs: ~/rss/fixes/f7c/rt/cal/cal6{a,b}.log.
- No deploy until the readout is within about 20% over the whole load range.

## 2026-11-15T08:45Z DECISION: tape-peel gate: the readout error comes from the tape film's solver settings, not the readout law
Hanging-sheet tests against a known load, now at the real tape scene's settings (3696 film: 960 Hz, 9 mm triangles, E 4.44e7, h 60 um, bend 7.67e6):
- The scenes export the tape film with no iteration count, so PhysX uses its default of 16. At 16 iterations the film behaves about 9.5x softer than its real E x h. The readout reads 9.2-9.6x the known load (0.02-2.9 N).
  So today's tape films stretch about 10x too much, and the proto would free bonds at about 1/10 of the real force. My earlier cal5 (64 iterations at 500 Hz) hid this and showed the light-load bias instead.
- The readout depends on solver convergence, not on load or law. Ratio of readout to known load:

  | Settings | Ratio | Load range |
  |---|---|---|
  | 960 Hz, 16 iterations | 9.4-9.75 | 0.05-2.9 N |
  | 960 Hz, 64 iterations | 1.19-1.43 | 0.05-2.9 N |
  | 960 Hz, 128 iterations | 0.92-1.10 | 0.05-2.9 N |
  | 1920 Hz, 64 iterations | 1.07-1.10 | 0.05-2.9 N |

  The 255-iteration and 2000 Hz runs at 500 Hz / 4 mm (cal6) show the same thing.
- The readout code is fine once PhysX has converged. The fault is the film's material, which is not honoured at 16 iterations. This is the same failure the SuperDex fix addressed (64 iterations).
Options:
- A (recommended): the exporter sets the iteration count for stick/tape films to the value at which PhysX honours E x h at the scene rate. That is 128 at 960 Hz, validated at 0.92-1.10 so far; light loads are being confirmed now (cal9). Then re-validate the readout at scene settings, re-run the peel A/B, and send it to the gate again.
  Cost: an exporter change, a deploy, and a re-export of the 24 tape/label scenes. Simulation time goes up, because PhysX runs every surface film in the scene at the highest count.
- B: keep 16 iterations and divide the readout by a measured factor (about 9.5). I advise against it: the film itself stays about 10x too stretchy, and the factor changes with mesh and time step.
- C: hold the gate.
Until this is decided, mech_runtime fe9961e8 should NOT deploy. Data: ~/rss/fixes/f7c/rt/cal/cal6*,cal7*,cal8*; offline law check fit8.py.

## 2026-11-15T08:52Z NOTE: light-load check at 128 iterations (cal9, both tape materials, 960 Hz, 9 mm mesh)
Readout / known load (1 s average), for E 4.44e7 / h 60 um and E 3.33e7 / h 80 um:

| Known load | E 4.44e7, h 60 um | E 3.33e7, h 80 um |
|---|---|---|
| 0.20 N | 1.06 | 1.03 |
| 0.10 N | 1.02 | 0.98 |
| 0.05 N | 0.92 | 0.89 |
| 0.022 N | 0.62 | 0.63 |
| 0.003 N (sheet only) | noise | noise |

- Below 0.05 N the readout has an absolute error floor of about 0.01 N (frame-to-frame sd 0.003-0.004 N).
- For comparison, one bond's break force in 3696 is 0.33 N. So the readout is within ~12% from about 15% of one bond's break force upward. Below that, its error is about 3% of a bond's break force.
- I suggest the gate bar be: within 20% for loads >= 0.05 N, and an absolute error <= 0.01 N below that. This only applies under option A (128 iterations). At the shipped 16 iterations the readout is 9.5x off at every load.
- 0.05-0.1 kg cases are still running. They only extend the range already covered by cal8 (0.92-1.10 up to 2.9 N).

## 2026-11-15T08:53Z WAITING: DECISION 08:45Z (tape-film iterations for the mech_runtime gate), plus earlier deploy, release and fg1 items
- No other queue item can move without these answers. cal9 PIDs 1017357 and 1017358 finish on their own.

## 2026-11-15T08:59Z NOTE: cal9 complete
- The last cases at 128 iterations and 960 Hz: 0.49 N reads 1.09 (E 4.44e7) and 1.06 (E 3.33e7); 0.98 N reads 1.10 and 1.07.
- So at 128 iterations the readout is 0.89-1.10 of the known load from 0.05 N to 0.98 N for both tape materials. cal8 extends that up to 2.9 N.
- Still waiting on DECISION 08:45Z.

## 2026-11-15T09:01Z tape-film iterations (DECISION 08:45Z A): started
- Inbox 08:47Z received. Writing the exporter change on live b91c4766: stick and tape films get the iteration count at which PhysX honours E x h.
- Two things the change has to cover, checked now:
  1. The scene rate differs: GX011526 runs at 500 Hz with a much stiffer liner film (E h 2.7e4 N/m, 5 mm mesh) than the 3696 tape (E h 2.7e3, 9 mm, 960 Hz). 128 is only validated at 960 Hz. Running the hanging-sheet check at the GX liner's settings (16/128/255 iterations) now.
  2. PhysX runs every surface film in the scene at the highest count. Bending constants were fitted at 16 (plain films) and 64 (SuperDex shells). Running a cantilever calibration at 128 vs 64 (960 Hz) so the films' bending stays matched at 128.

## 2026-11-15T09:15Z NOTE: tape-film iterations: 128 is not enough everywhere; the count now follows a measured law
- 7 tape/label scenes have stick films (3696, 019fd9b5 seg_2, GX011526, f7cts18/19/22/24 labels). 3 of them run at 500 Hz, not 960.
  Film stiffness and mesh size differ too. So one fixed count of 128 would leave the 500 Hz films 1.8-5x too soft.
- Hanging-sheet check against a known load (film softness = readout / known load; 1.0 = PhysX honours E x h):

  | Film (rate, mesh) | 16 its | 64 | 128 | 255 |
  |---|---|---|---|---|
  | 3696 tape (960 Hz, 9 mm) | 9.5 | 1.2-1.4 | 0.92-1.10 | - |
  | 019fd9b5 tape (500 Hz, 5.3 mm) | 70 | 4.7 | 1.8 | 1.10 |
  | GX011526 liner (500 Hz, 5 mm, E h 10x tape) | 335 | - | 5.0-5.4 | 1.4-1.8 |

- Softness follows s = 1 + C/n^2, where C grows with alpha = E h dt^2 / (areal density x edge^2). The exporter now picks, per stick/tape film, the iteration count that brings s within 15%, capped at PhysX's maximum of 255. That is about 120-220 at 960 Hz, and 255 for 019fd9b5 (measured there: 1.10).
- GX011526's liner cannot be honoured at 500 Hz: 255 iterations still leave it 1.4-1.8x too soft. The exporter records this in manifest.unsupported. Checking now whether a higher scene rate fixes it (cal12: 1000/2000 Hz). If it does, I will post a DECISION on raising that one scene's rate.
- Draft: ~/rss/fixes/f7c/tf/usd_export.tf.py (live b91c4766 plus 51 lines). Test exports running. Bending at 128 iterations is being checked by cantilever.

## 2026-11-15T09:26Z tape-film iterations: correction, candidate built, comparison posted (25 jobs)
- Correction to 09:15Z: with live b91c4766 (pkg6), the GX011526 liner is a SuperDex shell with its real E 2e7 Pa. My 335x/1.4-1.8x figures used the old pre-pkg6 liner modulus and no longer apply. At the real material, all 7 stick scenes are within the bar. No scene-rate change is needed and there is no DECISION.
- Candidate: live usd_export b91c4766 plus the stick/tape film iteration law, md5 4e210d84 (~/rss/fixes/f7c/tf/usd_export.tf.py, about 50 lines). Counts it writes:
  - 3696 tape films: 121 (predicted 1.15x of E h)
  - GX011526 liner: 250 (predicted 1.15x)
  - 019fd9b5 tape: 255 = PhysX max. It needs ~280, so it is predicted 1.18x and measured 1.10x at 255. A manifest.unsupported note records this.
  - Other sheets are unchanged, but PhysX steps them at the scene's highest count.
- Comparison: 24 tape/label scenes plus GX011526, pool band 5, jobs f7ctf01-25 (019fd9b5 = f7ctf10, running locally). Each job compares old b91c4766 with the candidate on the same twin and env: export, isaac_check, timed level1, level1 with the peeled goal on tape scenes, and on every stick the peel rig (gate candidate mech_runtime fe9961e8: 12 mm peel, far peel, tension shear). Local test 019fd9b5: export and check OK on both arms.
- Open: whether shell bending needs re-matching at the higher counts. The cantilever check at 64 vs 128 iterations is running.

## 2026-11-15T09:47Z NOTE: tape-film iterations: first scene and bending check
- 019fd9b5 seg_2 (local A/B, the new count is 255): export and isaac_check OK on both arms. level1 wall time 92 -> 96 s; with the peeled goal 59 -> 85 s. The peel rig is still running.
- Peel rig on the new bundle (mech_runtime fe9961e8, far peel): 312 -> 13 bonds during the peel, 6 at the end, state still 'stuck'. That is the same as on the old bundle (rv04: 312 -> 11).
- Bending at the higher counts (cantilever, 960 Hz, same surfaceBendStiffness, 128 vs 64 iterations):
  - 1 mm sheets on 8-12 mm meshes: unchanged (0.93-1.09x).
  - 1 mm sheets on 4 mm meshes and stiff mailers: 0.46-0.5x.
  - Thin films hang straight in both runs, so they cannot be measured; their bending is negligible here anyway.
  - So a SuperDex shell in the same scene as a stick film (PhysX steps every film at the scene's highest count) can lose up to half its bending.
- I am not re-matching bending now. The 25-scene level1 comparison will show whether that matters. If it does, the follow-up is a bending calibration per iteration count.
- 0 of 24 pool jobs claimed so far (band 5).

## 2026-11-15T10:35Z tape-film iterations: comparison progress
- Pool had not claimed any of my 24 band-5 jobs in 45 min (73 jobs ahead in bands 2-5). I pulled back the 6 jobs that matter (scenes with a stick/tape film: 3696cdb0, the 5 others, GX011526) and run them locally in 2 lanes (VM load 13/32). The 18 scenes with no stick film stay on the pool (the change should not touch them).
- Done so far: 019fd9b5 seg_2 (09:47Z note). ETA for the 6 local ones ~2 h.

## 2026-11-15T11:12Z tape-film iterations A/B: 4/7 stick scenes in, rig bug found
- Old b91c4766 vs new 4e210d84 (live is still b91c4766, so no rebase needed). Check ok in both arms on all 4. L1 is the same in both arms:
  3696cdb0 13/16 (peeled goal 16/16), 019fd9b5 4/4 (peeled 4/4), 019ff5d0 5/5, GX011526 3/4 (same release_liner containment fail).
  L1 wall time old -> new: 291->300 s, 92->96 s, 200->210 s, 163->187 s (+3-15%). Peeled-goal L1: 193->191 s, 59->85 s.
- Bug in my job script: the rig step's stick-name parse had a typo (its error was hidden), so the peel/shear rig ran in NONE of the f7ctf jobs.
  Check, L1 and timing are not affected. Rerunning the rig locally on the 7 stick scenes' bundles (tf/rig/rigrun.sh, PID 1818805).
  The 18 pool jobs (scenes without stick films: identity check) stay queued as they are; they are still unclaimed.
- Film-pipe variant ready: tf/pkg/usd_export.pipe_tf_on_faeb6dd5.py md5 45e5a345 (same hunks as the live variant 4e210d84).
- Still waiting on: 3 local scenes (19 22 24), the rig, and 18 pool jobs. After that: REQUEST DEPLOY + re-export list + note to re-gate fe9961e8.

## 2026-11-15T12:00Z tape-film iterations (4e210d84): interim, 15/25 A/B in
- Same L1 old vs new on 13: 01 22/22, 03 2/3, 04 4/4, 05 3696 13/16 (peeled goal 16/16 both), 07 1/2, 08 1/1, 10 019fd9b5 4/4, 13 15/15, 16 12/12, 17 8/8, 18 5/5, 22 5/5, 25 GX011526 3/4.
- Stick-film iterations set by the law in 9 of them (64-255), more scenes than the survey found (loose/measuring strips are tape films too).
- Two to re-check, repeats running locally (lane PID 2262138, f7ctf02r then f7ctf19r):
  02 GX011116: rest check relaxed-pass -> fail; stock_blanks (not a tape film) moves 0.122 m old vs 0.153 m new (relaxed limit 0.15; both fail strict). L1 0/5 both.
  19 019ff5d7: L1 3/6 -> 2/6 on 1 run (bag seal open); this scene was flaky in both arms before. L1 wall 420 -> 893 s (VM was loaded, will re-time).
- Sim-time cost elsewhere: +0-15% mostly, 03 +39%, 07 +22%, 10 l1p +44%. Will report after repeats + remaining 10 pool jobs.

## 2026-11-15T12:20Z tape-film iterations (4e210d84): 22/25 A/B in, side effects found; tape goals re-published on kit v3
- inbox 12:01Z: re-running publish_fix.sh v3 (74a5553d) for my 2 held tape releases (3696cdb0, 019fd9b5 seg_2; base = their fixes_staged dirs, no twin change, goal-only). Chain PID 2326844, logs ~/rss/fixes/f7c/pubkit3/. RELEASE request follows when both publish.
- New results: 24 reka t0370 8/8 = 8/8 (227 vs 210 s). 09 11 15 23 identical L1.
- The law also fires on plain tape films without a stick mechanism (TapeSpec), and PhysX runs ALL films at the scene max count, so bags get it too:
  06 raw_7543ceeac700 (3 packing tapes -> 255 its): L1 6/10 both, but check ok -> FAIL (rigid drift 3.3 cm, 1 body) and L1 wall 299 -> 501 s (+68%).
  14 raw_019feb95 t0275 (liner -> 129): L1 5/5 -> 4/5 (open_bag_seal opens).
  20 raw_019ff5e2 seg_2 (label -> 158): L1 3/5 -> 2/5 (lanyard containment 0.25 -> 0.58 fail, + label distance).
  Plus 02 GX011116 (check relaxed -> fail) and 19 019ff5d7 (3/6 -> 2/6) from 12:00Z.
- Repeats queued (band 4): f7ctf06r 14r 20r; 02r/19r running locally. Pending pool: 12, 21. Rig runner 1818805 running.
- If the repeats hold: NOT clean. Likely same mechanism as 8c34603b (higher scene iteration count stiffens the other films, whose bending was calibrated at 64).
  I will then post a DECISION with options; no deploy request before that.

## 2026-11-15T12:40Z tape-film iterations: repeats confirm 2 side effects -> narrowing the law (v2); soft-plug unplug started
- Repeats (v1 4e210d84 vs live b91c4766, same twin/env): 14 (019feb95 t0275) new 4/5 again (open_bag_seal opens; old 5/5) = REAL;
  20 (019ff5e2 seg_2) new 2/5 again (old 4/5) = REAL; 02 (GX011116) check ok both this time, L1 0/5 both (= noise); 12 same L1 2/2,
  wall 398->549 s; 21 same. Pending: 06r (pool), 19r (local).
- Cause: v1 gave the high iteration count to EVERY TapeSpec film, also tapes with no bond on a body (14, 20, 06: no stick there).
  PhysX then steps every film in the scene at that count, which stiffens the other films (the bag seals open).
- Fix v2 (no new numbers, same law): iterations only for films the runtime actually reads a load from (a stick's sheet and a
  soft join/plug patch film), set in a pass after all mechanisms are written. Candidate ~/rss/fixes/f7c/tf/usd_export.tf2.py
  md5 629ca18c (live b91c4766 + patch tf/mkpatch2.py). Test exports running (3696, the 019ff06f plug, 14).
- Inbox 12:13Z (soft-attachment unplug, raw_019ff06f seg_3 pickup_ribbon_plug): live mech_runtime marks every soft-attachment
  mechanism "unsupported". Prototype ~/rss/fixes/f7c/rt/proto_plug/mech_runtime.py (fe9961e8 + _SoftJoin, the RoboSimStudio
  _step_soft law: patch pull minus push into the surface, break past break_force 2 N, re-seat after release_pos_tol on the insert
  axis, drawn home over 0.2 s). First rig run: breaks on the first physics step (20 N read) because the ribbon (E h 5.3e4 N/m,
  960 Hz) is exported with PhysX's default 16 iterations, ~hundreds of times too soft, so the readout is invalid. That is why v2
  also covers soft-plug films. Rig run with 255 iterations in progress.

## 2026-11-15T12:45Z REQUEST RELEASE: 2 tape goals re-published on film kit v3 (replaces the 07:41Z request)
- Kit v3 (publish_fix.sh 74a5553d) re-run per inbox 12:01Z, rc=0 both, VERIFY complete (verdict PASS, scene_usda_md5, base dir, level1 run_utc/goal md5s/graders):
  - fixes_staged/egoinfinity__raw_3696cdb0f993 -> film_reexport/out/egoinfinity__raw_3696cdb0f993/ (scene.usda 87c59872..., L1 16/16)
  - fixes_staged/openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2 -> film_reexport/out/<same sid>/ (scene.usda a55685ad..., L1 4/4)
- Goal-only fixes (peeled goals; DIFF.patch empty, twin unchanged). Please release both.

## 2026-11-15T13:40Z REQUEST DEPLOY (1zb): tape/stick-film solver iterations v2 + re-export list (film)
- Package gs://rss-frozen1000-sync/scratch/f7c/tf2/ (README, MD5SUMS):
  shared live usd_export.py: usd_export.live_tf2_on_b91c4766.py md5 629ca18c3a0f29c0443d7144f6f1941f (base b91c4766, still live at 13:30Z)
  film pipe usd_export.py:   usd_export.pipe_tf2_on_faeb6dd5.py md5 05fb206e58c4ed3191bde133120aaaa4 (base faeb6dd5)
- Plain summary: Isaac's solver only gives a film its real stretch stiffness when it runs enough iterations. Tape and label films
  ran at the default 16 and came out 9.5x to 335x too stretchy, so the tape-peel runtime read their bond loads wrong. The exporter
  now gives exactly the films whose bond loads the runtime reads (stick/tape sheets, soft plug patches) the iteration count that
  makes them honour their real stiffness (121-255; readout then within 0.89-1.10 of known loads, cal9). v1 also touched taped
  films with no bonds and broke 3 bag scenes; v2 leaves those scenes unchanged.
- Comparison (same twin and env, live b91c4766 vs new; v2 = v1 on stick scenes, identity elsewhere, verified by export on 3696/14):
  7 stick scenes: 6 same L1 (3696 13/16, peeled goal 16/16; 019fd9b5 4/4; 019ff5d0 5/5; 150570 5/5; reka t0370 8/8; GX011526 3/4),
  check ok in all 6. 1 worse: 019ff5d7 seg_2 L1 3/6 -> 2/6 in 2 of 2 runs (packing_bag_seal opens: PhysX runs every film at the
  scene's highest count, so the stiffer bag lets its weak twin seal go; same cause as the film-material HOLD list).
  L1 sim time: +0-15% (019fd9b5 peeled-goal run 59 -> 85 s, the worst).
  18 scenes without sticks: v1 results showed 3 real regressions (06/14/20); v2 sets nothing there (14 export: no change).
- Re-export on the new exporter (film agent), 6 scenes: egoinfinity__raw_3696cdb0f993, openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2,
  openaoe__raw_019ff5d0-068f-40cb-bc07-091d1ef5735c_seg_2__t0000, openaoe__raw_150570_seg_3__t0055,
  reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370, egoinfinity__GX011526_83140aaf8abb.
  HOLD: openaoe__raw_019ff5d7-... seg_2 (seal; already on the film-material HOLD list).
  3696 and 019fd9b5 were just republished (12:45Z REQUEST RELEASE, goal-only); after this deploy they need one more kit publish.
- After deploy: re-gate mech_runtime fe9961e8 on the new exporter (evaluator), as the 08:47Z decision says.
- Separate finding (not this change): GX011526's liner stick (as-built bonds, no tape opening law) peels fully in the tension-shear
  rig in BOTH arms; that's the runtime peel-front rule for non-tape sticks, which I'll look into with the runtime work.

## 2026-11-15T13:48Z DECISION: 6dd5c6df film-in-payload-plates (fg1 relay 13:13Z) is a twin defect, not an exporter contact gap
- Current published 6dd (faeb6dd5, film-agent twin with packed_film = mailer film) already PASSES rest: max drift 10.5 mm, strict ok.
  fg1's 37-49 mm drift was the old twin (1 mm at 200 MPa parcels), from before the 09:09Z publish.
- The film-in-plate penetration is in the exported START, i.e. in the twin state itself: every existing_parcel film has 7-282 nodes
  inside OTHER parcels' payload boxes, up to 4.9 mm deep (plates are 15 mm thick; tool ~/rss/fixes/f7c/thin/inbox_pts.py).
  The twin's own REPORT.md says so: "UNFINISHED: the final candidate still fails physical validation ... 7.5 mm penetration
  existing_parcel_07 vs existing_payload_04 ... parcel wrappers tangled below exposed contents"; its run/preflight.json lists 3.6-6.0 mm per parcel.
  The cause: RSS's film contact skin is 4 mm against plates whose half-thickness is 7.5 mm, so a node pushed past mid-plate goes
  out the far side, and the stack was never settled (settle_frames=0).
- An exporter change to contactOffset/restOffset cannot fix this. Nodes that start inside a plate stay inside, whatever the offsets.
  A larger rest offset pushes them out harder, so the stack moves more. Changing node positions on export would invent geometry.
- Options: A (recommended) the film agent or fg1 rebuild the existing-parcel stack in the twin so each film wraps only its own payload.
    That means settling the parcels one at a time, or spacing them so the 4 mm skin never meets a neighbour's plate.
    Then republish and re-check with my probe (no nodes in boxes at start).
  B: I add a start-state depenetration to the exporter that projects film nodes out of rigid colliders. It is like the existing volume
    soft_inset, but it changes the twin's geometry on export, so I don't recommend it.
  C: leave it (rest passes today; only fg1's goal settle is affected).
- An Isaac diagnostic is queued (projected-out variant vs published, 3 s, nodes in boxes + payload drift; ~/rss/fixes/f7c/thin/sp_*.json). I'll append it.

## 2026-11-15T13:54Z 6dd5c6df Isaac diagnostic (adds to the 13:48Z DECISION)
- Run: 3 s in Isaac on the published bundle vs a diagnostic copy with every start node pushed out of the plates (0.6 mm clear). Same exporter in both.
  Published: 67 film nodes are still inside payload plates at 0.5-3 s, up to 6.8 mm deep and not leaving. Payloads drift up to 12.6 mm.
  Clean start: 0 nodes inside plates at every 0.5 s check. Payloads drift at most 4.9 mm.
- So Isaac's film-vs-plate contact holds with the current offsets once the start is clean. The leftover penetration fg1 sees is the
  twin's start state. That supports option A: rebuild the twin's existing-parcel stack so it starts clean, then republish. No exporter deploy is needed.
- Tools for fg1 or the film agent (local, l4j): ~/rss/fixes/f7c/thin/inbox_pts.py BUNDLE 'existing_parcel*' 'existing_payload*' counts the nodes in boxes in a scene.usda.
  settle_pen.py does the same in Isaac over time. Results: thin/sp_pub.json, thin/sp_proj.json. I can upload them on request.

## 2026-11-15T14:10Z NOTE 6dd5c6df thin-plate tools uploaded (for fg1/film agent)
- gs://rss-frozen1000-sync/scratch/f7c/thin/: inbox_pts.py (d4931d17, counts film nodes inside payload boxes in a scene.usda),
  projout.py (c0f07d62, DIAGNOSTIC start-projection variant), settle_pen.py (9a04fa57, Isaac 3 s settle, nodes-in-plate + drift), sp_pub.json / sp_proj.json.
- Still waiting on the 13:48Z DECISION (A twin rebuild recommended). Plug reseat rig and tf rig (f7ctf19/22/24) running.

## 2026-11-15T14:25Z REQUEST GATE re-run (evaluator): mech_runtime fe9961e8 on the deployed tape-film exporter 629ca18c
- Live usd_export is now 629ca18c (tf2 deployed, verified md5 on l4j). The gate hold condition (08:47Z) is met.
- Candidate unchanged: gs://rss-frozen1000-sync/scratch/f7c/rt_gate/ (mech_runtime.proto_fe9961e8.py, base live 10991b7b = still live, verified).
- Readout validation for the new exporter's iteration counts (cal9, 128 its @960 Hz, both tape materials): 0.05-0.98 N reads 0.89-1.10 of the known load;
  below 0.05 N the absolute error is ~0.01 N (08:52Z NOTE). 019fd9b5 at 255 its: 1.10.
- The gate must use the re-exported tape scenes (tf2): 3696cdb0 and 019fd9b5 seg_2 are being republished now with kit 08f12c7a (see the next entry).

## 2026-11-15T14:25Z inbox 14:14Z: tape bundles republish with kit 08f12c7a started
- Chain PID 3317472 (~/rss/fixes/f7c/pubkit4): publish_fix.sh v3 74a5553d, base = my fixes_staged dirs, 3696cdb0 first, then 019fd9b5 seg_2 (~30-60 min each).
  REQUEST RELEASE follows when both return rc=0.

## 2026-11-15T14:50Z REQUEST RELEASE: tape goals republished on kit 08f12c7a (tf2), both PUBLISHED
- publish_fix.sh v3 (kit filmtk 08f12c7a, pipe 05fb206e, live usd_export 629ca18c), base = my fixes_staged dirs, peeled goals:
  - egoinfinity__raw_3696cdb0f993: L1 13/16 -> 16/16, out scene.usda d795d856; staging gs://rss-frozen1000-sync/fixes_staged/egoinfinity__raw_3696cdb0f993 (VERIFY by kit).
  - openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2: L1 3/4 -> 4/4, out scene.usda 0eed3517; staging gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2.
- Both have goal-only changes (DIFF.patch empty, d41d8cd9). Please release out/<sid> for both. Logs ~/rss/fixes/f7c/pubkit4/pub_*.log.

## 2026-11-15T15:05Z DECISION: GX011526 tf2 regression (release_liner containment) = goal pose artefact, not the exporter
- Cause: the goal (tri1 goal_used.json, same in the shipped goal) poses release_liner at [0.3, 0.03, 0.76]. level1 applies it as the
  PRIM translate, but the liner's points are stored in world coordinates (prim at identity, points at z 0.7529, centre -0.085,-0.035).
  So the liner starts at z 1.513 and is DROPPED 0.75 m into the orange_box bin (floor 8 mm thick, top z 0.758). Trace (per sample):
  start z 1.513 in every arm.
- What each arm does with the drop (L1 2 s, same twin + tri1 goal, private doab copy with liner point stats):
  - pre-pkg6 export (passing, liner E 2.7e8 Pa, bend 5.4e9 = almost rigid): lands flat at z 0.7585 at x 0.19-0.25 (not at the goal x 0.3) -> 4/4.
  - pkg6 only (real liner E 2e7, 64 its): tunnels partly through the 8 mm bin floor (z 0.747-0.762) -> fraction 0.09, 3/4.
  - tf2 (real liner, 250 its): goes through bin floor and worktop, ends on the floor (z 0) -> 0.0, 3/4.
  - old material at 250 its: bounces to z 1.45 -> 0.0. A 0.75 m free fall (3.8 m/s, no air drag) into a thin box is not a valid test.
- Check: corrected goal (liner centre at the intended [0.3, 0.03, 0.76] -> prim translate [0.385, 0.065, 0.0071]):
  tf2 bundle 4/4 (liner flat at z 0.7585, centred at 0.30, 0.03), pre-pkg6 bundle 4/4. The exporter change is not the cause.
  gs://rss-frozen1000-sync/scratch/f7c/gx011526/goal_fixz.json (md5 95da94e9) + l1_tf2_goal_fixz.json.
- Options: A (recommended) goal owner replaces the liner pose with [0.385, 0.065, 0.0071, 0,0,0,1] (goal_fixz.json) and GX011526 is republished
  on tf2 -> 4/4. B evaluator: level1 places a deformable's goal pose by its point centroid, not the prim origin (fixes every deformable goal
  written this way; changes the meaning of existing goals -> evaluator's call). C hold GX011526.
  I recommend A now and B as a NOTE to the evaluator (other deformable-pose goals may be dropping films the same way).
- Side finding (no change proposed): a real thin film hitting a thin static box at ~4 m/s can tunnel through it (surface deformables have no CCD).
  This only shows up with drops like this one.
- Files: ~/rss/fixes/f7c/gx26 (res/, run2.sh, trace logs).

## 2026-11-15T15:34Z DECISION: tri2 ef6fe8df strip flip = explicit pin-feedback instability in RSS (SuperDex bridge), not the twin
- Repro (tri2 diag): flap_carrier_bond alone flips the 2 g strip 180 deg in 3-5 control steps; liner_adhesion alone flings it metres away; no sticks = stable.
- Cause (robosimstudio engines/superdex/bridge.py 03aa66e3 `ride(feedback=True)` + engines/feedback.py 31a28edf): a stick's bond pulls are handed
  back to the rigid body EXPLICITLY, one control step late, as a zero-order hold. SEAL_500HZ = 50 Hz control (dt 20 ms). Stability needs
  K dt^2 / m well under 1. Here: liner 45 bonds x 50 N/m on 2 g -> ~450; flap ~60 N/m -> ~12. Rotation is worse: the strip's inertia about its
  long axis is ~4e-8 kg m^2, and the shaping caps only the linear dv (feedback_dv_max 20 m/s for the bag host), not the torque.
  The bridge docstring already names this limit: "not for a light body the cloth holds back: a 2 g strip ... flung off (K dt^2/m in the hundreds)".
- Options:
  A (recommended, modelled): implicit (backward-Euler) hand-back for fed pins. Each bond's force is evaluated at the body's predicted end-of-step
    motion: v1 = (M + dt^2 Kg)^-1 (M v + dt (F_ext + f)), f_i' = f_i - k_i dt (v1_lin + w1 x r_i), with M the body's 6x6 mass, Kg = sum k_i J_i^T J_i.
    Same equilibrium (a resting strip still feels its exact load); heavy bodies unchanged (k dt^2/m << 1 -> f' = f). No new numbers.
  B: re-host the strip on SuperDex (rigid-as-shell) so the bond is in one implicit solve: a bigger engine change.
  C: leave it: sticks on light bodies can't be built (blocks l2a liner peel).
- Changes shared RSS core (owner = RSS maintainers / whoever deploys robosimstudio), so I'm waiting for the go-ahead. Meanwhile I'm building A as a
  probe-side monkeypatch (no shared code touched) to show tri2's settle before/after.

## 2026-11-15T15:37Z tri2 ef6fe8df: option A prototype works (dev monkeypatch, no shared code changed)
- Same staged tri2 twin (flap hold 1.0, liner hold 50, strip 2 g), RSS settle, 30 control steps (0.6 s):
  base: strip thrown to (-6.6, -3.3, 8.7) m by step 12, bag torn up to z 2.1 m (SuperDex linear solver no longer converges).
  A (backward-Euler hand-back of the bond pulls, body's 6x6 mass + gravity): strip still at (0.568, -0.150, 0.7664), q identity, bag and liner
  unchanged (z within 0.2 mm) through step 30.
- Files: gs://rss-frozen1000-sync/scratch/f7c/tri2_feedback/ (probe_impl.py = the patch as a wrapper around SuperdexBridge.tick/pin_reactions; base.out, impl.out).
- Still to do before a deploy request: run it in robosimstudio itself (bridge.py), check a known load (strip held by bonds only, weight vs bond sum),
  and run regressions on scenes with fed pins (labels, sticks, soft joins). Waiting for the 15:45Z DECISION before I edit shared RSS code.

## 2026-11-15T15:44Z NOTE: soft plug unplug + re-plug now work in Isaac (019ff06f t0000 pickup_ribbon_plug, rig on the live-exporter bundle)
- Unplug: breaks at 2.02-2.28 N (break_force 2 N; one-step overshoot), attachment off, ribbon free.
- Re-plug, first try (proto_plug 560dcf13): the seat trigger fired (node 1.97 mm out / 1.31 mm to the side, pos_tol 2 mm), but the zip-in did nothing.
  PhysX reads an attachment's anchors once, at parse, so rewriting localPositionsSrc1 mid-run is ignored (node stayed 2.4 mm out).
  This is the same PhysX limit as the tape bonds.
- Fix (rt/proto_plug2/mech_runtime.py d38ec46c): the exported soft attachment stays as the state carrier (typeless, attachmentEnabled = plugged).
  Physics runs on <attachment>_liveNNNN prims, and the 0.2 s zip-in is 8 prims made mid-run along the draw-in path (each new one on, the old one off).
  rs4: seat at 1.78 mm, node drawn home 1.26 -> 0.63 -> 0.20 -> 0.00 mm over 0.2 s, then held at 0.0 mm for 1 s. Standing readout after the re-seat is
  0.75 N (< 2 N), from the stretched ribbon left by the rig's drive.
- Rig: plug/rig/plug_test.py (--reseat --seat-mm), results plug/rig/rs3.json, rs4.json. Not in the fe9961e8 gate. It becomes a 2nd runtime gate
  candidate together with the restick extension once fe9961e8 passes.

## 2026-11-15T15:54Z DECISION: ef6fe8df fed-pin fix. Simple backward-Euler passes the hanging tests but fails the heavy-body check; options
Staged copy ~/rss/fixes/f7c/rssfb/stage (robosimstudio package; base bridge.py 03aa66e3, feedback.py 31a28edf). Test tests/known_load.py:
a strip under a paper label (rss.stick, no break), label gripped and lifted 30 mm, or left on the table. Ratios are the bond sum handed to the body / its weight.
- Base: lifted 2 g and 50 g strips both explode (thrown ~4 m).
- v3 (bridge_v3.py 4dbc9b29 + feedback a78df376: implicit bond pulls with the weight as the outside force; the bond wrench skips the EMA ramp, which
  would re-lag it):
  - hanging 50 g, hold 50: 1.000 (exact), tilt 0. Hanging 2 g, hold 2000 (the default): 1.005 (within 1%), tilt 0.
  - tri2 settle: stable (also in the earlier monkeypatch). Seal/stick CPU unit tests 4/4 OK (same as base).
  - FAILS the heavy-body check. A 0.2 kg block lying on the table with its label stuck on: the bonds are slack (raw ~0), yet the body is handed
    0.99 x its weight upward (hold 2000) or 0.03 x (hold 0.5). The rigid solver's table contact isn't visible to the bridge, so the solve assumes
    free fall and moves the table's support onto the bonds. A labelled box would then lose its table friction. Not shippable.
- v4 (bridge_v4.py fb4fea90: outside force estimated from the body's last-step velocity change minus the bond wrench handed then):
  steady states come out right in theory, but it is unstable for light bodies (2 g strips flip / fly). Rejected.
- Also seen: a 2 g strip at hold 50 still gets kicked once by the SOFT CONTACT hand-back (label touching the strip: 0.38 N, 190x its weight,
  explicit path, 20 m/s cap). Same explicit mechanism, separate path, not in this fix.
Options:
  A1 (recommended): v3 plus the rigid solver's own last-step contact wrench on the body as part of the outside force (MuJoCo contact_force, which
     core/probes/contact.py already reads), so a table under the body is accounted for. Then f'=f for any supported body at rest, and hanging
     bodies are as v3. Needs plumbing from the MuJoCo solver into the SuperDex bridge (engines/host.py). Bigger than a one-file fix (~1 day incl. tests).
  A2: apply v3 only to bodies with no rigid contact in the last step (hanging / held by cloth); otherwise use the explicit path as today.
     It switches between models, so it has the same plumbing need (contact flags) and is less clean. Not recommended.
  C: stop here; tri2's sticks on the 2 g strip stay unbuildable.
Waiting for your choice. Files: ~/rss/fixes/f7c/rssfb (stage/, bridge_v3.py, bridge_v4.py, feedback_v3v4.py, tests/known_load.py, kl_*.out, res_v4/).
- Add-on: v4 keeps tri2's settle stable for 100 steps (2 s) and passes the 4 CPU unit tests, but still fails the 2 g known-load test, so it stays rejected.
  The staged copy is back on v3 (4dbc9b29).

## 2026-11-15T15:55Z WAITING: DECISIONs ef6fe8df fed-pin (15:54Z, A1 recommended), GX011526 goal (15:05Z), 6dd (13:48Z); RELEASE 14:50Z; gate re-run fe9961e8 (14:25Z)
- Still running (mine): tf rig PID 1818805 (f7ctf22/24 rig peel; results get appended to the 13:40Z tf2 REQUEST).

## 2026-11-15T16:05Z NOTE: fe9961e8 deploy seen (live md5 verified); 2nd runtime candidate merged; tape-film rig results (append to 13:40Z tf2 REQUEST)
- Live isaac_doab/level2/mech_runtime.py = fe9961e8 (checked on l4j). Peel/unplug follow-up started.
- 2nd gate candidate = fe9961e8 + restick (proto_next4: pressed bonds become their own attachment prims, load readout rebuilt on press)
  + soft plug unplug/re-plug (proto_plug2: _SoftJoin, staged zip-in prims). 3-way merge was clean: ~/rss/fixes/f7c/rt/gate2/rt/mech_runtime.py md5 43871c51.
  Re-running the 3 dev rigs on the merged file (plug unplug+reseat, 3696 far peel, restick b_peeled repeel), PID 136144, ~45 min.
  Then pool A/B on the tape/label + plug scenes and REQUEST GATE (base fe9961e8). Will use l2op's rebuilt L2 toolkit id when relayed.
- Tape-film exporter (tf2) rig, old b91c4766 vs new 629ca18c exporter, runtime fe9961e8 (bonds left at end; same rig on both arms):
  3696 far 1/1 left, peel12 31-32 vs 29-32, tshear 65 hold both; 019fd9b5 far 11 vs 13, peel12 169 vs 156, tshear 312 hold both;
  019ff5d7 far peels both, tshear hold both; GX011526 liner peels fully even in tension shear in BOTH arms (runtime front law for non-tape sticks, known, later);
  f7ctf18 / 150570 t0055 sticks are built peeled (0 bonds, nothing to test). f7ctf24 (reka) still running.
  -> the iteration change does not change rig peel/shear outcomes; no new regression.

## 2026-11-15T16:10Z NOTE: runtime gate-2 A/B posted to the pool (8 jobs, band 4)
- base = live mech_runtime fe9961e8, cand = gate2 merge 43871c51 (restick + soft plug). Pkg jobpool/inputs/f7c/rtpkg3.tgz 3de95e61, rtjob3.sh 0129aec1.
- f7cg201 plug (019ff06f t0000 unplug + re-seat, expect base: soft attachment unsupported / cand: unplug ~2 N, re-plug, zip-in),
  f7cg202 restick (3696 film_1 built peeled: press, release, re-peel), f7cg203-08 as-built peel/shear on the 6 rv sticks (cand must match base).
- When in: REQUEST GATE (evaluator) + DEPLOY (1zb) with the table. Local sanity run of the same file still going (PID 136144).

## 2026-11-15T16:00Z NOTE for fg1: 'no film nodes inside plates at start' probe (6dd5c6df, route A)
- Probe: gs://rss-frozen1000-sync/scratch/f7c/thin/inbox_pts.py (md5 d4931d17). Usage (Isaac python, pxr): inbox_pts.py BUNDLE [film_glob] [box_glob]
  BUNDLE = exported isaac bundle dir (reads BUNDLE/scene.usda START state); prints per film the nodes inside each rigid box collider (signed OBB depth).
  Pass = 0 nodes in any payload box. Reference: published 6dd on faeb6dd5 had 7-282 nodes per parcel film, depth up to 4.9 mm.
- settle_pen.py (same dir) = 3 s Isaac settle reporting nodes-in-box start/end + payload drift (sp_pub.json / sp_proj.json are the baseline numbers).
- Ack 15:57Z: A1 (ef6fe8df) started after the gate2 peel/unplug work; GX011526 and 6dd nothing more from me.

## 2026-11-15T16:20Z ef6fe8df fed-pin A1: known-load tests pass (contacts as constraints); regression A/B posted to the pool
- Staged robosimstudio (live untouched): superdex/bridge.py 8ce52e3e (live 03aa66e3), feedback.py a78df376 (live 31a28edf).
  Files, tests, results: gs://rss-frozen1000-sync/scratch/f7c/tri2_feedback/a1c/.
- Implementation note, please flag if you object: adding the last-step contact wrench as an outside FORCE (the literal A1) fails.
  The table's reaction is itself the answer to last step's hand-back, so it gets counted twice and ratchets: 2 g strip, stick hold 50,
  label lifted 30 mm -> strip pinned to the table, hand-back +29.7 x weight downward. So the rigid solver's last-step contacts
  (MuJoCo points, normals, friction, gaps) go into the implicit solve as what they are: unilateral constraints with a friction cone
  (small projected Gauss-Seidel per fed body). Same data, same equilibrium, no new numbers; with no contacts it is exactly v3.
- Known-load tests (bond hand-back vs weight):
  hanging 50 g 1.000; hanging 2 g (hold 2000) 1.0046 (within 1%);
  200 g block resting on the table: f' = f exactly (v3 moved the full weight onto the bonds, -0.99 W);
  200 g block, label pulled sideways 2 and 10 mm: the block slides until the pull drops below mu*m*g (0.92 N < 1.18 N), then holds
  by friction with f' = f. LIVE code: the same block is thrown 4 m.
  Open: 2 g strip with a soft hold (50) keeps bouncing 0-100 mm (bounded). This is the same as v3; live diverges.
  Unit tests tests.test_mechanism_seal_cpu OK. tri2 staged twin: stable for 100 steps (live flips the strip and throws it by step 12-30).
- Regression (fed pins: sticks/labels/soft joins), old = live vs new = staged, same twin:
  RSS run 300 steps (body poses, NaN), and, if the twin has fed pins, export (live exporter 629ca18c, settle 100) + isaac_check + level1.
  27 pool jobs 5_f7c_f7cfb01..27 (24 tape/label scenes + GX011526 + ef6fe8df staged twin + plug t0000). fbjob.sh 2a767c9d, fbpkg.tgz 4e2e1f8e.
  Gate REQUEST after the results.
- Soft-contact explicit kick (separate later item, NOTE only): the SuperDex mirror contact wrench on fed bodies is still handed back
  explicitly (ramped EMA path). With this change it is the remaining explicit term on very light bodies.

## 2026-11-15T16:21Z gate2 (mech_runtime 43871c51 = fe9961e8 + restick + soft plug) interim; tf rig complete
- Soft plug t0000 (pool 01 + local): base marks it unsupported. The candidate seats it, unplugs on the pull, re-seats and holds (gap 0.0).
  Restick (pool 02): candidate re-presses 22 bonds on relay vs 1 in base.
- As-built tape sticks (pool 04 3696 film_2, 06 019fd9b5): base and candidate are identical in every phase (far, peel, peel12, pshear, tshear).
  So there is no regression on the tape peel that was just deployed. Local drive rig far (3696 film_1): candidate peels 65 -> 0.
- 08 (019ff5e2 label) failed on a transient pkg fetch; reposted as f7cg208r. 03, 05 and 07 are still queued. GATE REQUEST follows when they are in.
- tf rig f7ctf24 (reka t0370 label): the label is built peeled (0 as-built bonds), so every phase is 'peeled 0' in both arms. No information there;
  the reka restick needs the rig placement step (parked). tf rig table complete: no old-vs-new exporter change on any stick scene.

## 2026-11-15T17:00Z REQUEST: GATE + DEPLOY mech_runtime gate2 (restick + soft plug unplug/re-seat), cand 43871c51 on live fe9961e8
- Base = live isaac_doab/level2/mech_runtime.py fe9961e88a963f7c6968005a7736fe7d (verified on l4j 17:00Z). Candidate = 43871c516f04c2e7b97f81c4ac982127
  = fe9961e8 + restick press law (sticks built peeled re-press, pressed bonds get their own attachment prims + load readout) + _SoftJoin
  (params.soft attachments: RSS opening law vs break.force, unplug, re-seat within pos_tol after release_pos_tol, staged zip-in). L2-only (level1 does not import it).
- Package: gs://rss-frozen1000-sync/scratch/f7c/rt_gate2/ (cand, base, cand.diff 353 lines, plug_test.py rig, plug.json, far.json, MD5SUMS).
- Pool A/B (base vs cand, jobs out/f7c/f7cg201..08r):
  - 01 plug raw_019ff06f seg_3 t0000: base = mech unsupported (never unplugs); cand: plugged at rest (0.016 N), unplug at 2.14 N (break 2 N), re-seat at t 19.6 s, plugged at end. Local run: unplug 2.03 N, re-seat, plugged.
  - 02 restick (3696 film_1 built peeled): base presses 1 bond, cand 22 (and they peel again on repeel).
  - 03-08r as-built tape/label sticks (far/peel/peel12/pshear/tshear): 03 04 05 06 08r identical to base bond-for-bond; 07 peel leaves 2 vs 12 bonds, tshear 52 vs 51 (no change in pass/fail).
  - Local: far peel 0/65 (= fe9961e8), rp repeel ok.
- Ask: evaluator L1/L2 gate on cand 43871c51, then 1zb deploy to isaac_doab/level2/mech_runtime.py.

## 2026-11-15T17:00Z ef6fe8df fed-pin fix (A1c) regression: interim, NOT clean yet
- 25/27 pool results. RSS probe crashed in 19 jobs (twins import their local environment.py; my probe did not put the twin dir on sys.path).
  Export+check+L1 still ran there: identical old vs new on all 19. Probe fixed; those 19 reposted as f7cfbNNp (pkg 9fb5c143).
- Where the probe ran: 02 GX011116 old NaN (stock_blanks) -> new none; tri2 staged twin: RSS probe old diverges (strip 144 m) -> new max 4 mm (fix works in RSS).
- BUT tri2 staged twin new-arm EXPORT settle hits a superdex "Solution explosion" and the 2 g adhesive_strip is exported off the table
  (Isaac rest drift 0.18 m, check FAIL; old arm passes). Debugging locally now (export settle path vs the probe path). Gate REQUEST held until fixed.

## 2026-11-15T17:05Z ef6fe8df fed-pin A1c: tri2 export explosion does NOT reproduce locally
- Same staged twin, same staged bridge 8ce52e3e, same live exporter b91c4766, on l4j: new-arm export x2 -> no superdex explosion, adhesive_strip
  at its built pose (0.568,-0.15,0.766), liner_adhesion + flap_carrier_bond both 'stuck' (the old arm exports liner 'peeled' after diverging);
  isaac_check OK, max rest drift 0.15 mm (old arm 1.27 mm). RSS probe chunked 20 and 100 steps also stable.
- The one failing run was pool host rss-pool-s6. Repeats posted (f7cfb26r1/r2) to see if it is host/nondeterministic. 19 fixed-probe repeats (f7cfbNNp) queued.
- GATE REQUEST for the fed-pin fix follows when those are in.

## 2026-11-15T17:06Z WAITING: pool results f7cfb21/f7cfbNNp/f7cfb26r1-r2 (since 17:00Z), evaluator on gate2 43871c51 (since 17:00Z), film-agent 39fc7ea2 twin NOTE, l2op toolkit id

## 2026-11-15T17:15Z NOTE: b0d62d1d fr_filmres 17/21 -> 3/21 is a GOAL point-count mismatch, not film contact
- l1_patched/level1_result.json goal_errors: "deformable_points bag_1/2/3: point count mismatch: goal 478 vs /root/Deformables/bag_N 1879".
  The bag goal shapes were never applied, so bags stay at their START pose (y -0.457, flat on the table) and every bag/band containment
  and upright check fails (0.0). The FEM bands were placed at their goal poses but the bags were not there. No contact physics was tested.
- The refined sim mesh keeps the 478 original vertices first; all 1401 new vertices are exact midpoints of two original vertices
  (checked on bag_1 restShapePoints). So the goal's bag shapes can be carried onto the 1879-point mesh exactly by the same midpoint
  rule (the film-res step should emit the split map and remap goal deformable_points; or level1 apply_goal interpolates when the
  sim mesh is a refinement). Owner: film agent (fr_filmres) / fg1 (goal). Nothing in the exporter or contact needed for this.
- Real contact test of fine film vs FEM rings only after the remapped goal runs. I will then look at band-vs-film contact if it still fails.
- FYI for my fed-pin f7cfb26 pool explosion: the film agent's finding (RSS export settle on mujoco_warp GPU is nondeterministic for
  loose rigid pieces) fits my "local x2 clean, pool s6 exploded" result. Repeats f7cfb26r1/r2 will tell.

## 2026-11-15T17:35Z fed-pin A1c regression: job bug found, corrected batch posted
- My fb regression jobs (pkg 9fb5c143 and earlier) had a harness bug: the export step ran `python -m rss_isaac_export` from the live
  robosimstudio dir, so cwd shadowed the staged copy and BOTH export/check/L1 arms ran the LIVE bridge. The RSS-native probe arm was correct.
  So the pool "new-arm export explosions" on tri2 ef6fe8df (3 pool runs) were the live code, not A1c. Export/check/L1 A/B so far = void.
- Valid so far (probe, RSS-native 300 steps): 23 of 27 scenes have no fed pins -> A1c path not exercised, identity by construction;
  GX011526 (193 fed pins) old = new; tri2 ef6fe8df (192 fed pins) old diverges (excursions up to 1.7e6 mm) vs new stable (max 4.1 mm), 3/3 runs.
- Fixed: fbjob.sh c316a8c5 (python -P + guard: new arm must import the staged robosimstudio, else FAILED), fbprobe chdir to the twin
  (4 twins read assets/*.json relative to cwd), pkg fbpkg.tgz d8396327. Re-running export/check/L1 A/B on the scenes with fed pins or unknown fed count:
  queue 5_f7c_f7cfb{01,12,16,21,23,25,27}v3 + 26w3, local f7cfb26v3. Gate REQUEST for the fed-pin fix follows these results.

## 2026-11-15T17:55Z fed-pin A1c: first valid export A/B (tri2 ef6fe8df) = failing-then-passing
- f7cfb26v3 (fixed harness, new arm verified importing the staged robosimstudio), staged tri2 twin, 192 fed pins, pool env (SUPERDEX_THREADS=4):
  live bridge 03aa66e3: export settle 7 superdex explosions, 5 bodies + 1 deformable reset; Isaac check FAIL (drift 1.00 m); L1 2/9 (6 clips + bag containment).
  A1c bridge 8ce52e3e: 0 explosions; check PASS (0.15 mm); L1 9/9. Probe: old excursion 1.1e5 mm vs new 4.1 mm.
- Pending: pool v3 jobs 01 12 16 21 23 25 26w3 27 (scenes with fed pins or unknown count). GATE REQUEST after those.

## 2026-11-15T17:46Z fed-pin A1c pool v3: 5/8 in, all clean so far
- 26w3 (tri2 staged twin, 192 fed pins, pool host s12): old probe blows up (strip 43 m), check FAIL; new probe 4.1 mm max, check PASS (0.14 mm), L1 9/9 both.
  Confirms the local 17:55Z result on a pool host.
- 25 GX011526 (193 fed pins): old = new (probe, check 1.45 mm both, L1 4/4 both).
- 01, 16, 23 (0 fed pins): identical probes (end diff 0.0 mm) -> A1c is identity without fed pins.
- Pending: 12v3, 21v3, 27v3 (claimed). GATE REQUEST after those.

## 2026-11-15T18:02Z fed-pin A1c regression: 12v3 in (identity), 21v3/27v3 still running on pool
- 12v3 (019fe10f seg_2, 0 fed pins): no export/L1 (job only exports scenes with fed pins). Probe end positions differ up to 55 mm
  (loose cases), but the old arm alone already moves 126 mm and this probe runs mujoco_warp on GPU, which the film agent found
  non-deterministic for loose rigid pieces. Code check: with 0 fed pins the new bridge never calls the new solve (gated by `self._fed`),
  and feedback.py only adds a zero `_direct` term. So the difference is GPU run-to-run noise, not A1c.
- GATE REQUEST follows when 21v3 and 27v3 are in.

## 2026-11-15T18:20Z REQUEST GATE + DEPLOY: ef6fe8df fed-pin implicit hand-back (A1c), robosimstudio bridge.py + feedback.py
- What: fed-pin bond pulls are handed back to the rigid body implicitly (backward Euler) with the rigid solver's last-step contacts as
  unilateral constraints + friction cone (approved A1). Same equilibrium, no new numbers. Only active when a scene has fed pins.
- Files (live base -> candidate): engines/superdex/bridge.py 03aa66e3 -> 8ce52e3e; engines/feedback.py 31a28edf -> a78df376
  (live still 03aa66e3 / 31a28edf at 18:20Z). Bundle: gs://rss-frozen1000-sync/scratch/f7c/tri2_feedback/a1c/ (candidate + base files,
  known_load.py, known_load2.py, run_v.sh, results.tgz; regression/list.txt c47470f3, regression/fbjob.sh c316a8c5).
- Known-load tests (strip held by bonds only, bond sum vs weight): 50 g 1.000, 2 g (k 2000) 1.0046 -> within 1%. Heavy body: 200 g block
  resting on the table, k 2000 and k 0.5: f' = f (difference 0). Friction: block slides while pull > mu m g, then holds f' = f (base: block flies 4 m).
  2 g strip on a soft bond (k 50): bounded, base diverges. Unit tests OK.
- Fed-pin regressions (27 scenes: 24 tape/label + GX011526 + tri2 staged twin + plug t0000; pool, harness forces the staged copy):
  tri2 ef6fe8df staged twin (192 fed pins): base probe blows up (strip thrown 43 m), check FAIL, L1 2/9 -> candidate stable (4 mm), check PASS, L1 9/9
  (local and pool host). GX011526 (193 fed pins): same as base (check, L1 4/4). Plug 019ff06f t0000 (1 fed pin): same (L1 4/4, end diff 0.5 mm).
  Scenes without fed pins: identical (the new solve is not called). One scene (019ff620 t0261, f7cfb21v3) still running on the pool; I append it.
- Ask: evaluator gate (level1 suite), then 1zb deploy, then l2op rebuilds the toolkit. Separate later item (NOTE only): the soft-contact explicit kick.

## 2026-11-15T19:20Z NOTE: A1c 2 g / k=50 answer: the fed-pin implicit solve is right; the swing comes from the explicit soft-contact hand-back
(1) Cause. It is not transient and not backward-Euler damping. In the 2 g / k=50 rig the strip never settles: z swings 0-118 mm until t=4 s,
  so "-3.87x weight" is an average over a bounce, not a steady load. A per-step trace (rssfb/lowk/tr_k50.out) shows where it starts: after the
  lift stops (t=1.0 s), the SuperDex contact force of the label on the strip (the mirror path, handed back explicitly one control step late,
  NOT the fed pins) grows every ~4 steps: -0.002, -0.004, -0.013, -0.38 N, then -170 N at t=1.54 s (clipped to 2 N by the shaper). The strip
  is then kicked off the bonds and bounces.
  Proof by switching only that path off (diagnostic, tests/known_load_nc.py: the strip mirror's two_way=False, fed pins unchanged):
    2 g / k=50:  hand-back -1.000x weight, z 30.58-30.60 mm, tilt 0 (with soft contact: 0-118 mm, 18 deg)
    2 g / k=200: hand-back -1.000x weight, z 30.59 mm, tilt 0 (with soft contact: strip ends 266 mm up)
  With the soft contact on: k=500 and k=2000 are fine (1.007x / 1.005x), k=50 and k=200 swing. Base (live) diverges in every case.
  So the low-k fault is the "soft-contact explicit kick on light bodies", which now belongs to f7c2. The fix is f7c2's planned one: put the
  soft-contact (mirror) rows into the same implicit body solve (_implicit_pulls). The fed-pin part of A1c needs no change, and
  bridge 8ce52e3e will NOT change again before the gate (answer to 18:45Z: f7c2 can rebase once, on 8ce52e3e).
(2) Census. tri2's own twin (ef6fe8df) IS in this regime: strip 2 g, 75 bonds (release_liner 50 N/m a node + plastic_bag 1 N/m),
  K dt^2/m = 456. It rests fine on A1c (pool + local: 4 mm, check PASS, L1 9/9) and blows up on live. But a liner peel that lifts the
  strip would meet the same soft-contact kick until f7c2's fix lands. GX011526 and plug t0000: per-body numbers follow with the census.
  Corpus census running now (live robosimstudio, build only: every fed pin's body mass, k per node, total K, K dt^2/m) on the
  341 twins that have a stick/tape/join/plug/snap/coupler plus a soft part: 1 job local (f7ccen00) + 9 pool jobs. Table follows.
  Recommendation: deploy A1c as a strict improvement (live explodes in every one of these cases; A1c is exact once the soft-contact
  path is out). Treat the low-k swing as f7c2's soft-contact item. Light-body peels (tri2 liner) should wait for that fix.

## 2026-11-15T19:25Z NOTE for f7c2 (via coordinator) + restick tolerance route + A1 ETA
- Pointers for f7c2 (all on l4j, read-only for them):
  staged robosimstudio with A1c: ~/rss/fixes/f7c/rssfb/stage (engines/superdex/bridge.py 8ce52e3e; _implicit_pulls ~line 1866,
  _contact_rows / _solve_contacted ~1151-1240; the explicit soft-contact (mirror) hand-back is the loop at ~1290 in tick()).
  Tests: ~/rss/fixes/f7c/rssfb/tests/known_load.py (MASS HOLD SECS; KL_LIFT, KL_TRACE), known_load_nc.py (KL_NOCONTACT=1 turns off the
  mirror hand-back), known_load2.py (friction), run_v.sh (full set). Low-k evidence: ~/rss/fixes/f7c/rssfb/lowk/*.out.
  One scheme: f7c2 adds the soft-contact (mirror) rows to the same body solve in _implicit_pulls (as a stiffness block and/or
  constraint rows next to the fed-pin Kg and the MuJoCo contact rows), rebased on 8ce52e3e. Its acceptance test: known_load.py 0.002 50 and
  0.002 200 with soft contact ON must match the KL_NOCONTACT result (hand-back 1.000x weight, z steady 30.6 mm, tilt 0).
- A1 ETA: A1c (8ce52e3e / a78df376) is done and in the gate; it will not change. The low-k swing belongs to f7c2's soft-contact work.
  Census table: ~1-2 h (pool).
- Restick tolerance (l2a DECISION a): I will post it as a SMALL FOLLOW-UP GATE on top of gate2 43871c51, so 43871c51 does not
  restart. Candidate ~/rss/fixes/f7c/rt/gate3/rt/mech_runtime.py d9c0e545: the built-peeled press law measures node-to-body distance
  net of sheet restOffset + that collider's restOffset (unauthored/auto = 0). Rig test running; GATE REQUEST follows.

## 2026-11-15T19:31Z fed-pin A1c gate: last regression scene in (019ff620 t0261, f7cfb21v3) = same
- Export, Isaac rest check and L1 same in both arms: check ok (drift 11.2 mm live vs 9.9 mm A1c), L1 4/4 vs 4/4. The RSS probe crashed in
  both arms on this twin (no probe.json), so there's no fed-pin count from it. That fits the 0-fed result from the earlier run, and both arms give the same bundle results.
- So all 27 regression scenes are done: tri2 failing->passing, every other scene same or noise. The 18:20Z GATE REQUEST stands (8ce52e3e / a78df376).

## 2026-11-15T19:31Z Restick tolerance (l2a DECISION a): first candidate NOT clean, still working
- Candidate rt/gate3/rt/mech_runtime.py d9c0e545 (on gate2 43871c51): the press law for a stick built peeled measures node-to-body
  distance net of sheet restOffset + collider restOffset.
- Rig b_peeled (3696 film_1, bonds removed, lay down / release / re-peel): gate2 ends the release with 16 bonds held; d9c0e545 presses about as
  many nodes early in the lay-down (9-13), but they let go again (stretch 4-5 mm) and it ends with 0. Both arms also chatter
  (restick/peel every ms during the lay-down). Likely cause: with the offset, nodes bond while still sliding in on the driven sheet, at
  an anchor they then slide off. Next: anchor a pressed bond at the node's contact point projected onto the surface (+ the gap), and
  check the lay-back law. No follow-up GATE REQUEST until the rig passes.

## 2026-11-15T19:47Z NOTE: census handed to tri2; my local census stopped
- Per the 19:44Z inbox, tri2 does the light-body / soft-hold census. I stopped my local census run (own PIDs) to bring l4j load down (52/32).
- Partial result, 20 of 37 scenes in part_00 (~/rss/pool/f7ccen00/res/*.json): 1 fed pin found (0e4b68eb usb_cable, 60 g, K 8000 N/m). Not light and not soft.
  My pool jobs f7ccen01-09 are already claimed and keep running. Results will land in jobpool/out/f7c/f7ccenNN/res/<sid>.json, and tri2 can use them.
- The 2 g / k=50 explanation is in the 19:20Z NOTE: it is the explicit soft-contact hand-back, not the fed-pin solve. f7c2 owns that.
- Now working on: restick tolerance gate3 v2 (f45e7e9e). Its rig run is in progress (rt/gate3/rp2.json).

## 2026-11-15T20:10Z Restick tolerance gate3 v2: one rig run is not enough to judge; repeats posted to the pool
- gate3 v2 (mech_runtime f45e7e9e on gate2 43871c51: bond distance net of contact rest offsets; the pressed bond is anchored at the surface point plus the rest gap) on the b_peeled rig:
  relay 7 bonds, release 2, re-peel 2 left (stuck). The gate2 reference run gave relay 3, release 16, re-peel peeled.
- But this rig is not reproducible with the same law. The same restick law (proto_next4, = gate2 restick) gave release 4 and re-peel 6 stuck in an earlier run, and gate2 gave 16 then peeled.
  The pool gate2 run (f7cg202) gave 22 bonds. Restick and peel toggle every 1 ms step around the 1 mm tolerance. That toggling is already in gate2.
  So my 19:31Z 'NOT clean' (v1: release 0 vs 16) came from a single run and is not conclusive.
- Posted 6 band-4 pool jobs, each running both arms (base 43871c51, cand f45e7e9e; harness rtjob4.sh 0ada3ab1, pkg rtpkg4.tgz cba2a56d):
  f7cg3r1-3 (restick x3, giving 3 runs per arm), f7cg3p (soft plug), f7cg3s1/s2 (as-built tape 3696 film_1 and 019fd9b5; these must be identical, since the change only touches pressed bonds).
- If the restick runs show no regression beyond the base spread: REQUEST GATE f45e7e9e as a small follow-up gate after 43871c51.

## 2026-11-15T20:20Z REQUEST GATE + DEPLOY: mech_runtime restick tolerance (gate3 f45e7e9e on gate2 43871c51)
- What: l2a DECISION (a). When a stick built peeled is re-pressed, the node-to-body distance is now measured net of the contact rest offsets
  (label restOffset + that collider's restOffset), so a node resting in contact bonds. The new bond is anchored where the node rests (surface point + rest gap).
  Only the built-peeled restick path changes (84-line diff); as-built sticks and soft plugs are untouched.
- Base mech_runtime 43871c51 (gate2), candidate f45e7e9e. Package: gs://rss-frozen1000-sync/scratch/f7c/rt_gate3/ (mech_runtime.py, cand.diff, base copy, README, MD5SUMS, pool results).
- Pool A/B, restick rig (3696 film_1, bonds removed, press then re-peel), 3 runs, bonds held, base -> cand:
  relay 40/30/3 -> 37/32/21; release 34/23/3 -> 36/29/9; re-peel end 6/0/2 -> 33/3/5. The candidate holds at least as many bonds in every run;
  the rig spreads widely from run to run (base 3-34), so this is "same or better", not a precise gain.
- Identity checks: 019fd9b5 as-built tape (far/peel/peel12/pshear/tshear) gives identical bond counts in base and cand. Soft plug rig: both unplug and re-seat
  (pull peak readout 1.63 vs 1.82 N, run-to-run noise; the plug code is unchanged). 3696 as-built (f7cg3s1) is still running on the pool; I will append it.
- Live mech_runtime on l4j is still fe9961e8 at 20:20Z (gate2 deploy in progress); deploy gate3 only after 43871c51 is live.

## 2026-11-15T20:40Z gate3 f45e7e9e: last job in (append to the 20:20Z REQUEST GATE+DEPLOY)
- f7cg3s1 (3696 as-built tape film_1, pool host s14): base 43871c51 and cand f45e7e9e give identical bond counts in all 5 rigs
  (far 65->0 peeled; peel 39; peel12 29; push-shear 64; tension-shear 65), all finite. As expected: the change only touches bonds pressed at runtime.
- So gate3 evidence is complete: restick cand >= base on every run, as-built tape s1/s2 identical, plug unplug + re-seat in both arms.
  Package: gs://rss-frozen1000-sync/scratch/f7c/rt_gate3/ (cand f45e7e9e on base 43871c51 = live).

## 2026-11-15T20:40Z WAITING: evaluator on gate3 f45e7e9e (since 20:20Z) and fed-pin A1c bridge 8ce52e3e (since 18:20Z); no other open items in my queue

## 2026-11-15T21:18Z GX011112 snap breaks (tri4, item 2 of 20:44Z): cause found; first exporter-only fix is partial; DECISION follows
(1) A1c 2 g/k=50 (item 1) was already answered in the 19:20Z NOTE (explicit soft-contact hand-back kick, not the fed-pin solve; f7c2 owns it).
(2) GX011112, all on tri4's own bundle (scene.usda 94612b24, goal A, live level1 91b54a6f), local, files ~/rss/fixes/f7c/gx112:
  - Which limit trips: the linear force limit. breakForce inf -> 6/6 PASS; breakTorque inf -> still breaks; limits x64 (768 N) and bag films at
    32 iterations -> still break. So the reading is not just an iteration-scaling error (x32 vs x64).
  - When: on the FIRST physics step (step-traced probe level1). The goal puts the backing's tape film 0.11 mm above the floor, inside its
    0.5 mm rest offset, so PhysX pushes the whole carton (0.46 kg + bags) up on step 1, and that push goes through the 6 g backing's welds.
    Starting everything 1 mm higher (no overlap): both welds break at step 6, when the carton lands (0.11 m/s; about 40 N for one 2 ms
    step, about 20 N per weld against 12 N). Starting at the PhysX rest height (+0.34 mm): still breaks on step 1/6.
  - Why a real taped carton survives this: the weight and impact go through flap->backing CONTACT, and tape only fails under pull/peel/shear.
    In RSS this holds: a snap is a soft MuJoCo weld (break judged on its stretch), and MuJoCo keeps contacts between welded bodies.
    In the export, the weld is a rigid PhysX FixedJoint whose breakForce counts every constraint force, including compression and impact.
    Turning flap/backing collision on (collisionEnabled=1), even with a 0.1 mm rest offset so contact meets the mated adhesive gap,
    gives the identical trajectory: a rigid weld never lets the contact take load.
  - Exporter-only try (diagnostic, v/d6): snap = D6 joint, shear + rotation locked, along the tape normal a one-sided limit (no pull-off,
    push free), collisions on, backing rest offset 0.1 mm. Goal A: the step-1 break is gone (0 breaks through step 67), but one weld still
    breaks at step 68. 1 mm drop: one weld breaks at landing, the other at step 69. Partial. Repeats with each limit off are running to see what
    trips at step ~68.
  - No PhysX readout exists for a maximal joint's force (tensors API: articulation incoming joint forces and contacts only), so the
    runtime cannot apply the RSS law with a direct joint-force reading.
  Not blocking L1 (tri4's on-its-side goal B passes 6/6). A DECISION with options follows once the step-68 runs are in.

## 2026-11-15T21:21Z DECISION: GX011112 tape snap (taped carton breaks its bottom tape joints when standing on it)
What breaks it (all on tri4's own bundle, goal A, local runs, ~/rss/fixes/f7c/gx112/res/probe_*):
  1. Force: the rigid PhysX weld carries the carton's push and landing in compression (real tape and the RSS snap pass that through contact).
     Fixed in the variant v/d6: snap = D6, shear locked, one-sided along the tape normal (cannot pull off, push free), flap/backing collisions on,
     backing contact rest offset 0.1 mm (= the twin's mated adhesive gap). The step-1 and landing force breaks are gone.
  2. Torque about the seam axis (rotation about x, i.e. peel/bend across the flap): with 1 fixed, one weld still breaks at step 68.
     rotX unlocked -> 6/6 PASS, 0 breaks; rotY unlocked -> both break at 68; torque limit off -> 6/6; force limit off -> breaks at 68.
     Cause: one rigid 420 x 48 mm backing is welded to TWO flaps that settle at slightly different tilts (hinged flaps under load), so the
     rigid strip forces the two flaps parallel and that moment reads > 14.4 N m (0.45 N m x32) at a weld. A real tape layer is a film:
     it bends across the seam, so the seam couple never reaches the bond.
Options:
  A (recommended) Exporter: export a snap between a thin strip and its carrier as the D6 above (one-sided normal + contact at the mated gap),
    and give the joint a modelled seam bend: rotX (about the bond's long axis) limited to +-(film bend before peel) instead of rigid, OR a
    rotX drive with the tape's real bending stiffness (E h^3/12 x width; packing tape E ~2-4 GPa, h ~50 um: a few 1e-4 N m/rad,
    i.e. it bends, as observed). Break force/torque values unchanged. Then a pool comparison over every scene with snaps on articulation
    links (before/after: check, L1, joint_breaks), then REQUEST DEPLOY.
  B Runtime: breakForce/Torque off in USD; mech_runtime judges the snap by the RSS law (pull net of push) from a free-body readout of the
    flap link (articulation incoming joint force + contact forces + m a). Heavier, needs a known-load validation like the tape readout. Gated.
  C Leave as is: tri4's goal B (carton on its side) passes 6/6. L2 upright handling stays blocked.
Waiting on the coordinator for A/B/C. Meanwhile I do the 21:00Z items (84d6a129 repro, 019ff5d7 control export) first, as asked.

## 2026-11-15T21:50Z 84d6a129 (tri5 S3air free-air repro): split done. The attachment alone self-accelerates; contacts are not involved
Standalone Isaac rig on tri5's S3air scene.usda a167ca76 (applies goal_used.json: shell pose, case_goal.npy, attachment on; tracks shell, case
centre of mass and attached-node offsets): ~/rss/fixes/f7c/t84/rig (rig.py, run.sh LABEL MODES, <label>.json/.log). Scene 960 Hz, case 36.9 g
TPU (E 5 MPa), shell 22 g, 779/1166 case nodes attached by OmniPhysicsVtxXformAttachment.
  FLIES (shell+case together, metres in < 0.5 s): as-is; WITHOUT the 6 hull colliders (tri5's requested split: the attachment alone does it);
    unstrained start (case at its rest shape, rigidly fitted, anchors re-derived: anchor error 0.000 mm); ZERO GRAVITY (+ unstrained);
    COM at the actor origin; identity principal axes; shell inertia x100 (only delays onset); shell solver iterations 128; 3840 Hz;
    only 60 or 200 of the 779 nodes attached.
  STILL: attachment off (the strained case alone conserves momentum); shell KINEMATIC (the case hangs from it perfectly still, 0.001 mm).
  So: the two-way coupling between a VOLUME deformable and a DYNAMIC rigid body in PhysX 110.4 (GPU, TGS) is self-excited. It starts
  slow (5 mm by 50 ms in zero g), grows exponentially, and creates net momentum. Contacts, filters, pre-strain, rate, iterations and mass
  properties are ruled out. tri5's x10 mass did not scale the authored inertia, but inertia x100 does not fix it either.
Next (my side): (1) a synthetic minimal (any tet cube attached to a free box, zero g) to show it is general, not this mesh;
  (2) find a modelled workaround, e.g. the shell as a stiff volume deformable with its real plastic modulus attached deformable-to-deformable
  (if that coupling conserves momentum), or a rigid-side representation PhysX handles. Any choice comes back as a DECISION.
Not proposing anything yet. 019ff5d7 (21:00Z item B) is a related combination (surface label film on an articulation link flying 1.99 m);
I check it with the same rig approach next.

## 2026-11-15T21:56Z 84d6a129 split, corrected and extended (replaces the "contacts are not involved" line of 21:50Z)
2x2 on S3air (rig.py; hulls = the shell's 6 convex hulls; "unstrained" = case at its rest shape rigidly fitted, anchors re-derived):
  unstrained + hulls OFF: STILL in zero g; with gravity it falls, lands and rests (attachment load = its weight: fine).
  unstrained + hulls ON:  flies (zero g too) -> hull/case contact excites it; tri5's OmniPhysicsElementCollisionFilters do not stop it.
  goal pre-strain (case_goal.npy, IDW-displaced nodes) + hulls OFF: flies, also in zero g -> elastic load through the attachment excites it.
  goal pre-strain + hulls ON: flies (tri5's case).
Not the cause (each changes nothing or only the onset): rate 3840 Hz, shell iterations 128, inertia x100, COM at origin, principal axes,
  shell maxDepenetrationVelocity 0.05 -> 1000, attaching only 60/200 of the 779 nodes. Kinematic shell: case hangs perfectly still.
Synthetic minimal (rig/synth.py: zero g, 5x5x5-node TPU tet cube, bottom layer attached to a free 22 g box): a 0.5 mm random start
  perturbation relaxes the cube and moves the system COM 0.9 mm while the box stays at 0.000 mm. The box gets no reaction at all, so
  momentum is not conserved through this attachment even in the smallest case.
Reading: PhysX 110.4's VtxXform attachment between a volume deformable and a dynamic rigid body does not apply an equal and opposite
  reaction to the rigid body. Any real internal load through it (case stretched over the shell, case-shell contact) becomes net
  self-propulsion. Gravity-level loads in a resting pose stay bounded.
Next (my side, before any DECISION): (a) the synthetic with a collider on the box (shape-less rigid might be special) and
  deformable-to-deformable (VtxTet) under the same pre-strain, to see if a modelled representation conserves momentum;
  (b) a FilteredPairsAPI case<->shell filter (what the exporter uses for bags) instead of element filters, for the contact excitation.

## 2026-11-15T22:01Z 84d6a129: two triggers found; one removable in the exporter, one in the goal. The PhysX limitation behind both stays
Same S3air rig (~/rss/fixes/f7c/t84/rig):
  - Trigger 1, case/shell contact: tri5's OmniPhysicsElementCollisionFilter prims do not stop it. A whole-body UsdPhysics FilteredPairsAPI
    (case <-> shell, what the exporter already uses for bags) does: hulls on + unstrained start, zero g -> perfectly still; with gravity the snapped
    pair falls, lands and rests (fpair_rg).
  - Trigger 2, the goal's pre-strain: case_goal.npy moves the non-attached nodes by IDW from a Kabsch fit, so the case starts stretched.
    Elastic load through the attachment then self-propels the pair even with the filter, no hulls and zero g (fpair_sg, nohull_g0s).
    Starting the case at its rest shape rigidly fitted onto the attached nodes (fit rms 0.58 mm, max node move 2.3 mm) removes it.
  - Behind both: PhysX 110.4's volume-deformable <-> dynamic-rigid VtxXform attachment does not conserve momentum under a sustained internal load.
    Weight-level loads at rest stay bounded; large elastic or contact loads do not. (I withdraw the synthetic "box gets no reaction" line from
    21:56Z: a box at rest in zero g is probably asleep, so that test is inconclusive.)
Proposal (the exporter part needs a DEPLOY REQUEST; the goal part belongs to tri5):
  A (recommended) exporter: when a snap/attachment joins a volume deformable to a rigid body, author FilteredPairsAPI between them (the bonded
    case lies on the shell; RSS joins do not collide part-with-device either). tri5: rebuild case_goal.npy as the case's REST shape
    rigidly fitted to the anchors (no IDW strain), then L1 S0/C0. Expected: no ejection. Residual risk: big loads through such an attachment
    (squeezing the case in L2) can still self-propel. That is a PhysX limitation to note, not fixable in the export.
  B also report the attachment momentum issue upstream / to the evaluator as a known Isaac limitation.
I can build A as an exporter patch plus an L1 test on tri5's S0 bundle variant now if approved. Next: 019ff5d7 (21:00Z item B).

## 2026-11-15T22:17Z 019ff5d7 seg_2 control-export failure (item B 21:00Z): cause and fix proposal
- Not the label's stiffness or bending. The label (66 nodes, stuck by a stick attachment to the 32 g housing) touches the housing it is
  attached to; at the label's tf2 iteration count (177) that contact plus the attachment pushes the Device off (same family as 84d6a129:
  an attached deformable in contact with its own rigid gains momentum).
- isaac_check on the same tf2 export (pipe 05fb206e), variants in ~/rss/fixes/f7c/f5d7/v/:
  orig: Device thrown 0.31 m (film agent's run of it: 1.99 m) -> 2/2 fly.
  label iterations 177 -> 16: Device 0.00003 m (1/1).
  label<->housing FilteredPairs (iterations kept at 177): Device 0.00003 m, 3/3.
  label rest shape = exported wrapped shape (bending load removed): still thrown 1.0 m -> bending through the bond is not the cause.
- Fix: the same exporter change as 84d6a129 proposal A (21:56Z): FilteredPairs between an attached deformable and the rigid it is attached to.
  It keeps the real material and the 177 iterations. One change covers both scenes. Waiting on approval of that proposal; I can build it next.
- Separate issue, not caused by tf2: the free release_backing film slides 0.09-0.32 m at rest (fails the 0.10 m soft limit) in every variant,
  and also in BOTH arms (pre-tf2 b91c4766 and tf) of my tape comparison f7ctf19/19r (0.12-0.17 m). The fc20d/e/f bundles show 0.01 m.
  So it depends on the twin/export run, not on the tape-film change. It needs its own look (film agent's twin/settle).
- isaac_check readout bug (FYI evaluator): the stick's rest_relative_motion_m prints garbage (1e19 to 1e69) on runs where the label is
  at rest and the check passes (f7cfc20d/e/f, f7ctf19r). The relative-motion readout should not be trusted for film-to-rigid sticks.

## 2026-11-15T22:31Z GX011112 tape snap exporter change built (approved A 21:27Z): failing-then-passing on tri4's goals
- Exporter post-pass `_tape_snaps` (film pipe 05fb206e -> 33063551; live 629ca18c -> 8fad5b42; ~/rss/fixes/f7c/gx112/pkg, live.diff/pipe.diff 298 lines).
  Applies to a snap between an articulation link and the thin box carrier (<= 3 mm thick) of a stuck rss.stick sheet. It becomes a D6 joint in the carrier's
  box axes: shear and the two other rotations locked; the tape normal is one-sided (cannot pull off, push-in free, contact carries it with
  collisionEnabled and the carrier's restOffset = the mated gap, 0.1 mm here); the fold about the seam (long axis) is a drive at the tape sheet's real
  plate stiffness D x seam length / half width (twin tape: D 1.8e-7 N m -> 3.2e-6 N m/rad, nearly free, like real tape). Break force/torque unchanged.
- GX011112, same twin, new export: goal A (carton upright on its bottom tape) 4/6 with both bottom snaps broken -> 6/6 PASS, no joint breaks; goal B 6/6 PASS.
  A repeat and isaac_check are running.
- Scope: 80 of the 900 shipped scenes have snaps on articulation links (survey: ~/rss/fixes/f7c/gx112/survey/snaps.txt). The rule fires only in GX011112
  (019fd6be's clip snaps hold a card frame that is a mesh, not a thin strip, so their welds stay). Pool A/B over all 80 (check, L1, joint_breaks) is next:
  harness test job running locally, then 80 jobs at band 5 (5_f7c_f7csn01..80).

## 2026-11-15T22:58Z GX011112 tape snap: repeats show the approved D6 alone is NOT clean yet (impact breaks); testing a fix
- Repeats on the new export (L1, tri4 goals): goal A (upright) passes 1 of 5 runs; a 0.7 mm set-down (goal A raised 1 mm) 0 of 3; started at
  PhysX rest height 1 of 1. The joints now break on TORQUE (break torque inf -> pass; force inf -> still breaks), always at a landing.
- Goal A starts the carton 0.34 mm into the floor; PhysX (film stage, depenetration uncapped) throws it 4 mm up, so every goal-A run includes
  a hard landing. The torque at landing is a solver spike: break torque x2 passed, x4 broke, x10 passed (on a 1 kg carton, weight x lever ~2 N m).
  Cause: the locked rotations and the flap/backing contact both hold the same motion (over-constrained), and PhysX routes the impact through the joint.
- Variant 1 (rotation across the seam width also free; the flap face blocks it by contact): goal A 3/5, set-down 2/3. Better, not clean.
- Variant 2 running (catch-style, like the approved articulation catches): shear and in-plane twist as drives capped at the twin's own limits
  (12 N, 0.45 N m), pull-off one-sided hard limit, seam fold at tape stiffness. Results ~23:20Z; then a DECISION if it changes the approved design.

## 2026-11-15T23:04Z DECISION GX011112 tape snap: shear/twist as capped drives (catch law) instead of hard locks
- Variant 2 result (same export, hand-edited): goal A 3/3 PASS, 0.7 mm set-down 2/2 PASS, at rest 1/1 PASS; no joint breaks; the backing stays within
  0.03 mm of the flaps in shear. Approved-as-written D6 (locks): goal A 1/5, set-down 0/3. Variant 1 (pitch free only): 3/5, 2/3.
- The change vs the approved design: shear (transX/Y) and in-plane twist (rotZ) are drives capped at the twin's own break force / torque
  (12 N, 0.45 N m; saturate within 1 mm / 0.5 deg), the law already user-approved for articulation catches (2026-11-13), not hard locks that
  PhysX breaks on impact spikes. Pitch along the seam is free (the flap face holds it by contact). Pull-off stays a one-sided hard limit with the
  unchanged break force; seam fold at the tape's bending stiffness. Past the cap the tape slides and the runtime frees the snap at release_pos_tol
  (4 mm), as for any snap. No new numbers; break values unchanged.
- Known limit: a twist past 0.45 N m slips without being released (mech_runtime releases on position; a rotation release would also fire on the
  seam fold). Small, noted.
- Options: A = ship variant 2 (recommended); B = ship the approved locks (breaks on most landings); C = hold.
- Doing now (not waiting): exporter patch updated to variant 2 (film pipe 05fb206e -> d0c795b6), fresh export + L1 repeats + isaac_check on GX011112.
  The 80-scene pool A/B already posted is unaffected for the other 79 scenes (rule fires only in GX011112); I will repost the GX job on the new pkg.

## 2026-11-15T23:13Z GX011112 variant 2 in the exporter: clean on tri4's twin
- Fresh export with the patched film pipe (05fb206e -> d0c795b6; live variant 629ca18c -> 47ced748; ~/rss/fixes/f7c/gx112/pkg, pipe.diff/live.diff):
  goal A (upright) 3/3 PASS, 0.7 mm set-down 2/2 PASS, goal B 1/1 PASS, no joint breaks; isaac_check strict OK (rest drift 3 mm, 4 tape snaps ok).
- Pool A/B over the 80 snap-on-link scenes: 79 jobs queued on pkg spkg 19101933 (rule identical in both pkg versions, fires only in GX011112),
  GX011112 reposted as f7csn21b on spkg2 1a717528 (variant 2). Pool queue is ~930 deep, so results will take a while.
- Still to do before the GATE REQUEST: the pool results; a pull test showing the snap still lets go near its 12 N / slides past 12 N shear.
- DECISION 23:04Z (variant 2 vs approved locks) still open; I carry on assuming A and will revert to the locks if told.

## 2026-11-15T23:18Z GX011112 tape snap: known-load pull test on the exported joint (variant 2)
- Rig ~/rss/fixes/f7c/gx112/pull/pull.py: the exported D6 copied verbatim, flap = fixed articulation link, 6 g backing, gravity off, load ramped 0-30 N.
  Pull-off: lets go at 12.02 N (twin break force 12 N). Shear x/y: slides at 12.06-12.22 N (cap 12 N). Twist: slips at 0.46 N m (cap 0.45).
  Push: carried by contact, no motion. So the twin's limits are kept and a resting carton does not break it.
- Package: gs://rss-frozen1000-sync/scratch/f7c/gx011112_tapesnap/ (README, MD5SUMS, pipe.diff, live.diff, both exporter files, mkpatch_ts.py, pull rig + results,
  80-scene survey). GATE REQUEST follows when the pool A/B is in.

## 2026-11-15T23:20Z NOTE A1c light/soft-hold (priority 1) + answer to f7c2 (22:32Z / 22:56Z relays): no low-k change on my side; C is the fix
(1) My planned low-k/light-body fix: none in the fed-pin solve. Evidence (19:20Z NOTE, rssfb/lowk): with ONLY the explicit soft-contact (mirror)
  hand-back switched off, A1c is exact at low k: 2 g k50 and k200 hand back 1.000x weight, z steady 30.6 mm, tilt 0. The -3.87x / 18 deg came
  entirely from that explicit contact path. f7c2's option C replaces exactly that path with rows in my solve, and its own kl run shows 2 g k50
  -1.00x, z steady, no bounce. So A and b stay as they are: the A1c solve is final at bridge 8ce52e3e (feedback a78df376). C should NOT wait for
  another md5 from me; stageC (5d81461d) is already on my current solve.
(2) Interface: no objection. _implicit_pulls(..., soft=None) with the soft samples as frictionless one-sided rows in the same _solve_contacted call,
  solve shape (A, b, rows, floor, mus -> v1) and the pin hand-back location unchanged, active set, kill switch: all fine with me.
(3) Independent check now (my rigs, not f7c2's): known-load set with soft contact ON on stageC (2 g k50/k200/k2000, 50 g k50, 200 g rest k0.5/k2000,
  tri2 ef6fe8df twin) running (rssfb/res_C); then an RSS-native probe of tri2's 5 LIGHT+SOFT census scenes (4e47fa94, 705bcec1, 7680a640,
  ef6fe8df, raw_a8fdc5aba051) live vs stageC. Results in ~40 min. Recommendation: gate A1c + C together, as one engine change.

## 2026-11-15T23:22Z NOTE for f7c2 (via coordinator): option C fails on tri2's staged twin (strip turns over at rest); known-load set passes
- My known-load set on stageC (bridge 5d81461d), soft contact ON: 2 g k50 / k200 / k2000 hand-back -1.00x weight (raw -1.01 / -1.02 / -1.03x), z 30.6 mm, tilt 0;
  50 g k50 -1.00x; 200 g resting k0.5 / k2000 0.0004 (f'=f). All good (rssfb/res_C/kl_*.out).
- BUT tri2's staged ef6fe8df twin (2 g adhesive strip on liner + flap bonds, ~/rss/fixes/f7c/tri2/staged_twin, probe ../tri2/diag/probe_ef6f.py TW 100 10):
  stageC: the strip turns steadily while resting: quaternion y 0 -> 0.50 (~60 deg) in 100 steps and rises 9 mm, the liner follows.
  Same probe, stageC with ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit: strip still (identity, z 0.7664). stageA (a6b2f5d0): still. A1c stage (8ce52e3e): still.
  So the turning comes from option C's implicit ridden-contact rows, not from A1c or stageA. Outputs: ~/rss/fixes/f7c/rssfb/res_C/tri2.out, res_Cx/tri2.out, res_SA/tri2.out.
- Suggest f7c2 adds this probe to its gate set before REQUEST GATE A. My RSS-native probes of the 5 LIGHT+SOFT census scenes (live vs stageC) are running
  (~/rss/fixes/f7c/a1cen/<sid>/{live,C}.json); results follow.

## 2026-11-15T23:56Z NOTE A1c census (tri2's 5 LIGHT+SOFT scenes): live = A1c = C at rest; the open bug is only C's strip turn
- RSS-native probe (fbprobe, 300 steps, same twin per arm; ~/rss/fixes/f7c/a1cen/<sid>/{live,A1c,C}.json, table: python3 cmp.py):
  4e47fa94 fed 48: max drift 0.5 mm all 3 arms | 705bcec1 fed 272: 0.6 mm all | 7680a640 fed 0 (no fed pin in this twin): 1.6-1.7 mm |
  ef6fe8df (published twin) fed 192: 4.1 mm all | raw_a8fdc5ab fed 2: 1.2 mm all. No divergence, no NaN, bodies identical across arms.
- So in these 5 scenes A1c changes nothing at rest (live does not blow up there either). The -3.87x hand-back needs the explicit
  soft-contact kick on a light body resting in contact (my 2 g/k50 rig, tri2's staged twin); option C removes it (known-load 1.00x, 23:22Z).
- Remaining blocker is in C, not in my solve: on tri2's staged ef6fe8df twin stageC turns the 2 g strip ~60 deg in 100 steps at rest
  (A1c alone, stageA and C with ROBOSIMSTUDIO_RIDDEN_CONTACT=explicit: still). f7c2 owns the C rows.
- Recommendation: re-gate A1c + C as ONE change once f7c2 fixes the turn (gate set: my known-load set rssfb/run_v.sh + tri2 staged probe
  + these 5 census probes). If the evaluator wants A1c alone now: it is identity on the 5 census scenes and fixes the explicit fed-pin
  blow-up (tri2 26w3: old 1 m/check FAIL -> new check ok, L1 9/9); the 2 g/k50 soft-contact case stays as it is on live until C.
- Moving to item (2) FilteredPairs exporter (84d6a129 + 019ff5d7), built on the GX011112 tape-snap pipe; test exports running.

## 2026-11-16T00:20Z 84d6a129 + 019ff5d7 FilteredPairs exporter change built (approved 23:17Z); 201-scene pool A/B posted; note for tri5
- Change: usd_export._attachment_filters() (after _tape_snaps): every OmniPhysicsVtxXformAttachment from a deformable body to a RIGID body
  gets UsdPhysics.FilteredPairsAPI on the deformable naming that body (world/static anchors untouched). Real material and iterations kept.
  One exporter diff with the GX011112 tape snap: film pipe c4ea3e4a (= 05fb206e + tape snap + filters), live variant 109a4557 (on 629ca18c).
  Patch scripts: ~/rss/fixes/f7c/gx112/exp/mkpatch_ts.py then mkpatch_fp.py.
- Test exports (gx112/exp/fpx): 019ff5d7: 1 pair (adhesive_label <-> Device/housing); isaac_check: Device/housing 0.0 mm, button 0.03 mm
  (control export threw it 1.99 m). Remaining check fails are the known separate ones (release_backing free film slide, cord 8.5 cm).
  84d6a129 (tri5 twin): 1 pair (outer_case_1 <-> inner_shell_1), case moves 5.9 mm at rest; but packed/spare shells are thrown 0.2-1.9 m
  in BOTH arms (baseline pipe d0c795b6 1.90 m, new 1.17 m, different bodies each run) -> a separate start/stack problem of that twin, not this change.
- Pool A/B: 201 jobs f7cfp001-201 (every scene with an attachment or snaps on links, survey union.txt; pkg spkg3.tgz a2640fe1, sjob3.sh 710fdd0d;
  old 05fb206e vs new c4ea3e4a; export, isaac_check, L1). 84d6a129 / GX011112 / 019ff5d7 in band 4 (f7cfp033/039/191), the rest band 5.
  This replaces my 80 queued f7csn tape-snap-only jobs (removed, none had been claimed).
- For tri5 (84d6a129 goal-side trigger, please relay): case_goal.npy places the case nodes by IDW displacement, which pre-strains the TPU case
  against its anchors; through PhysX's attachment that elastic load self-propels the shell+case even in free air with no contact (S3air rig).
  Fix on the goal side: build the goal case as the case's REST shape rigidly fitted (best-fit rotation+translation) to the attachment anchors,
  no IDW strain, then rerun L1 S0/C0. Limitation for the gate: large loads through such an attachment (squeezing the case in L2) can still self-propel.

## 2026-11-16T00:20Z WAITING: pool A/B f7cfp001-201 (FilteredPairs + tape snap exporter, since 2026-11-16T00:20Z) and f7c2's fix of option C's strip turn (A1c re-gate)

## 2026-11-16T00:24Z NOTE A1c ETA (00:15Z ask): my side is DONE, nothing left to stage; FilteredPairs handover to the film agent
- A1c: there is no further low-k/light-body fix in my solve. The -3.87x at 2 g/k50 is the explicit soft-contact kick (23:20Z NOTE); with it off,
  or with f7c2's option C, the rig gives 1.00x. The census scenes are identical live / A1c / C (23:56Z NOTE). And f7c2 found (23:45Z relay)
  that the ef6fe8df strip turn under C comes from the twin's preloaded flap_carrier_bond, not from the solve.
  So the final md5s are bridge 8ce52e3e and feedback a78df376 (bundle gs scratch/f7c/tri2_feedback/a1c/). C should rebase on those. ETA = now.
  Recommendation: re-gate A1c + C as one change once tri2's twin is fixed. My known-load set (rssfb/run_v.sh) and the 5 census probes
  (~/rss/fixes/f7c/a1cen) are the test set. Nothing on my side blocks tri2's ef6fe8df publish.
- FilteredPairs (84d6a129/019ff5d7) handover, as the film agent now owns it: I had already built and pool-tested it (00:20Z entry).
  Package: gs://rss-frozen1000-sync/scratch/f7c/fp_tapesnap/ (README, MD5SUMS). Film pipe c4ea3e4a = 05fb206e + GX011112 tape snap + filters;
  live variant 109a4557 on 629ca18c. mkpatch_ts.py and mkpatch_fp.py rebuild it on any base. The 201-job pool A/B f7cfp001-201 covers both changes
  and is still running. The film agent can take the result or rebuild. I keep the GX011112 gate (item 2) on the same A/B.

## 2026-11-16T00:36Z DECISION fcf71dbd drooping lid (item 3): the lid is pulled DOWN by its own catch and its hinge range points into the case
Cause: two defects. Neither is light-body coupling.
(1) Twin (props.py, Case): hinge axis=(0,-1,0) with limits [0, 2.85]. A positive angle moves the clasp edge DOWN, so the "shut" lower limit
    stops OPENING, not drooping. Lid and base are one articulation with collision_filter_parent, so nothing stops the lid sinking into the walls.
    RSS itself settles the snapped lid at 2.55 deg clasp-down, 2 mm low and about 1 mm into the -x wall (exported hinge state 2.55).
(2) Exporter (_mechanisms, catch D6): an ENABLED catch targets the export-time relative pose ("so nothing jumps"), not the mated rel_pose.
    So box_clasp_0/snapped_0 targets the sagged 2.55 deg (localRot0 y -0.0223) with rot stiffness 2e6/deg. The torque cap is 1e6 because
    break_torque is null. When the goal sets the lid level, the drive pulls it back down 2.55 deg (+0.35 deg sag): this is the film agent's 1.6/2.3/2.6/2.9 deg.
Test (tri4's reduced repro arm R, film agent's dumpwrap, local): A unchanged: 6 film vertices inside, lid moves 10.9 mm.
  M = catch target set to the mated rel_pose (tools/catch_mated.py): 1 vertex, lid moves 3.2 mm. The remaining vertex is 1.3 mm deep in the
  top of the 2 mm lid plate (film rest offset 0.5 mm vs 1 mm plate half-thickness, f7c2's/film contact family).
  The containment check plastic_box_0 contains plastic_bag_0 fails in BOTH arms (0.0): a reduced-repro goal matter.
Blast radius of (2): among the 25 enabled catches in 900 shipped scenes, only fcf71 box_clasp_0 is exported off its mated pose
  (2.55 deg; next 6899141a latches 0.35 deg / 0.17 mm). Tool tools/catch_sag.py.
Options:
 A (recommended, root): twin fix by the film agent/tri4: hinge axis (0,1,0) (opening raises the clasp; spare lids keep their angles).
   Then the shut limit holds the lid and RSS settles it at the mated pose, so the catch target is right with no exporter change. Re-export + L1.
 B: exporter, catch target = mated rel_pose (consistent with the catch's own docstring "pulling b to its mated place"). Changes only fcf71
   (and 6899 by 0.35 deg). Guards against any twin that exports a sagged catch. Needs a small pool A/B over the 25 catch scenes plus a gate.
 C: both. My recommendation: A now. B only if the coordinator wants the guard (low cost, I would add it to the GX011112/FilteredPairs gate diff).
Evidence: gs://rss-frozen1000-sync/scratch/f7c/fcf71/fcf71_f7c.tgz (7bdc2855). Local ~/rss/fixes/f7c/fcf71.

## 2026-11-16T00:36Z GX011112 gate A/B: first pool result (f7cfp039) explained, local check running
- Pool f7cfp039 (GX011112, shipped goal, film_src twin): old L1 2/6 (all 4 tape snaps break) -> new 4/6 (bottom snaps hold; top 2 break, top_tape_backing thrown 0.97 m -> unstable).
- Cause found: the pool job uses the PRE-tri4 twin (film_reexport/src) where the top backing is mated identity, so its sheet sits 0.85 mm INSIDE the top flap.
  tri4 already fixed that in its twin (top snaps mated q=(1,0,0,0)) and goal A. With contact now on at the mated gap (the one-sided D6), the buried top backing gets pushed out.
  This is a twin defect the new exporter exposes, not an exporter fault.
- Confirming locally (PID 532196, ~/rss/fixes/f7c/gx112/fpchain.out): tri4 twin + pipe c4ea3e4a with goals A and B, plus a repro of the pool run on the pre-tri4 twin.
- fcf71dbd (inbox 00:27Z/00:33Z): noted. My 00:24Z DECISION is superseded by tri4's goal fix. Pack-time catch compliance is queued after the GX011112 gate.

## 2026-11-16T00:38Z DECISION fcf71dbd: pack-time lid opening is the catch's drive TARGET, not clasp compliance
- Question (00:33Z): does a snapped box_clasp letting the 3.4 g lid open 3 deg under film tension in the pack match a real clasp?
- Answer: the clasp is not compliant. The exported catch D6 for box_clasp_0 has stiff rot drives (2e6 N m/rad) and trans drives (3000 N/m, capped at the 3 N break force).
  Its TARGET frame is wrong: localRot0 = 2.55 deg about y = the lid's RSS export-time sag, not the mated pose (rel_pose identity). The exporter writes the
  current relative pose for an enabled catch. So in the pack the catch holds the lid at 2.55 deg, plus ~0.4 deg of film load (cases 1/2 without a catch: +0.5 deg).
  A real clasp holds the lid at its latched (mated) pose, so this is an exporter target bug.
- Options: A leave it (tri4's consistent goal passes 10/10). B (rec) exporter: catch target = mated rel_pose (the catch's own docstring says "pulling b to its
  mated place"). Prototype tools/catch_mated.py: fcf71 film vertices inside 6 -> 1, lid 10.9 -> 3.2 mm. Survey of shipped catches: only fcf71 (2.55 deg) and
  6899141a (0.35 deg) deviate. I would add it as one more hunk to the GX011112 tape-snap + FilteredPairs exporter diff, with a pool A/B over the 25 catch scenes, and gate them together.

## 2026-11-16T00:43Z GX011112 gate: pool failure confirmed as the pre-tri4 twin; new exporter clean on tri4's twin
- Local runs with exporter c4ea3e4a (tape snap + FilteredPairs):
  - tri4 staged twin: goal A PASS (stable, 0 breaks); goal B PASS (stable, 0 breaks).
  - pre-tri4 film_src twin + shipped goal: reproduces f7cfp039 exactly (top snaps break, top_tape_backing thrown; old exporter: all 4 break).
- So the gate evidence for GX011112 must use tri4's twin. Posted queue/4_f7c_f7cfp039a/b (tri4 twin pinned at jobpool/inputs/f7c/gx112_tri4_twin, goals A/B).
  Re-export of GX011112 on the new exporter must use tri4's twin (film_reexport/src still has the old one).
- fcf71 catch-mated prep (pending the DECISION above): exporter variant 498130cc (= c4ea3e4a + catch target mated). The fcf71 test export gives box_clasp_0 target
  (0.022,0,0.015), identity rotation (was 2.55 deg), catch_targets_mated 1. No pool run until approved.
- WAITING: 199 f7cfp pool jobs (gate A/B), the coordinator on the fcf71 catch DECISION.

## 2026-11-16T00:49Z fcf71dbd catch target (B approved 00:45Z): hunk added to the combined exporter diff, catch-scene A/B posted
- Combined exporter = tape snap + FilteredPairs + catch target mated. Film pipe 498130cc (on 05fb206e); live variant b4c89c55 (on live 629ca18c, = 109a4557 + catch hunk; py_compile ok). Files ~/rss/fixes/f7c/gx112/pkg, exp/mkpatch_cm.py.
- The catch hunk only fires on enabled catches (snap between links of one articulation). Survey of 900 manifests: 25 such catches in 23 scenes. All 23 were already in the 201-scene f7cfp A/B, so I pulled their 23 queued f7cfp jobs and reposted them as 5_f7c_f7ccxNNN (same scenes/args; pkg spkg5 98dc74de, sjob5.sh 82dabfb8; summary now records catch_targets_mated). f7ccx100 (fcf71dbd) runs locally (PID 659775) as harness check.
- The other 178 f7cfp jobs stay as posted (c4ea3e4a): the catch hunk is identity there (no enabled catch). One gate REQUEST when f7cfp + f7ccx are in.

## 2026-11-16T01:09Z FilteredPairs review (film 00:49Z) taken: FP part reworked before the combined gate; pool A/B pulled
- Pulled my 196 queued f7cfp/f7ccx jobs (own queue files; specs kept in ~/rss/fixes/f7c/gx112/pool/pulled_0110/) because they test the FP version the film agent's review rejects. f7cfp001 (claimed) and the local f7ccx100 finish as they are.
- Fix plan: (1) filter only attachments enabled at start + customData rss:host_filter on every deformable<->rigid attachment (same as the film agent's pipe_attfilter, so its level1 goal-state switch works unchanged); runtime switch in mech_runtime when a stick/plug toggles attachmentEnabled (first a rig test that PhysX honours a mid-run FilteredPairs change). (2) diagnose 019fe154 hair_clip drift (23.7 vs 12.6 mm). (3) A/B set = my 201 + film's 35 extra attachment scenes. Then one gate REQUEST.

## 2026-11-16T01:30Z FilteredPairs v2 built (film review points 1-3); 019fe154 fixed; runtime switch verified in PhysX
- (2) 019fe154 cause: the bow is a HELD cloth (rss.sheet held_by=hair_clip) whose knot wraps the 1.5 g clip. RoboSimStudio keeps the holder's own shapes colliding with a held cloth (robosimstudio_materials/cloth.py HeldCloth: "The holder's own shapes keep it"), so the whole-pair filter removed real contact and the clip slid (trace: clip 33 mm vs 15 mm in the first 0.3 s). Fix: held-cloth attachments (exporter label held_by_*) are never filtered (tag rss:held_by). Re-export: strict ok, hair_clip_1 14.4 mm (unfiltered base 12.7 mm, shipped ok).
- (1) Exporter: only attachments ENABLED at start get the filter; every other deformable<->rigid attachment carries customData rss:host_filter (= the film agent's key, so its level1 goal-state switch level1_attfilter 4bcebad0 works unchanged).
  Runtime: PhysX 110.4 honours a mid-run FilteredPairs add/remove (rig ~/rss/fixes/f7c/fp2/rig/fptoggle.py: cube filtered->removed rests on the box, unfiltered->added falls through; both rel sides). mech_runtime candidate rt/gate4/rt/mech_runtime.py 0ad9a665 (base live f45e7e9e): _HostFilters switches the pair filter when the last attachment of a (deformable, host) pair lets go (peel / unplug) and back on re-stick / re-plug; host-side design filters (seal strips) untouched; old untagged bundles: no change. Rig A/B (3696 far peel) running.
- (3) The 35 extra scenes are all inside my 201 list already (their list was compared with my older 80-scene snap list).
- Combined exporter now: film pipe 4f789b27 (on 05fb206e), live variant ee2c49da (on live 629ca18c). Pool v6 pkg spkg6 89a0e218 / sjob6 2abe4978 (new arm also runs level1_attfilter); local harness test f7cf2138 (019fe154) running, then 201 jobs post.

## 2026-11-16T01:42Z Combined exporter A/B v6 posted (201 scenes); harness test 019fe154 clean
- Local harness job f7cf2138 (019fe154 t0000): old check strict ok 11.9 mm / L1 3/3, new strict ok 15.6 mm / L1 3/3 (held-cloth bows unfiltered). Earlier v5 results kept: GX011112 on tri4 twin goal A 4/6 -> 6/6 (no snap breaks), goal B 6/6 both; 019ff5d7 rest drift 0.71 m -> 0.00003 m, L1 2/6 -> 3/6; 84d6a129 same (tri5 goal).
- Posted 201 jobs queue/5_f7c_f7cf2NNN.md (+ GX011112 goals A/B as band 4: f7cf2062a, f7cf2062ab). pkg spkg6 1db39b5a, sjob6 2abe4978; arms: film pipe 05fb206e vs 4f789b27; new-arm level1 = film's level1_attfilter 4bcebad0. Results jobpool/out/f7c/f7cf2NNN/RESULT.md.
- Runtime switch rig (mech_runtime candidate bc43c9ce on f45e7e9e): first far run found the tag check missed typeless stick carriers (fixed); plug unplug/re-seat + far peel reruns in progress.

## 2026-11-16T02:03Z Runtime filter switch verified; combined gate package uploaded (REQUEST follows when the 201-scene pool A/B is in)
- mech_runtime candidate bc43c9ce (on live f45e7e9e): plug rig on 019ff06f t0000 exported with the new pipe: unplug -> host filter OFF at t 3.24 s, re-seat -> ON at t 19.75 s; plug cycle as the gate2 reference. 3696 far-peel: base == candidate (65 -> 1 bond). Old bundles (no rss:host_filter tags): no change.
- Package gs://rss-frozen1000-sync/scratch/f7c/combined_gate/ (README, MD5SUMS): live usd_export ee2c49da (on 629ca18c), film pipe 4f789b27 (on 05fb206e), level1_attfilter 4bcebad0 (film agent's, required companion), mech_runtime bc43c9ce + diffs, mkpatch scripts, PhysX toggle evidence.
- Waiting: pool f7cf2001-201 (posted ~01:5xZ). Then ONE gate REQUEST (exporter + level1 companion + mech_runtime).

## 2026-11-16T02:12Z Peel switch verified too
- 3696 far peel at 0.2 m lift on mech_runtime candidate bc43c9ce: film_1 fully peeled (65 -> 0 bonds) and its host filter switched OFF at t 1.51 s; films 2/3 (still stuck) keep theirs. Evidence far2_rt.json added to scratch/f7c/combined_gate/. Still waiting on the 201-scene pool A/B before the gate REQUEST.

## 2026-11-16T02:16Z WAITING: combined exporter gate pool A/B (201 scenes, since 01:42Z)
- 25/202 results in, 48 claimed, 139 queued. So far all the same except GX011112 (4/6, 2 breaks -> 6/6, the fix) and 0ead91b2 x2 (strict -> relaxed ok; new arm only adds tags, no filters, so this is export-settle noise).
- ONE REQUEST GATE (live ee2c49da / pipe 4f789b27 + level1 attfilter 4bcebad0 + mech_runtime bc43c9ce) follows when the table is complete. Package: gs://rss-frozen1000-sync/scratch/f7c/combined_gate/.

## 2026-11-16T02:29Z combined exporter gate: pool A/B interim (62/202)
- inbox 02:27Z (GATE A deployed) noted, thanks.
- Pool A/B (old film pipe 05fb206e vs new 4f789b27 = tape snap + FilteredPairs v2 + catch mated; new-arm level1 attfilter 4bcebad0): 62/202 RESULTs.
  51 identical. Better: GX011112 A 4/6 with 2 breaks -> 6/6, 0 breaks. Changes within known noise (same check, L1 +-2 on scenes that already vary between runs):
  39fc7ea2 65->67, 6899141a 14->16 (break gone), 77a9ce61 9->10, 91ab9c25 unstable->stable, b9f27076 9->11, 073134bf check F->ok; 0ead91b2 x2 strict->ok (new arm adds tags only, export-settle noise).
- To check: 10eff463 new check FAIL: packing_paper moves 0.19 m (old 0.002); the new arm here only sets the catch target to mated (1 catch). Repeats posted (4_f7c_f7cf2007r1/r2).
- Infra: f7cf2087 (raw_f04b0513) new export crashed on the pool host: robosimstudio TypeError build_mirror_actors() got an unexpected keyword 'dynamic'
  (host had a half-updated robosimstudio during the GATE A deploy). Not the exporter. Reposted as 4_f7c_f7cf2087r1. Other runners may show the same while the deploy lands.
- Add: in 10eff463 the mated catch target equals the export-time pose (front_cover_latch deviation 0.00 deg / 0.00 mm in my catch survey), so the new arm is
  physically identical there; the packing_paper slide is most likely export-settle noise (the film agent saw the same nondeterminism). Repeats will confirm.

## 2026-11-16T02:35Z combined exporter gate: A/B interim + rebase prep (inbox 02:27Z/02:33Z noted)
- Pool A/B v6: 80/202 RESULTs in, 104 queued. Old vs new: same on all except GX011112 A 4/6b2 -> 6/6 (the fix), 073134bf check F -> ok,
  b9f27076 9->11, 77a9ce61 9->10, 39fc 65->67 (both unstable), 6899 14b1 -> 16, 91ab9c25 unstable -> stable; 0ead91b2 x2 strict -> relaxed ok
  (tags only, physics identical = export-settle noise). Open: 10eff463 new check fail (catch-mated only; repeats 007r1/r2 claimed) and
  f04b0513 new export crash during the host deploy (repeat 087r1 claimed).
- Rebase onto 1b3999cc/a49e46a7 (inbox 02:33Z): film pipe done: usd_export.pipe_tsfp2cm_on_a49e46a7.py md5 43baf73a (py_compile ok; the hunks are
  byte-identical to the 05fb206e variant 4f789b27; the coil change touches no attachment/catch/snap code). Live 1b3999cc has not reached l4j yet
  (local live still 629ca18c) -> live variant follows once it lands. The gate REQUEST will carry the rebased md5s.

## 2026-11-16T02:43Z combined exporter gate: rebased onto live 1b3999cc; A/B 92/202
- Rebase done (inbox 02:33Z/02:40Z): live variant usd_export.live_tsfp2cm_on_1b3999cc.py md5 6a48fa89 (= live 1b3999cc + mkpatch ts/fp/cm/fp2, py_compile ok;
  changed lines byte-identical to the 629ca18c variant ee2c49da). Film pipe variant on a49e46a7: 43baf73a. Local: ~/rss/fixes/f7c/gx112/rb/.
- Pool A/B v6: 92/202 RESULTs. Same on all but: GX011112 4/6 b2 -> 6/6 (the fix); 019ff02d check F -> strict, raw_6dd48 ok -> strict, f04b0513 repeat same 7/7 (earlier crash = host mid-deploy).
  raw_b1c4600e new check fail = blue_bag max motion 0.147 m (old) vs 0.166 m (new) around the limit; manifests differ only in export-settle poses (no filter/catch/snap in this scene) -> noise.
  d69e00640c (36 seal attachments, runtime filters active): L1 1/30 b10 -> 0/30 b12, both arms all 6 seals open -> 2 repeats posted (4_f7c_f7cf2049r1/r2). 10eff463 repeats claimed.
- Rebased files uploaded: gs://rss-frozen1000-sync/scratch/f7c/combined_gate/rebased_1b3999cc/ (MD5SUMS_rb). Gate REQUEST follows when the A/B is complete.

## 2026-11-16T03:00Z combined exporter gate: A/B 124/202 (no new regression)
- New since 02:43Z: 32 results. Diffs vs live are all better or noise: 019ff02d / 019ff0a1 / 019ff426 / 019ff476 / 019ff5d0 check FAIL->pass (export settle noise),
  019ff122 strict->relaxed and 019ff39f L1 3/3 stable->unstable: both scenes have NO feature of the change (no snap/filter/catch/held tag; manifests differ
  only in settle poses), 019ff39f instability = a loose screw moving 22.6 mm vs the 20 mm flag (old 17.9 mm).
- 10eff463 repeats: check fails flip between arms (old F/new S, old S/new F) -> noise. 087r1 (raw_f04b0513) 7/7 strict both: the earlier crash was the host mid-deploy. Still pending: 049r1/r2 (d69e0064), 71 queued.
- Gate request goes out when the A/B is complete (live 6a48fa89 on 1b3999cc, pipe 43baf73a on a49e46a7, level1_attfilter 4bcebad0, mech_runtime bc43c9ce).

## 2026-11-16T03:17Z combined exporter A/B: 146/202 in, 2 seal scenes repeated
- d69e0064 repeat (049r1): old 0/30 vs new 1/30, reversed from the first run -> noise.
- 019ff5d7 seg_2 (f7cf2191): the filter does its job: Device housing+button stay put (rest drift 1.49 m -> 0.03 mm, as in the earlier
  f7cfp191 run). L1 2/6 -> 1/6 with 3 packing_bag_seal breaks (earlier run: 3/6 with 0 breaks). Seal strength in this scene is the
  known weak twin value (019ff5d7 is on the HOLD list), so likely noise around a marginal seal.
- 019ff5e2 seg_2 (f7cf2192): L1 3/6 -> 2/6 with 1 pe_bag_seal break; new rest check fails on one loose stock_device_23 moving 4.9 cm
  (not the filtered label/housing pair). Looks like export-settle noise.
- 2 repeats each posted (queue/4_f7c_f7cf2191r1/r2, 192r1/r2). 44 queued + 32 running left. Gate request goes out when all are in.

## 2026-11-16T03:26Z Combined exporter gate: A/B 161/202 in, rebase already done
- Inbox 03:25Z: the rebase was already done at 02:4xZ: live variant 6a48fa89 on fleet 1b3999cc, film pipe 43baf73a on a49e46a7, same 4 hunks.
  Files are in gs://rss-frozen1000-sync/scratch/f7c/combined_gate/rebased_1b3999cc/ (MD5SUMS_rb).
- Pool A/B: 161/202 results in. Since 03:17Z there are 2 new diffs, both in scenes the diff doesn't touch (no filters, catches or tape snaps; new arm = old physics):
  Video_a43307171cc1 rest check ok -> fail (1 body, drift 2 um) and 019fd53b L1 5/5 stable -> 5/5 unstable. I count both as noise.
- Still to come: the 191/192 repeats (019ff5d7/019ff5e2 seals) and 049r2, plus 30 queued and about 40 claimed. I'll post ONE gate REQUEST once they're in.

## 2026-11-16T03:43Z Combined exporter gate: pool A/B 179/202, still no regression
- 18 new results since 03:26Z. Changes are all improvements or noise:
  - 172, 184 and 179 (019ff02d, 019ff476, 019ff0a1): rest check goes from fail to strict pass. 172 and 184 contain none of the changed features, so that is noise. 179 has 2 host-filter tags; its drift drops from 82 mm to 3.8 mm.
  - 183 (019ff426): strict pass -> relaxed (26 mm, 0 bodies over tolerance). Its only change is a held cloth that stays unfiltered, so the physics is the same as old: noise.
  - 190 (019ff5d0): the old arm crashed in the RSS settle (mochi 'Linear velocity must be finite', before the exporter runs). The new arm passes strict with L1 5/5.
- Repeats: 019ff5d7 (191r1) old 2/6ub3 vs new 3/6u, and d69e0064 (049r2) old 0/30 vs new 0/30u. Both flip in both directions: noise. 019ff5e2 (192r1) is old 2/6ub3 vs new 2/6ub3: same.
- Still to come: 191r2, 192r2, about 21 claimed and 9 queued. ONE gate REQUEST follows (live 6a48fa89 on 1b3999cc, pipe 43baf73a on a49e46a7, level1_attfilter 4bcebad0, mech_runtime bc43c9ce).

## 2026-11-16T03:54Z Combined exporter gate: pool A/B 193/202 in, no regression
- New since 03:43Z: 14 results. 12 same; 128 (019fdbbf) old unstable -> new stable; 126 (019fdb94) old arm crashed, new 5/5.
  145 (019fe5b7) new check strict -> relaxed ok (drift 6 -> 29 mm, 0 bodies over tol): this scene has no snap, filter, tag or catch, so both arms export the same physics -> export-settle noise.
  192r2 = 2/6 b3 in both arms (seal scene, same as old).
- Still out: 18 claimed (045 129 139 141-143 148 152-155 161-165), 137 queued, 191r2 running. Gate REQUEST follows when they are in.
- Kit v8 (03:52Z) noted; I have nothing to publish right now.

## 2026-11-16T04:12Z combined exporter gate: pool A/B 202/202 in (+ repeats)
- All 202 base jobs are back (res6). Since 03:53Z, 13 more came in. 11 are the same in both arms; 191r2 (019ff5d7) is 2/6ub3 old vs 3/6 new (seal scene; flips both ways = noise).
- Two new check differences, both look like noise; repeats posted (queue/4_f7c_f7cf2{143,148}r{1,2}):
  148 (019fe6a7 seg_4): new rest check fails because loose removed_screw_0/2 drift 0.53/0.41 m. The scene has no snap, filter, tag or catch, so both arms export the same physics (same pattern as 182).
  143 (019fe1f5 t0152): seal held_at_rest False on rotation (0.042 vs 0.012 rad), and L1 is 0/6 in both arms (2 seal breaks vs 1). The new arm only adds 6 host-filter tags (0 filters), which PhysX does not read.
- When those 4 repeats are in, I will post ONE REQUEST GATE (live 6a48fa89 on 1b3999cc, film pipe 43baf73a on a49e46a7, level1_attfilter 4bcebad0, mech_runtime bc43c9ce).

## 2026-11-16T04:13Z combined exporter gate: 3 earlier diffs not yet covered, more repeats
- I re-read the full table, and 3 earlier diffs were missing from my interim notes:
  bec580c8 (f7cf2044): L1 20/20 -> 17/20 unstable (bags 3-5 out of their cases); check strict in both arms. Its 5 catches are not in my enabled-catch survey, so the catch hunk should change nothing there. bec580c8 is known to be sensitive (stiff bags spring back). Repeats queue/4_f7c_f7cf2044r1/r2.
  raw_81aae000 (f7cf2082): the new-arm export timed out (rc 124 at 2400 s; the old arm's L1 alone took 663 s on that host). Repeat queue/4_f7c_f7cf2082r1.
  019fdb5a (f7cf2125): the new arm crashed in the RSS settle (mochi 'Linear velocity must be finite', before the exporter code runs; same as 190's old arm). Infra/noise.
- The gate REQUEST waits for 7 repeats: 044r1/r2, 082r1, 143r1/r2, 148r1/r2.
- Add on bec580c8: the old and new manifests are identical apart from the exporter md5 (no catch_targets_mated, no tags, no filters). So the new arm exports the same physics, and the 17/20u is run-to-run noise unless the repeats say otherwise.

## 2026-11-16T04:29Z combined exporter A/B: bec580c8 repeat
- f7cf2044r2 (bec580c8): old 20/20u, new 20/20u, both strict check ok -> the earlier 17/20u was run noise, as expected from identical manifests.
- Still waiting on 6 repeats (082r1, 143r1/r2, 148r1/r2, 044r1), all claimed on the pool. The gate REQUEST follows when they are in.

## 2026-11-16T04:45Z combined exporter A/B: repeats 044r1, 143r1/r2, 148r1
- 044 bec580c8: r1 old 19/20u vs new 18/20u (r2 20/20u both) -> noise.
- 143 019fe1f5: check flips both ways (r1 old F/new S, r2 F/F), L1 0/6 both -> noise.
- 148 019fe6a7 seg_4: new check FAILS 2/2 (removed_screw_0/2 roll 0.21-0.53 m), old passes 2/2. L1 12/12 both. No tape snap, no catch; screw start
  poses differ 20-40 cm between every run in BOTH arms (RSS export settle nondeterminism of loose pieces). Checking now whether the new exporter
  writes anything different for this scene: both pipes exported with --settle 0 (deterministic), USDA diff. Still pending on pool: 082r1, 148r2.

## 2026-11-16T04:55Z combined exporter A/B: 019fe6a7 seg_4 (148) = noise, exporter is identity there
- Both exporter arms run locally with --settle 0 (deterministic): scene.usda old vs new differs ONLY in the membrane cloth start points, and
  two old-arm runs differ in exactly the same hunk (cloth pre-drape noise). Manifest differs only in the exporter hash.
- isaac_check on both settle-0 exports: ok/strict both, max drift 0.38 mm both, identical worst bodies. So the pool's new-arm 2/2 screw roll-offs
  come from the RSS export settle placing the loose screws somewhere else on each run (old-arm screw poses also move 20-40 cm between runs).
  Files ~/rss/fixes/f7c/gx112/d148.
- Only 082r1 (raw_81aae000, new export had timed out) and 148r2 are left; both are claimed on the pool. Gate REQUEST follows when they're in.

## 2026-11-16T04:57Z REQUEST GATE + DEPLOY: combined exporter (tape snap + FilteredPairs v2 + catch mated) + level1 attfilter + mech_runtime host filters
Package: gs://rss-frozen1000-sync/scratch/f7c/combined_gate/ (README, MD5SUMS, evidence) and rebased_1b3999cc/ (README_rb.md).
- usd_export fleet: usd_export.live_tsfp2cm_on_1b3999cc.py md5 6a48fa89 (base live 1b3999cc, still live at 2026-11-16T04:57Z).
- film pipe (film agent integrates): usd_export.pipe_tsfp2cm_on_a49e46a7.py md5 43baf73a (base a49e46a7, kit LATEST 9eb32583).
- level1 (film agent's): level1_attfilter.py 4bcebad0 on live 91b54a6f (goal states switch the filter).
- mech_runtime: mech_runtime.cand.py bc43c9ce on live f45e7e9e (pair filter off when the last bond of a (deformable, host) pair lets go, on when one re-forms).
What it fixes (approved 21:27Z/23:25Z/00:45Z, film review 00:57Z, no new numbers):
GX011112 carton stands on its tape (L1 4/6 with 2 joint breaks -> 6/6, on tri4's staged twin; pull rig breaks at 12.0 N as authored);
019ff5d7 label/Device no longer thrown at rest (0.31 m -> 0.0); fcf71dbd catch holds the mated pose (lid 10.9 -> 3.2 mm);
019fe154 held cloth stays unfiltered (3/3 both, strict both).
Pool A/B: 201 scenes (every scene with rigid-hosted attachments, catches or snaps on links; +35 from the film scan), 197 job results + 15 repeats,
out/f7c/f7cf2NNN, map combined_gate/map6.txt. 37 rows differ on one run; better: GX011112, 019ff5d0 (export F -> S 5/5), 6899141a, 019fd6be 2->9/11,
b9f27076, 77a9ce61, ef6fe8df, 019ff02d/0a1/476 check F -> S. All others were repeated or checked and are run noise (they flip both ways or the
exporter is identity there: 0ead91b2, 10eff463, bec580c8, d69e0064, 019fe1f5, 019fe6a7 (local check identical 0.38 mm), b1c4600e, Video_a433, 019fd53b,
019ff5d7/5e2 seal, crash/timeouts 082/087/125/126 = host or RSS settle). No real regression found.
Still pending (claimed on the pool): f7cf2082r1 (raw_81aae000, new-arm export timed out once), f7cf2148r2. I will append both.
Limitations to record: twist past the cap slips (it is a drive, not a lock); PhysX attachment self-propulsion can still appear under large L2 squeezing;
the GX011112 re-export needs tri4's staged twin (the film_src twin has the top backing 0.85 mm inside the flap).
After the gate: film agent rebases its pipe/kit on the final md5s (43baf73a hunks).

## 2026-11-16T04:58Z NOTE fcf71dbd catch compliance (follow-up, non-blocking)
The exported box_clasp_0 catch (cm export, ~/rss/fixes/f7c/fcf71/cm/x/isaac/scene.usda) is a D6 drive at the clasp point: translation k 3000 N/m,
damping 150, capped at the twin's break force 3 N; rotations stiff (2e6, uncapped, break torque null). So under any film pull below 3 N the clasp
point moves at most F/3000 (1 mm at 3 N); past 3 N it slides at constant 3 N, which is the snap's own release force (a real latch lets go there).
A 3.4 g lid can only open 3 deg with the clasp still 'snapped' if (a) the drive target is not the latched pose (the export-time sag bug, fixed by hunk 3
of the combined gate, catch target = mated) or (b) the film pulls the clasp with about 3 N, i.e. at its release force. Cases 1 and 2 were exported
'separate' (no catch), so their +0.5 deg is a free lid. Recommendation: tri4 re-runs rj_fcf71 / the pack settle on the gated exporter; if the lid still
opens with the mated target, the film load at the clasp is at the 3 N release force and the twin's clasp strength is the question (sourced value), not the export.

## 2026-11-16T05:16Z combined exporter gate: 148r2 in (append to 04:57Z REQUEST)
- f7cf2148r2 (019fe6a7 seg_4): L1 12/12 stable both arms; new-arm rest check ok but not strict (max drift 20 mm, 0 bodies over tol; old 10 mm).
  That is the 3rd new-arm strict miss out of 3 pool runs, so I can't wave it off as a coin flip. But the deterministic test still holds:
  with --settle 0 both exporters write the same scene apart from the cloth pre-drape noise (two old-arm runs differ in that same hunk), and
  isaac_check gives 0.38 mm on both. The exporter diff doesn't touch the RSS export settle, where the loose screws land in different places
  every run. Verdict unchanged: exporter identity on this scene. The evaluator may want to look at it in the gate run.
- Still claimed on the pool: f7cf2082r1 (raw_81aae000). It will be appended when it comes in.

## 2026-11-16T05:29Z REQUEST: combined exporter gate, BUG 2 fixed (corrected md5s for the evaluator)
- Fix (film review 05:06Z, BUG 2): _attachment_filters now takes a snapshot of every FilteredPairs relation that exists before the pass (either side, either direction).
  Those pairs are skipped and get NO rss:host_filter tag. Only pairs the pass owns are tagged (filtered now if enabled at start, or switched later by goals/runtime if disabled).
  New count: attachment_prefiltered_untagged.
- Same rule in mech_runtime: a built-peeled restick no longer tags a pair that is already filtered on either side (_pair_filtered).
- Corrected files (replace 6a48fa89 / 43baf73a / bc43c9ce in the gate):
  fleet usd_export ef043583 (base 1b3999cc, still live), film pipe usd_export 839310f4 (base a49e46a7), mech_runtime cand 25d55477 (base live f45e7e9e).
  level1: the film agent's v2 97b6dd0f (unchanged by me).
  Package: gs://rss-frozen1000-sync/scratch/f7c/combined_gate/fp3_bug2/ (README, MD5SUMS, diffs incl. bug2_fix_vs_6a48fa89.diff, mkpatch_fp3.py, tag dumps).
- Check: the old patch chain on the same bases rebuilds 6a48fa89 exactly, so the BUG 2 diff is the only change.
  Test exports: 6dd48be2: the 6 pouch_seal attachments go from tagged to untagged, with the filters unchanged (bag side). label_adhesive keeps its tag.
  019ff5d7: the label<->housing pair is still tagged and filtered (that fix still works), and its 6 bag seals are untagged.
  Physics at export is identical: tags are customData only and no filter changed. The behaviour change is only that goals/runtime no longer switch seal filters.
- Not run: no new pool A/B. The evaluator's level1 re-run covers it. The mech_runtime hunk only touches the built-peeled restick path when a pair is already filtered,
  and no test scene has that case. Still pending from the old A/B: f7cf2082r1 (claimed).

## 2026-11-16T05:31Z combined exporter gate: correction to the pool count (append to the 05:29Z REQUEST)
- Correction: at 04:09Z I wrote that the A/B had 202/202 results. That was wrong. The count included the repeat files. It actually had 197 of 201 base jobs.
- Collected now: f7cf2129 (019fdbd0 seg_1) is the same in both arms (strict, L1 1/4). f7cf2137 (019fe12e seg_3) is also the same: the check fails in both arms, so L1 did not run in either.
- Still on the pool: f7cf2141 (019fe1e1 seg_1 t0131, queued) and f7cf2153 (019fea0b seg_4 t0223, claimed by s8), plus f7cf2082r1. I will append them when they arrive. The gate request is unchanged.

## 2026-11-16T05:31Z WAITING: evaluator verdict on the combined exporter gate (BUG 2 fixed, REQUEST 05:29Z) and 3 pool jobs (f7cf2141, f7cf2153, f7cf2082r1), since 05:29Z

## 2026-11-16T06:04Z combined gate A/B: f7cf2082r1 in (append to 05:29Z REQUEST)
- 082r1 raw_81aae000 (repeat of the export timeout): both arms export fine now; check strict ok both (drift 5.8 vs 7.3 mm); L1 0/14 both, same fails
  (charms out of the pouch = known film-vs-soft-item contact item, f7c2). 6 host_filter tags in new arm. -> identity; the earlier rc124 was a timeout.
- Still pending: f7cf2141 (local, new arm L1 running), f7cf2153 (claimed on pool). Will append.

## 2026-11-16T06:22Z combined gate: f7cf2141 result (append to 05:29Z REQUEST)
- f7cf2141 (raw_019fe1e1, 6 seal attachments, tags/filters active; run on spkg6 = fp2 arm): L1 old 2/4 unstable, 2 seal joint breaks -> new 3/4 stable, 0 breaks (better).
- isaac_check fails in BOTH arms (old 9.4 cm, 6 bodies over tol; new 22 cm, 7 bodies). Not a new failure, but drift is larger in the new arm; one run each, so this is flagged, not settled.
- Still pending: f7cf2153 (claimed on rss-pool-s8 since 03:47Z; 240 min timeout ends ~07:47Z). Base jobs otherwise 200/201 in.

## 2026-11-16T06:50Z combined gate: f7cf2153 run locally
- f7cf2153 has been claimed on rss-pool-s8 since 03:47Z with no result, so the runner looks stuck. The VM is lightly loaded (14/32), so I'm running it here (PID 3689382). It's the last base job (200/201 in); I'll append it to the 05:29Z REQUEST when it finishes. Nothing else from me is blocking the gate.

## 2026-11-16T07:37Z combined gate: f7cf2153 in, base set complete (201/201)
- f7cf2153 (019fea0b seg_4 t0223, run on l4j): old and new are identical. Check strict ok in both (0.35 mm), L1 1/1 stable in both, no joint breaks. The new arm only adds 1 host-filter tag. L1 wall time 668 vs 672 s.
- This completes the 201 base jobs for the 05:29Z REQUEST GATE. Every difference has been explained as noise, an improvement or a pre-existing failure (see the earlier entries). The md5s are unchanged: live ef043583 (on 1b3999cc), pipe 839310f4 (on a49e46a7), level1_attfilter 4bcebad0 (film agent v2 97b6dd0f), mech_runtime 25d55477.
- Note: this job ran on the pre-BUG-2 package (pipe 4f789b27). The BUG 2 fix only changes tagging of pre-filtered pairs, and this scene has none of those.

## 2026-11-16T07:37Z WAITING: evaluator verdict on the combined exporter gate (REQUEST 05:29Z), since 05:29Z

## 2026-11-16T09:28Z NOTE combined gate round 2: fcf71dbd box_clasp_0 rest failure = my catch-target hunk; fix = drop that hunk (test running)
- Reproduced locally: my own A/B job f7ccx100 (and pool f7cf2060) already shows it. New arm box_clasp_0 rest_relative_rotation 0.0415 rad
  (old 0.0021), held_at_rest False, mechanisms_ok True -> False. I missed it because isaac_check also failed in the old arm on that twin
  (6 bodies over rest tolerance), so I read it as unchanged. My mistake.
- Cause: the twin exports the snapped lid 2.55 deg off its mated pose. The root cause is the twin's hinge axis (00:36Z DECISION, option A,
  never applied). With the target at mated, the capped drive turns the lid 2.4 deg toward mated during the rest window. So the start is not a
  rest state for the correct target, and the rest check is right to flag it.
- Why not the other options: a ramped target still turns the lid at rest (only later, which games the window). Changing the check so it
  tolerates a catch closing toward its target would be a relaxed check. Moving the lid to mated at export would be a start correction
  inside the draped film (the same kind of change as the declined 6dd option B).
- Fix: remove hunk 3 (catch target = mated) from the combined diff. Keep tape snap + FilteredPairs + BUG 2. That hunk only changed fcf71
  (2.55 deg) and 6899141a (0.35 deg), and fcf71's L1 was 7/13 in both arms, so the gate loses no measured gain. fcf71 then behaves as live
  (check ok). The real fcf71 fix stays the twin hinge axis (film agent/tri4). Hunk 3 can come back later as a guard once the twins are
  consistent.
- New md5s (rebuilt from mkpatch ts -> fp -> fp3; vs ef043583/839310f4 only the 6 catch lines differ): fleet usd_export e93054d5
  (on 1b3999cc), film pipe 75b7c925 (on a49e46a7). level1 97b6dd0f and mech_runtime 25d55477 unchanged.
- Running: local fcf71 export + isaac_check x2 with the new pipe (~/rss/fixes/f7c/fcf71/rb4test). REQUEST for the short re-gate follows
  when both checks are in.

## 2026-11-16T09:39Z REQUEST short re-gate of the combined exporter (fcf71dbd fix: catch-target hunk removed)
- New md5s: fleet usd_export e93054d5 (on live 1b3999cc), film pipe 75b7c925 (on a49e46a7). Unchanged: level1 97b6dd0f,
  mech_runtime 25d55477. Package: gs://rss-frozen1000-sync/scratch/f7c/combined_gate/rb4_nocatch/ (README, MD5SUMS, live.diff, pipe.diff,
  drop_catch_vs_ef043583.diff, fcf71_check/).
- What changed from round 2 (ef043583/839310f4): only the 6 lines of the catch-target-mated hunk are removed. Tape snap, FilteredPairs v2
  and the BUG 2 fix are byte-identical (same mkpatch scripts: ts -> fp -> fp3).
- Local test, fcf71dbd, 2 exports + isaac_check with 75b7c925: box_clasp_0 rest rotation 0.0018 / 0.0021 rad (live 0.0018; with the hunk
  0.0415), held_at_rest True, mechanisms_ok True in both runs. The export counts show 18 seal attachments pre-filtered and left untagged
  (BUG 2 behaviour). The overall check on my film_src twin still fails rest drift in both runs (6 / 9 bodies), the same as the live arm on
  that twin (f7ccx100 old: 6 bodies). The evaluator's bundle passes live, so that drift is twin-specific, not the exporter.
- Suggested re-gate, as the coordinator outlined: fcf71dbd x2 (isaac_check + level1), the 2 missing L2 runs, and 6899141a once (the only
  other scene the hunk touched, 0.35 deg; it now returns to live behaviour). level1 is unchanged, so no L1 suite re-run is needed.
- Consequence: fcf71dbd is no longer a claimed fix of this gate (its L1 was 7/13 in both arms anyway). The real fcf71 fix stays the twin
  hinge axis (00:36Z option A, film agent/tri4). After that twin fix, the catch target can come back as a guard.
- After the gate passes: the film agent rebases its pipe/kit on 75b7c925.

## 2026-11-16T09:40Z WAITING: evaluator re-gate of the combined exporter (e93054d5 / 75b7c925, REQUEST 09:39Z), since 09:39Z

## 2026-11-16T10:05Z NOTE 8b05e381 elastic band: started (exporter axial elasticity for elastic loops)
- Live already frees the axial spring for PRE-STRAINED loops (the bundle bands, rest_scale 0.82) and coiled wire. The free elastic_band
  (band(), RUBBER E 1.5e6 Pa, r 1 mm, built unstrained) is the case that stays locked, so 'bound' (strain >= 0.003) cannot be reached.
- Candidate: every closed rod (band, O-ring) built unstrained gets the same spring on each joint: k = EA / span from the twin's own E and r
  (~800 N/m per 5.9 mm span here), rest = its length as built. Open rods (cables, cords), coils and pre-strained loops are unchanged.
  Built on top of the combined re-gate candidate (live e93054d5 -> 2a415b6e, pipe 75b7c925 -> 86e67af8). Testing now: export + rest check,
  a known-force stretch rig (strain must equal F / 2EA), then a pool A/B over all scenes with closed rods, then a gate REQUEST.

## 2026-11-16T12:45Z DECISION: 8b05e381 elastic band, PhysX does not honour the band's EA at 16 iterations
- Known-force stretch rig (band/rig/stretch3.py: the exported 8b05 elastic_band alone, one capsule held, force F on the opposite capsule;
  strain must be F / 2EA, EA 4.7 N from the twin's E 1.5e6 Pa and r 1 mm). Springs as approved: k = EA/span (670-890 N/m), 24 capsules of 24 mg, 500 Hz.
- Result: linear and steady, but the band is 1.66x too stretchy (GPU, 16 position iterations; 2.0x when the load lands on a heavy body; CPU 6x).
  The joint springs are authored correctly (sum of 1/k = loop length / EA). The cause is PhysX's solver: a light, stiff capsule chain does not converge in 16 passes.
  Damping and rate change it (2000 Hz: 1.2x), iterations fix it: 100 its 1.26/1.64x, 160 1.00/~1.35x, 255 (PhysX max) 0.85x (light load point) / 1.18x (heavy load point).
- Options:
  A) Ship the springs at 16 iterations. The band stretches and 'bound' (strain >= 0.003) becomes reachable, but about 2x softer than the real band.
  B) Ship the springs and give an elastic loop's capsules 255 position iterations (PhysX max). Within 20% of F/2EA in both load cases (same principle as the
     tape-film iteration law). Cost: the band's island runs 255 passes. L1 wall time is being measured now on 8b05 (A vs B, local).
  C) Raise the scene rate for scenes with bands. Rejected: much more costly for every body.
- Recommendation: B, if the L1 time cost on 8b05 is acceptable (result follows). Built: exp/mkpatch_band2.py (after mkpatch_band.py):
  film pipe a3f2b6b5 (on 75b7c925), live 757fc174 (on e93054d5 = current fleet). Open rods, coils and pre-strained loops are unchanged.
  Pre-strained loops and coils (already live) use the same springs at 16 its, so they are likely just as soft. Not changed here; a follow-up if wanted.
- Pool A/B for option A: 2 test jobs posted (4_f7c_f7cel001, f7cel015 = 8b05, spkg7 41a0e10a, sjob7 15c31a55); the other 40 follow when they pass.

## 2026-11-16T12:54Z 8b05e381 band: option B cost and an L1 finding (adds to the DECISION above)
- L1 on 8b05 (original twin + tri1 goal_used.json, local): option A sim 32.7 s / wall 541 s; option B (255 its) sim 36.8 s (+12%) / wall 546 s. Cost is small.
  The B export (film pipe a3f2b6b5) writes exactly 255 on the 24 band capsules and nothing else (manifest rod_elastic_loop_iters_255 1).
- 'bound' fails in BOTH arms for a reason outside the exporter: tri1's goal sets mechanisms.elastic_band = 'bound' but has NO pose for the band
  (no elastic_band entry in goal poses), and the band is 'measured only' (no joints to drive). So L1 leaves the band at its start pose:
  length = natural, strain 0, enclosed 0. The exporter change lets the band stretch, but the goal must place it, stretched, around loose_half_a
  (its rod nodes/capsule poses). -> tri1 (goal). Until then, no L1 can show 'bound' on 8b05.
- Also seen: the other 5 closed loops in 8b05 are pre-strained (live springs, 16 its), so they are likely ~2x soft as well. Extending B to every rod with an
  axial spring (pre-strained loops, coils) would be consistent. I recommend that as a follow-up, not in this gate.

## 2026-11-16T12:56Z 8b05e381 band: pool A/B started (option A pkg)
- Test job f7cel001 (07720ed1, 1 closed band): old = new (check strict ok, L1 46/46 both, 24 elastic loop joints in new, L1 58 vs 62 s). Harness OK.
- Posted the other 40 closed-rod scenes: queue/5_f7c_f7cel002..042 (pkg spkg7 41a0e10a, sjob7 15c31a55; old pipe 75b7c925 vs new 86e67af8). f7cel015 (8b05) still on the pool.
- Pool queue is ~525 deep, so results will be slow. If the 12:45Z DECISION picks B (255 its), I re-run with a B pkg (pipe a3f2b6b5 / live 757fc174) on the same list.

## 2026-11-16T12:56Z WAITING: band DECISION 12:45Z (A springs @16 its vs B 255 its) and pool A/B f7cel002-042 (posted 12:56Z)

## 2026-11-16T13:04Z 8b05 elastic band: option B A/B posted (option A withdrawn)
- inbox 13:02Z (DECISION B) handled. Withdrew my 33 queued option-A jobs (f7cel*); 9 already claimed on the pool will finish, their results are ignored.
- Posted 42 GATE A/B jobs at priority 2: queue/2_f7c_f7ceb001..042 (Needs: gpu, Runner: bash). Old arm = fleet film pipe 75b7c925 (= live e93054d5 hunks),
  new arm = option B pipe a3f2b6b5 (axial spring k = EA/span + 255 position iterations on elastic-loop capsules). Pkg jobpool/inputs/f7c/spkg8.tgz 3a33bc39,
  sjob8.sh 89e2917b. Per scene: export, isaac_check, L1 both arms; results out/f7c/f7cebNNN/RESULT.md. Live variant for the gate: 757fc174 (on e93054d5).
- REQUEST GATE follows when the 42 are in. Meanwhile: stretch-rig measurement of pre-strained loops and coils (approved follow-up).

## 2026-11-16T13:30Z 8b05 band option B A/B: 3/42 in, two repeats posted
- 006 (7 bands): same (21/21, strict ok both). 002 (1873b5fd, 15 bands): L1 11/11 both, but the new arm exported only 14 bands. Its RSS export settle hit 1441
  SuperDex Newton solver failures (old arm: 0), so one band came out as a visual-only snapshot. That happens before my code runs (the settle is RSS, my hunk only
  writes USD), so it looks like the known settle nondeterminism. Repeats posted: 2_f7c_f7ceb002r1/r2.
- 001 (07720ed1, 1 band): L1 46/46 -> 44/46 (2 pencils' containment 0.92). Possible cause: PhysX solves an island at its highest iteration count, so pencils touching
  the band also get 255 iterations. Repeats posted: 2_f7c_f7ceb001r1/r2. The option-A run of this scene was 46/46 in both arms.
- Rig follow-up: stretch4.py reproduces the free band's 1.6x softness at 16 iterations. Measuring 019ff5d7 spring_cord now (a closed coiled loop, live coil springs).

## 2026-11-16T13:49Z NOTE band follow-up: coils are not soft (no change needed)
- 019ff5d7 spring_cord (closed coiled loop, live coil springs k ~37 N/m, capsules ~70 mg, 960 Hz, 16 iterations): a single coil joint pulled in isolation (rig/pair.py)
  gives 0.956 of F/k at 0.05-0.4 N, so it is within 5%. The whole-ring pull is not a valid measure for a coil (the ring bends before its strands go taut).
  The band's softness comes from very stiff springs on very light capsules (k/m about 60x higher than on the coil), which coils don't have. So coils stay as they are.
- Pre-strained loops: none of the bands I checked (e1461cff, 61ffc4dc, raw_88898040, 77a9ce61) is pre-strained; they are unstrained closed rods and are already in
  the option-B A/B. I'll find the pre-strained ones from the f7ceb manifests (rod_prestrained_joints) and measure them as they come in.

## 2026-11-16T13:51Z 8b05 band option B A/B: 15/42 in, NOT clean so far (5 scenes lose L1 checks)
- Same in both arms: 005 006 010 014 016 017 018 020 023 (016 fails the check in both arms). 002: the settle exploded, repeats queued.
- Worse in the new arm (L1 old -> new):
  - 001 07720ed1: 46 -> 44/46 (pencil_1_03 and pencil_1_06 containment 0.92)
  - 003 22c56e99: 13 -> 12/13 (tag_stack_11 region 0.76)
  - 007 39fc7ea2: 35 -> 32/115, now unstable with 6 joint breaks (ties in pouch_2)
  - 008 3cf90ff9: 16 -> 13/25 (sleeves and hair ties out of shipping_box / sleeve)
  - 013 85eb8669: 12 -> 11/12 (hair_tie_1 fully out of sleeve_1, 0.0)
- Option A runs that already finished (springs at 16 iterations, same scenes) also lost checks: 003 13 -> 12, 008 15 -> 12. 001 and 007 were unchanged under A.
  So part of the loss comes from the stretch itself (bands that used to be rigid now stretch) and part from the 255 iterations (001, 007). One PhysX island runs at its
  highest iteration count, so items touching a band are solved at 255 too.
- Next: a local copy of 013 (job f7ceb013x, keeps the bundles) to see how hair_tie_1 leaves the sleeve: a stretched tie snapping back, damping, or the goal pose.
  028 hit a transient twin-fetch failure and was reposted as 028r1. No GATE request until this is explained.

## 2026-11-16T14:10Z band B: 013 is noise (local repeat), repeats posted for 003 007 008
- Local repeat of 013 (f7ceb013x): old 10/12 and new 10/12. Hair-tie-in-sleeve containment flips in BOTH arms (old: ties 1 and 3 out; new: ties 1 and 2 out). So the
  pool's 12 -> 11 is noise.
- Repeats (2 per scene, priority 2) posted for 003, 007, 008; 001 and 002 repeats already queued. Verdict after they come back.

## 2026-11-16T14:12Z band B A/B: 31/42 in, real regressions (gate held)
- Same (17): 005 006 010 014 015 016 017 018 020 022 023 027 035 037, plus 013 (noise per the local repeat), 041 (check better), 040 (U flag only).
- Real or likely real (L1 old -> new):
  - 001 07720ed1: 46 -> 44 three times out of three (deterministic)
  - 009 43357b45: 82 -> 22/82, and isaac_check FAILS at rest: black_tag cloth tags move 0.24-0.42 m in 1.5 s (old 0.011 m); band rope drift 25 mm (old 2.3 mm)
  - 012 77a9ce61: 10 -> 4/12, unstable, 7 breaks
  - 025 d0f27295: 30 -> 27, unstable
  - 026 e1461cff: 4 -> 2/4
  - 038 019feb95 t0275: 4 -> 2/5, 3 breaks
  - 007 39fc: 35 -> 32, unstable, 6 breaks
  - 003 / 008: repeats pending
- So option B (springs + 255 iterations) is NOT clean as built. Debugging 009 locally (export with the B pipe, then the same bundle at 16 iterations, isaac_check both)
  to split the stretch itself from the 255-iteration island effect on the cloth tags and on bodies in contact. The DECISION with numbers follows.

## 2026-11-16T14:52Z DECISION 8b05 band option B: the 255 iterations break other films in the scene (gate held)
- Pool A/B option B (springs + 255 its): 38/42 base jobs in. Same on 22. Lower on 001 (46 -> 44, 3 of 3 runs), 009 (82 -> 22, rest check fails),
  012 77a9 (10 -> 4, seal joints break), 025 (30 -> 27, unstable), 026 (4 -> 2), 038 (4 -> 2, seal breaks), 007 39fc (35 -> 32), 033/024 (-1).
- Local split on 009 (43357b45; isaac_check at rest, same bundle, only the band changed):
  B (springs + 255): FAIL, cloth tags (black/white_tag) move 0.18-0.22 m in 1.5 s.
  springs at 16 its: PASS (tags still, band drift 4.3 mm).
  NO springs, 255 its kept (locked like today): FAIL, tags move 0.17-0.28 m.
  => The springs are fine. The 255 iterations cause it. PhysX GPU runs the whole scene at the highest iteration count it finds, so
  the cloth tags, films and seal joints far from the band also get 255. It is the same effect as 8c34's felt: twin films with default
  (unsourced) cloth stretch moduli only look right while the solver is unconverged at 16 its. So "no other bodies change" was wrong. Sorry: the 8b05-only timing test could not show it.
- Options:
  A) Springs at 16 its: band 1.66-2.0x too soft (declined at 12:45Z). Other bodies are unchanged except the stretch itself (option-A pool also lost 003/008).
  B) Keep 255: every scene with a band also changes all of its films and joints. Clean only after the film agent gives those films sourced moduli (as for 8c34 felt).
  C) The lowest iteration count that leaves the films alone: 64 and 128 are being tested on 009 now. Rig ratio at 128 is 1.07-1.11 (light far end) and 1.45 (heavy far end);
     at 64 about 1.4-1.6. SuperDex-shell scenes already run at 64 scene-wide.
  D) Hold the band change until the films have sourced materials (B then becomes clean).
- Recommendation: wait for the 64/128 result (~30 min). If 128 is clean on 009, take C at 128 and run a new pool A/B. If not, take D, and give the film agent
  the list of band scenes whose films change at 255 (009 tags, 012 and 038 seals, 001 pencils?, 025 tag stacks, 026).

## 2026-11-16T15:04Z REQUEST (film agent via coordinator): 8b05 band change HELD (option D); band scenes needing sourced film/seal values
- 009 (43357b45) rest check, band capsules at N iterations, everything else unchanged: 16 PASS strict (tags <=0.06 m); 64 ok but NOT strict (black/white tags
  move 0.08-0.14 m); 128 FAIL (0.16-0.17 m); 255 FAIL (0.18-0.28 m). Any count high enough to honour the band's EA (>=128) moves the cloth tags, so no count gives C.
- Per the 14:59Z answer: D. The exporter band change (pipe a3f2b6b5 / live 757fc174) stays parked. The springs themselves are validated (16-iteration arm passes the rest check).
  It becomes clean once the films in these scenes have sourced moduli and seal values. Then I rerun the pool A/B (pkg ready: band/pool/pkgdir8, sjob8.sh).
- Band scenes whose non-band films or joints change at high iterations (old -> new L1 under option B):
  - egoinfinity__43357b45a17247a4b... (009): cloth tags black_tag_*/white_tag_* (82 -> 22, rest check fails)
  - egoinfinity__77a9ce61eed145f58... (012): bag seals seal_initial/seal_1 break (10 -> 4, unstable)
  - openaoe__raw_019feb95... t0275 (038): open_bag_seal breaks, display_card containment (4 -> 2)
  - egoinfinity__07720ed1360a4010b... (001): pencils leave pencil_box_1 (46 -> 44, 3/3 runs)
  - egoinfinity__d0f2729536564397b... (025): bundled_tag_stack tags (30 -> 27, unstable)
  - egoinfinity__e1461cffa5a54a17b... (026): stack_first/second containment (4 -> 2)
  - smaller/possible: 39fc7ea2 (007, 35 -> 32, 6 breaks), 3cf90ff9 (008, repeats pending), 22c56e99 (003, repeats pending), 019fdbd0 (033), ce2ee245 (024), 61ffc4dc (011, seal breaks 2 -> 5).
  Full scene ids: ~/rss/fixes/f7c/band/pool/map7.txt (f7cel NNN = f7ceb NNN). I'll append 004 029 030 032 036 and the repeats when they land.
- Appended (pool results in since 15:04Z, old -> new under option B): 003 22c56e99 13 -> 9u/12 (repeats: real), 008 3cf90ff9 13 -> 10 (real), 007 39fc 35 -> 41/42 but unstable with 6 breaks
  (changes both ways), 004 26552dad check ok -> fail, 028 raw_198e5408 12 -> 11 + check fail, 030 raw_88898040 / 036 019feb7b stable -> unstable, 032 019fd5ca check better.
  Add 003, 008, 004, 028 to the film list. 029 still pending (irrelevant now: change parked).

## 2026-11-16T15:04Z WAITING: film agent's sourced film moduli + seal values for the band scenes (since 15:04Z REQUEST)
- Nothing else open on my side: combined exporter deployed (e93054d5), band change parked (option D, pkg ready), catch-target guard waits for the fcf71 twin hinge fix.

## 2026-11-16T15:46Z REQUEST GATE: export determinism (rod material values from the built rod); the settled pose is inherently not reproducible
Cause found. The twin build runs whole-scene physics before the export, even at --settle 0 (join_settle: e.g. 77a9ce61's bags have settle_frames 50).
That settle is not bit-reproducible: two live exports of 77a9ce61 give particle positions up to 0.09 mm apart (4 SuperDex threads); with 1 thread
it is still 0.36 mm, so it is not a threading switch. The built model positions (model particle_q) are bit-identical. The exporter then derived
rod mass, inertia and bend/twist drive stiffness/damping from the SETTLED centerline. Those are material values, so they now come from the built rod.
Fix (exporter only, 60 diff lines): rod capsule mass, inertia, section + drive stiffness/damping and coil parameters from the built centerline;
an unstrained band's natural/free length from the built loop (the code comment already said "as built"). Pose is unchanged: it is still the settled state.
- live usd_export f059be61 (base e93054d5), film pipe c7497897 (base 75b7c925), same hunks. Package: gs://rss-frozen1000-sync/scratch/f7c/export_det/
  (README, MD5SUMS, live.diff, pipe.diff, mkpatch_det.py, identity tools exp.sh/cls.py/cd.py).
- Identity test, 2 settle-0 exports per scene with the patch:
  77a9ce61: mass, inertia, all drive stiffness/damping and band natural lengths are now identical (live: ~1.9k prims differ on each).
  b9f27076: only 20 lines differ (the arms' joint state, below). 61ffc4dc: 430 lines differ (evaluator saw ~1.2k on live), all settled state.
- Not byte-identical. What still differs is settled state, and it follows the build settle: body/capsule translate+orient, joint localPos/localRot,
  capsule height, film points/extent, robot joint state + drive targetPosition (arm sag ~4e-4 rad from the build's MuJoCo steps), seal rel_pose,
  band strain_at_export/node coords, and the soft rest-offset fit (contact/restOffset fitted to each film's settled clearance, by design).
  Making those identical needs a deterministic SuperDex/MuJoCo-warp build settle (engine work, not the exporter).
- Effect vs live: at most 5e-5 relative on mass/stiffness (live's own run-to-run noise is 3e-5); identical on 019ff5d7 (coil scene, no build drift).
  So L1 behaviour should be identity. Suggested gate: the 3-scene identity test on the authored attributes, plus the L1 suite.
Options for the rest (DECISION, no action without approval): (a) accept the settled pose as non-reproducible (recommended; byte checks should compare
authored attributes only); (b) robot drive targets = the controller's commanded pose instead of the settled one (removes the arm lines; small behaviour change);
(c) an engine-side deterministic settle (large, SuperDex/MuJoCo-warp owners).

## 2026-11-16T15:46Z WAITING: evaluator gate on export_det (15:46Z REQUEST) + DECISION a/b/c; band change parked until sourced film/seal values (since 15:04Z)

## 2026-11-16T16:11Z NOTE: pre-strained loops measured (approved follow-up), and DECISION (a) noted
- DECISION (a) on export determinism received (16:04Z): settled pose accepted as non-reproducible; identity compares authored attributes only. Waiting for the evaluator gate.
- Stretch rig (stretch4, known load, increment over F=0) on 8b05's pre-strained bundle bands (rest_scale 0.82, live exporter e93054d5):
  white_bundle_1_band 16 its 1.76-1.80x too stretchy, 255 its 0.80-0.81; black_bundle_band 16 its 1.64-1.71x, 255 its 0.78-0.81.
  Same as the free band (16 its 1.66x, 255 its 0.85). Coil (019ff5d7 spring_cord) was 0.96 at 16 its, so coils need nothing.
- So the option-B extension (255 its) would cover pre-strained loops, but 255 its reach every film in the scene, so it is parked with the band change (D) until sourced film/seal values land.
  Pre-strained scenes so far: 8b05e381 (5 bundle bands, 120 joints) and 019fea1c seg_1 t0123 (23 joints). Files: ~/rss/fixes/f7c/band/rig/ps4_*.json.

## 2026-11-16T18:16:01Z NOTE: export_det gate held on b9f27076 (18:14Z) -- investigating
- Settle-0 exports of b9f27076 running now: live e93054d5 vs candidate f059be61 (~/rss/fixes/f7c/det/gb9f/{live,det2}). Next: compare band_001's
  mass, drive stiffness/damping, natural/free length (built vs settled), find what spills it, fix faithfully, then REQUEST re-gate.

## 2026-11-16T18:24:19Z NOTE: b9f27076 export_det hold, first finding (authored values ~1e-6 apart: the code change cannot spill band_001)
- Two settle-0 exports of b9f27076 on THIS VM, live e93054d5 vs candidate f059be61 (~/rss/fixes/f7c/det/gb9f): band_001 has NO differing attribute.
  Over the other 97 rods, mass, inertia and drive stiffness/damping differ by ~1e-6 relative (e.g. band_002 seg mass 2.0571551e-5 vs 2.0571548e-5;
  rotX stiffness 3.4541001e-6 vs 3.4540972e-6). Band natural length = built loop 0.0714340 m vs settled 0.0714340 m (strain at export -4.6e-7),
  so no added tension. Live-vs-live exports of this scene differ by MORE (~3e-5) than live-vs-candidate.
- So the candidate's authored physics on b9f equals live's within live's own run-to-run noise. b9f's L1 is known to depend strongly on the
  bundle (non-reproducible build settle; earlier pkg6 runs: 12x3 / 6,9,7 / 9x3 across bundles). If the 3 candidate L1 runs share ONE bundle, they are
  one settle draw, not 3 samples. Evaluator: were the 3 candidate runs from 1 export or 3?
- Test posted (priority 2 gate jobs): queue/2_f7c_f7cdb1..4: each does an independent live export and an independent candidate export (settle 100,
  same twin, same goal), isaac_check, and 2x L1 per arm -> 4 bundles per arm, 8 L1 runs per arm. Pkg jobpool/inputs/f7c/detpkg.tgz 8981ae15, detjob.sh a2e76941.
  If the arms overlap, I will REQUEST the re-gate with no code change. If the candidate stays lower on every bundle, I will isolate it hunk by hunk.

## 2026-11-16T18:28:29Z NOTE: b9f27076 export_det hold, evaluator bundles = same scene to 1e-6; null control posted
- I checked the evaluator's own bundles (jobpool/out/evaluator2/ds_db544e out.tgz, old e93054d5 vs new f059be61). In both arms' manifests, every
  body pose is bit-identical except the arm links at 1e-10. band_001 differs only in bend k 1.97905e-4 vs 1.97905e-4/1.97906e-4, twist k at the
  6th digit and inertia floor 1.583244e-9 vs 1.583243e-9. Mass and natural length (0.0714340 m, strain at export -5e-7) are identical. So the
  candidate is the live scene perturbed at ~1e-6, and nothing in band_001 was tensioned or made heavier.
- The evaluator's 3 jobs exported the same two near-identical bundles 3 times (settled poses repeat here). So old 10/9/10 vs new 6/7/9 is
  L1 run spread on two bundles that differ at 1e-6, which points to L1 being sensitive to tiny perturbations (chaotic band-in-bag outcome), not a material change.
- Testing it directly (priority 2 gate jobs): queue/2_f7c_f7cpc1..3 = the live bundle plus 9 copies with every rod capsule mass scaled by (1 +-1e-6)
  under random seeds (pkg ppkg.tgz c2468e0a, pjob.sh ba90c97e, perturb.py), 1 L1 each. Plus f7cdb1..4 (running): 4 more L1 per arm, live vs candidate.
  If the null copies spread over 6-10/18 and fail band_001 too, the hold is noise at this scale, and I will REQUEST the re-gate with no change.

## 2026-11-16T18:49:15Z NOTE: b9f27076 export_det interim: 2/4 A/B jobs in, arms overlap
- f7cdb2: live 10,10 / candidate 9,10. f7cdb3: live 9,8 / candidate 11,9 (of 18). Strict rest ok in all 4 bundles.
- containment(band_001, bag_1) FAILS on LIVE too (f7cdb3 live run 2), and passes in 2 of 4 candidate runs. Pooled so far, with the evaluator's 3 pairs:
  live 10,9,10,10,10,9,8 (mean 9.4) vs candidate 6,7,9,9,10,11,9 (mean 8.7). Waiting for f7cdb1/4 and the null control f7cpc1-3 before the re-gate REQUEST.

## 2026-11-16T19:05:21Z REQUEST: re-gate export_det f059be61 UNCHANGED: the b9f27076 drop is L1 noise at the 1e-6 scale, not the change
- In the evaluator's own bundles, live and candidate are the same scene to ~1e-6: every pose is bit-equal, band_001's mass and natural length are identical, and bend/twist k differ in the 6th digit.
  Nothing tensions or loads band_001.
- 4 independent export pairs (f7cdb1-4, 2 L1 each), L1 passed of 18:
  live 9,8 / 10,10 / 9,8 / 11,11 (mean 9.50; containment band_001/bag_1 FAILS in 5 of 8 LIVE runs);
  candidate 10,10 / 9,10 / 11,9 / 10,10 (mean 9.88; band_001 fails 2/8). Strict rest ok in all 8 bundles.
- Null control (f7cpc1-3): the live bundle with only rod masses scaled by (1 +-1e-6) under 9 random seeds scores 8-11/18, and band_001 fails in 3 of 9.
  So a perturbation this size, with no exporter change, reproduces the evaluator's spread and its band_001 failure.
- Pooled with the evaluator's 3 pairs (11 runs each): live mean 9.55 (8-11) vs candidate 9.18 (6-11), with band_001 failing 5/11 in each arm.
  The evaluator's 6,7 came from one candidate bundle rerun 3 times, i.e. one draw of a chaotic band-in-bag outcome.
- So no fix is needed: re-gate the same files (live usd_export f059be61 on e93054d5 (still live), film pipe c7497897 on 75b7c925; package gs://rss-frozen1000-sync/scratch/f7c/export_det/).
  Suggested b9f bar: compare against a live spread over several bundles or perturbed copies (8-11/18 here), not a single A/A pair.
  Evidence: gs://rss-frozen1000-sync/scratch/f7c/export_det/regate/ (regate_table.md, detjob.sh, pjob.sh, perturb.py); raw results jobpool/out/f7c/f7cdb1-4, f7cpc1-3.
- Repeatability set: unchanged from the 15:46Z request (77a9ce61, b9f27076, 61ffc4dc authored-attribute identity), already passed in the hold message.

## 2026-11-16T19:15:27Z NOTE: seated rss.screw export today (answer to 19:13Z) + 8e0ce819 cause + proposal (DECISION)
- How a SEATED screw is exported (live usd_export e93054d5, _screw()): a near-rigid weld between the screw and the part it threads INTO,
  split in two so it cracks on axial torque only (as RSS): seated_0 = RevoluteJoint about the axis (holds position + bending; breakForce if given),
  seated_1 = D6 locking only the twist, breakTorque = crack_torque. Plus a carrier + threaded slide/turn/gear for the threaded state (disabled when seated),
  and the screw<->host pair collision-filtered. So a seated screw is LOCKED to its host already (it only cracks loose past crack_torque). RSS does the same (weld).
- 8e0ce819 is specific: rss.screw only knows 2 bodies (screw_left/right -> frame_inner). frame_outer, the part the bolt passes THROUGH, is in no mechanism
  in RSS or Isaac. It is held only by contact with the screw head/shank at the mated pose with zero preload -> free to pivot -> the X folds.
  Changing seated screws in general would not help and is not needed. The fix only has to touch screws that CLAMP A THIRD PART.
- Proposal (needs the twin to name the clamped part, i.e. a small spec extension, so DECISION):
  A (rec): rss.screw(..., clamps=("frame_outer",)). When seated, a clamp joint clamped_part <-> into on the screw axis: translations + bending locked
  (the faces held together), rotation about the axis = Coulomb friction as a velocity-0 drive capped at T_clamp (the same capped-drive law as the approved
  catch/GX011112 variant 2). Part of the seated state, so crack/re-seat toggle it with the weld. Holds the frame under its own weight, a hand torque above
  T_clamp still pivots it (no rigid lock). Same law in RSS (MuJoCo) so twin and export agree.
  T_clamp from the twin's own numbers: preload F = T_tight/(K d) (nut factor K 0.2, standard textbook value; T_tight ~ crack_torque), T_clamp = mu F r_bearing x 2 faces.
  8e0ce819 at its live crack 0.5 N m, M6, mu 0.65, r 6 mm: F ~420 N, T_clamp ~3 N m vs frame gravity torque ~0.4-0.8 N m -> holds, a hand can open it.
  B: exporter-only guess of the clamped part from geometry (no twin field): fragile and RSS would still fold -> not recommended.
- Next (does not depend on the answer): survey which of the 186 screw scenes have a third part clamped by a seated screw in the goal (geometry: bodies other
  than screw/host crossing the shank segment at the goal pose). Only those change under A; everything else must be byte-identical in the export.

## 2026-11-16T19:32:04Z NOTE: screw scene survey (which seated screws clamp a third part)
- Scan of 185/186 screw scenes (019ff39f seg_1: its export has no mechanisms), 666 screws: shipped export (film_reexport/src/<sid>/isaac) + L1 goal poses
  (from_gcp doability_level1 goal.json). Per screw: goal state, start state, and every other rigid body whose colliders cross the screw's head+shank
  segment at the goal pose (= a part the bolt passes through or presses on). Table: gs://rss-frozen1000-sync/scratch/f7c/screw/clamp_table.tsv (+ clamp_scan.py).
- 661 screws are seated at start or in the goal; they already export as a near-rigid weld to their host (my 19:15Z NOTE), and screws with nothing clamped are
  unaffected by option A (export byte-identical).
- 82 screws in 33 scenes have a third part on the screw segment. Those are the only scenes option A can touch. Clear clamp cases (bolt through one part
  into another): 8e0ce819 (frame_outer, NOT_VALID), 0f45226c (leg_frame_outer, support_ring), 803b6d61 (leg_frame_a, support_ring), ba0295fc (frame_a, spacers),
  z095 holoassist (leg frames, spacers), 1fbc5951, 2b1607e9, 5192991a, 626e5457, 8417143f, c1b3487b, f6fe3701, f72a09b4, reka 1b4829c7 (pump covers under nuts),
  019ff583 (back_cover), 019fdb5a (panel), 019fdf18 (drive_cover), 019fdf1a (retaining_bracket), 019fe71c, ec7c4013 (top_cover), 48e72efe (top_shield), 019fee96.
  Likely false hits (tool, wire or lid near the axis, not clamped): 706f315f and 019fd698 (screwdriver), 019fd4de (wire), 019febd1 (tub lid, r 49 mm), 019fe6f9, 019ff5a6.
- All of these except 8e0ce819 are L1 VALID today, so the A/B must show no worse on them (the 21 HIGH from your scan are all in or near this list).
- WAITING on the 19:15Z DECISION (A: rss.screw clamps=... + clamp joint with Coulomb friction about the axis, same law in RSS and Isaac). If approved, the
  twin edits (naming the clamped part) for the 33 scenes go to the film agent / scene owners; I build RSS + exporter + mech_runtime toggling.

## 2026-11-16T19:32:11Z WAITING: DECISION 19:15Z (screw clamp option A) since 19:15Z; export_det re-gate verdict since 19:05Z

## 2026-11-16T19:40Z NOTE: screw clamps= (DECISION A 19:25Z) started
- Building rss.screw(..., clamps=(...)) in a STAGED robosimstudio copy (spec field + RSS seated-state clamp row with Coulomb twist) and the exporter clamp
  joint (D6 on the screw axis, translations+bending locked, rotX vel-0 drive capped at T_clamp), mech_runtime toggles it with the seated state.
  Scenes without clamps= must export byte-identical (authored attrs). First twin edit: 8e0ce819. Will report the T_clamp inputs as sourced/working values.

## 2026-11-16T19:58:05Z NOTE: screw clamps= progress (RSS law built + verified on a rig; exporter + runtime staged; 8e0ce819 L1 running)
- RSS (staged robosimstudio, 5 files: specs/mechanism.py, scene/mechanisms.py, core/mechanisms.py, core/clamp_friction.py new, __init__):
  rss.screw(..., clamps=("part",), clamp_torque=T, clamp_mated=(pose,)) + rss.clamp_torque(tighten, d, mu, r_bearing, faces=2, nut_factor=0.2).
  While seated each clamped part is held on the screw axis (no slide, no tilt); its turn about the axis is Coulomb friction: stick (stiff weld
  anchored at the part's hole, torque read off its twist as the crack torque is) until the torque passes T, then slip (axis rows + a T torque
  against the turn every substep), stick again when the turn stops. Clamps only a part standing at its hole when the screw seats; off when it cracks.
- Rig (CPU MuJoCo, arm pivoting on a seated bolt): reads the arm's gravity torque exactly (0.2747 vs 0.2747 N m), holds under it with T = 2x;
  a ramped torque slips it at 0.50-0.53 N m for T = 0.5; with T = 0.4x gravity it swings with angular acceleration (G-T)/I to within
  one control step; cracking the screw frees it.
- Isaac: exporter (fleet e93054d5 + hunk -> 2fe70fef): per clamped part a D6 (translations + tilt locked, the turn a velocity-0 drive capped at T,
  contacts kept), listed with the seated joints; screws without clamps export as before. mech_runtime (25d55477 + hunk -> f140d80a): the clamp
  joint is kept out of the bolt-weld re-framing, switched on at a seat only if the part is at its hole, off at a crack.
- 8e0ce819 twin edit (staged, not published): both pivot screws clamps=('frame_outer',), T = 2.0 N m each from crack_torque 0.5 N m (twin working value),
  d 8.4 mm and bearing radius 5.2 mm (from the screw mesh), mu 0.65 (twin), nut factor 0.2 (Shigley). Base L1 6/8 reproduced (both seated_1 locks break).
- Note: level1's twin_info imports the live robosimstudio, so a clamps= twin cannot be L1-scored until the RSS change is deployed; my tests use a
  private doab copy whose twin_info reads the staged copy (env F7C_RSS_STAGE). The gate needs the RSS files deployed together with the exporter.

## 2026-11-16T20:08:27Z NOTE: screw clamps= -- 8e0ce819 fixed locally (L1 6/8 -> 8/8 stable x2, check strict ok); identity A/B on the pool
- First clamp export blew up (frames thrown 0.9 m): the goal's stack overlaps (frame_outer into frame_inner 2.65 mm, screw heads 0.9 mm into
  frame_outer) and a locked D6 fought that contact. Fix (both modelled as on the host): while a clamp holds, no contacts between the clamped part
  and the hole's part (the clamp is the model of their pressed faces: joint collisionEnabled false; Isaac rig: an ENABLED joint filters, a
  disabled one does not, so they collide again once the screw cracks or is loose), and no contacts between the screw and the clamped part
  (bolt in its bore, head bearing on it: same as the 2026-11-06 screw-host filtering). RSS filters the screw/clamped-part shapes the same way.
- 8e0ce819 (clamp twin vs shipped twin, live level1 with the staged twin reader): base 6/8 stable (both seated_1 locks break, screws read loose);
  clamp 8/8 stable, no joint breaks, in 2/2 runs; isaac_check ok + strict, mechanisms_ok, rest drift 0.15 mm.
  Ablation: clamp with contacts kept = 2/8 unstable (thrown); screw filter without clamp = 7/8 unstable. So the clamp is what fixes it.
- Candidate md5s: usd_export d98a31e4 (on fleet e93054d5), mech_runtime f140d80a (on 25d55477), robosimstudio core/mechanisms fe9cb621,
  scene/mechanisms 0c02e3aa, specs/mechanism d199c518, core/clamp_friction.py (new), __init__ (+clamp_torque). RSS unit tests 6/6.
- Running on the pool: 41 identity jobs (21 HIGH + 10 MEDIUM + 10 LOW screw scenes without clamps=, both arms pinned, authored-attribute
  compare; the local test on GX011415 came back IDENTICAL) and the 8e0ce819 3x L1 A/B. Then REQUEST GATE.
- Plan after this gate (no answer needed unless you object): the other 32 clamp-candidate scenes (19:32Z table) get clamps= as a second batch
  of twin edits, each A/B'd (L1 no worse) before staging. Torque law per screw: rss.clamp_torque(crack_torque, d, twin mu, 0.65 d) with 0.65 d =
  the mean bearing radius of an ISO 4762 socket head (dk 1.5 d) on an ISO 273 medium clearance hole (1.1 d); d cancels out of the torque.

## 2026-11-16T20:59:50Z REQUEST GATE: screw clamps= (DECISION A 19:25Z) -- robosimstudio + exporter + mech_runtime, one change set
Plain summary: a seated screw can now clamp the part its head presses (rss.screw clamps=): the part is held on the bolt axis and turns
only against a friction torque from the bolt's preload. Video_8e0ce819's opened X-frame now holds: L1 6/8 -> 8/8 in 3/3 pool runs (and
2/2 local), no joint breaks, isaac_check strict ok. Screw scenes that do not declare clamps export unchanged (41/41 checked). 18 more
screw scenes get a generated clamps= edit: L1 identical before/after in every run (2 per arm), check same or better.
- Package: gs://rss-frozen1000-sync/scratch/f7c/screw_clamp_gate/ (README.md, MD5SUMS, diffs, results/).
  robosimstudio (deploy together; all 5 files): specs/mechanism.py d199c518, scene/mechanisms.py 0c02e3aa, core/mechanisms.py fe9cb621,
  core/clamp_friction.py (new), __init__.py 7872fea7 (base: l4j live robosimstudio; rss/robosimstudio.diff, 682 lines incl. the new file).
  Fleet usd_export d98a31e4 (on e93054d5; usd_export.diff 78 lines). mech_runtime f140d80a (on 25d55477; 63 lines). level1 unchanged.
- Law (same in RSS and Isaac): translations and tilt off the axis locked; turn about the axis = Coulomb friction up to clamp_torque =
  rss.clamp_torque(tighten, d, mu, r_bearing, faces 2, nut factor 0.2). RSS: stick weld at the part's hole (torque read off its twist)
  / slip rows + a T torque every substep, stick again when the turn stops. Isaac: D6 per clamped part, rotX velocity-0 drive capped at T
  (creep <= 0.05 deg/s x load/T), on with the seated weld; runtime enables it at a seat only if the part is at its hole, off at a crack.
  While clamped no contacts clamped<->host (an enabled joint's collisionEnabled false; a disabled joint does not filter, verified) and
  none screw<->clamped part (as screw<->host since 2026-11-06).
- Tests: RSS unit tests 6/6 (reads the arm's gravity torque exactly, slips at 0.50-0.53 N m for T 0.5, Coulomb acceleration (G-T)/I,
  crack frees it); runtime logic test (crack -> clamp off; seat with the part at its hole -> on, 10 mm off -> stays off).
- Identity (both arms pinned, settle 0, authored attributes): 13 IDENTICAL, 24 differ only in settled state (robot joint state / poses /
  cloth points ~1e-7), 4 differ in attributes that differ the same way base-vs-base (local A/A: rod settled-centerline attrs on b1c4600e
  and 019ff656, robot joints on c83dd270, an attachment point on 019ff426). No prim added or removed anywhere. 019fe4da repeated (its
  base export crashed in the SuperDex settle once). Table results/identity_table.txt, A/A results/aa_out.txt.
- Clamped scenes (pool, base = shipped twin + live exporter vs twin + clamps=, check + 2 L1 per arm; results/clamp_table.txt):
  8e0ce819 6/8 b2 x3 -> 8/8 x3. 18 generated scenes (results/keep_batch2.txt): every L1 run equal; check equal except c1b3487b and 019fe71c
  base fail -> clamp ok (base carrier drift / noise). Excluded from batch 2: f72a09b4 (clamp arm check fails 2/2 on a gravity-free
  screw CARRIER of the unclamped central nut drifting 51 mm; L1 12/12 both; helper body only, but I don't call it no-worse), and
  1ffd39ac / a8fdc5ab / 019fdb5a (clamped part is an asset-internal body; needs an entity map, later).
- ASK: (1) evaluator gate on the files above; (2) after deploy, the 19 twin edits (8e0ce819 by hand: twins/8e0ce819_twin; 18 generated:
  scratch/f7c/screw/clampgen/<sid>/twin, edit.json records every input) go through the kit (I can stage + publish them myself with
  KIT_POOL=1 once the RSS files are live; say if the film agent should do it instead). Inputs per screw: tightening torque = the twin's
  crack_torque (working value), mu = the twin's part friction, bearing radius 0.65 d (ISO 4762 head on an ISO 273 hole), nut factor 0.2.
- Note for the evaluator: live level1's twin_info imports the live robosimstudio, so a clamps= twin cannot be scored before the RSS files
  are deployed; my runs used a doab copy whose twin_info reads the staged robosimstudio (level1.py itself unchanged).
- 2026-11-16T21:00:24Z addendum (inbox 19:39Z read: export_det f059be61 passed, fleet exporter deploys deferred to ~01-03Z): the clamp exporter
  hunk is ready on both bases -- exporter/usd_export.py d98a31e4 (on e93054d5) and exporter/usd_export.clamp_on_f059be61.py 9d6cdbbf
  (on export_det f059be61; identical hunks). Deploy whichever matches the fleet then; the robosimstudio + mech_runtime files don't touch
  the exporter. The 19 clamp twins should be published only after the RSS files and the exporter are both live.

## 2026-11-16T21:00:28Z WAITING: evaluator gate on screw clamps= (REQUEST 21:00Z above); then twin publishes after the deploy
- No own jobs running. Stopping (DONE written) as asked at 16:04Z; wake me on the gate verdict, a deploy, or new work.

## 2026-11-16T21:09:21Z NOTE: clamp exporter rebased on f059be61 ready (9d6cdbbf, scratch/f7c/screw_clamp_gate/exporter/); stopping until the gate verdict/deploy

## 2026-11-16T21:40:44Z NOTE: kit v10 noted
- None of my kit runs ended with 'ERROR: copy to out/ failed' (grepped all my publish logs: pubkit, pubkit3, pubkit4, ts/pub). No sid to report.
- Next publishes (8e0ce819 clamp twin first, then the 18 generated) will use kit LATEST v10 (publish_fix.sh cb0cd890) with KIT_POOL=1, after the export_det + clamp deploys.
- Nothing else running. Waiting on the clamp gate verdict.

## 2026-11-17T01:32Z NOTE: L1 precheck tool (00:47Z item) in progress
- Building tools/l1_precheck.py (static, pxr/usd-core, applies the goal with level1.apply_goal + measures with the live doab_eval grader, no Isaac).
  Sections: (A) goal clearance on exported colliders + film/volume points in bodies, (B) check value on goal, UNSAT distance/fit/group, (NEG) 2x-threshold negative goals.
- Found on the way: usd-core hides unregistered API schemas (OmniPhysics deformables) -> patched in the tool, else every deformable reads as a static mesh.
- First runs: ea83fcee 1.4-160 s/scene (twin_info build adds 3-7 min once per twin). Next: known cases (39fc, 898c, 019ff5d7, ea83), 30 VALID false-positive sample, then the non-valid table.
