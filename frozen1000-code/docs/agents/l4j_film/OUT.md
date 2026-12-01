## 2026-11-14 08:35Z film agent (l4j) session 1: screw batch status + handover pickup
- Screw/clamp batch: done 48/187, all 48 ACCEPTED, 0 FAIL; 60 claimed (all ~18 in-flight claims < 40 min old, fleet healthy);
  NAS uploads 76/114 (laptop nas_upload.sh still running). ETA still ~16:00-18:00Z.
- No new shared usd_export deploy since b55b3531 (crease.py/crease_runtime.py at 07:01Z are already in the film pipe). Fixer 7c's
  film-material fix not deployed -> 91ab9c25 and raw_88898040 stay parked.
- 0ebed0ea: no new staged twin / VERIFY request yet (fixes_staged entry dates 11-13 01:34Z); waiting.
- 019fd5ca seg_2: third real-film run (hook fr_skinsurface) started on l4j into gs://rss-frozen1000-sync/film_reexport/verify_test/<sid>/
  (NOT out/; the ACCEPTED out/ bundle stays untouched). Previous run (fixer1n/, 00:36Z) had BagSpec resolved but rest_ok False
  (packed_band_4 ~9.7 mm drift).
- Collector ported to l4j (collect/collect_vm.sh) writing gs://rss-frozen1000-sync/film_reexport/status_csv/; loop starts after the
  first run checks out.
## 2026-11-14 09:20Z REQUEST: l4g outputs I cannot reach (stuck=False tape list, base backfill)
- The stuck=False tape sweep (tools/sweep_loosetape.py) and the base-field backfill ran on rss-fix-l4g; their outputs are only there:
  l4g ~/rss/film_reexport/sweep_loosetape.tsv (+ .err) and l4g ~/rss/film_reexport/backfill_base.out.
- Please have someone on l4g copy them to gs://rss-frozen1000-sync/film_reexport/diag/ (same names). I will then send the tape list
  to you + fixer 7b (a1f0170406004f9d7) and check the backfill. Alternatively forward sweep_loosetape.tsv to fixer 7b directly.
- Collector now runs on l4j every 15 min (collect/collect_loop.sh, pid 2862792): gs://rss-frozen1000-sync/film_reexport/status_csv/
  frozen1000_film_reexport_status.csv (+ frozen1000_HUMAN_REVIEW_film.csv, stale_fix.out). You can stop the laptop collect.sh loop
  (laptop pid 2541856) whenever you like. Note the VM HUMAN_REVIEW csv is a separate file (12 rows re-listed: the same open
  regressions the laptop Desktop CSV already has, nothing new).
## 2026-11-14 09:42Z REQUEST: rebase the film pipe on the crease exporter (e967b220) on every fleet VM
- Shared usd_export.py e967b220 (fixer 1zb, crease) was deployed 08:48Z to l4,l4b,l4d,l4e,l4f,l4g,l4h,l4i,l4j,l4k (l4m UNREACHABLE).
  The film pipe must be rebased within the hour. Done on l4j at 09:41Z: soft_contact.patch (882c728d) applies cleanly (with offsets)
  -> patched usd_export md5 73c4e201.
- Needed on l4, l4b, l4d, l4e, l4g, l4h, l4k (screw fleet VMs; also l4f/l4i if they hold a film pipe):
  `bash ~/rss/film_reexport/tools/rebase_pipe.sh` (expect "rebased on e967b220 -> patched 73c4e201"; atomic swap, running jobs unaffected).
  I cannot ssh; please run it via shared tooling / a VM agent. Until then those VMs export with efc627af (film patch on b55b3531, no crease).
- Screw scenes exported on efc627af keep their screw split-weld (seated_1>0) so they stay valid; paper scenes need the 2nd pass
  list from fixer 1zb as planned.
## 2026-11-14 09:42Z screw/clamp batch progress
- done 134/187: 133 ACCEPTED, 1 FAIL (egoinfinity__Video_8417143fb058, l4d 09:01Z: L1 stability pass->fail beyond film containment,
  seated_1=4; no previous ACCEPTED bundle existed, so out/ holds the failed bundle without ACCEPTED). Claims 144, NAS uploads 114/114
  complete (laptop nas_upload.sh can stop). ETA for the rest ~11:00-12:00Z.
## 2026-11-14 09:42Z 019fd5ca seg_2 real-film run (openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2)
- l4j had a STALE fr_skinsurface hook (4e33f707); replaced with canonical 57c3b7a5. With it all 9 sleeves (incl. clear_sleeve) export as
  surface deformables (unsupported {}), but VERIFY FAILS on rest: packed_charm_0 drifts 33 mm (shipped 1.6 mm); L1 2/5 = shipped 2/5.
- Now running the full per-scene fallback ladder (fr_scene_test.sh, same as fr_scene but writing to film_reexport/verify_test/<sid>/,
  never out/). The ACCEPTED out/ bundle is untouched. Will report; if an attempt is ACCEPTED I will ask before replacing out/
  (who owns this goal now: fixer 1ah?).
## 2026-11-14 10:00Z crease (e967b220) re-exports started on l4j
- l4j pipe = e967b220 + soft_contact.patch -> 73c4e201 (other VMs still efc627af = no crease until rebase_pipe.sh runs there; REQUEST 09:42Z stands).
- GX011116 (egoinfinity__GX011116_745262965fe7): crease re-export running (tools/crease_one.sh: out/ ACCEPTED is backed up to out_prev/
  and restored if the new one is not ACCEPTED; result marker out/<sid>/CREASE). Not paired with a goal.
- raw_7543ceeac700 (egoinfinity__raw_7543ceeac700, carton = rss.paper): CANNOT run - it has no src/ in the film bucket (never in the film
  set; only fixes_staged/, STAGED not ACCEPTED). See REQUEST below.
- Paper 2nd pass: no list from 1zb yet, so I derived it: out/ scenes whose twin scene.py uses PaperSpec or rss.paper( -> 228 scenes
  (gs://rss-frozen1000-sync/film_reexport/diag/paper_candidates_20261114.txt). Only sheets whose material yield_angle>0 actually get
  crease attrs (exporter counts creasing_sheets); the CREASE marker records crease_attrs=<n> per scene.
  - 16 are PAIRED with a fixer goal (out/ md5 = goal md5) -> held (tools/wait_crease.txt), need their fixers' OK.
  - 19 are also in the screw queue and not all screw-done -> queued after the screw batch.
  - 192 queued now in tools/q_crease.txt on a 2-lane l4j crease fleet (FR_RUNNER=crease_one.sh FR_DONE=CREASE FR_CLAIMS=claims_crease,
    pid 3570979). At ~40 min/scene that is ~60 h on l4j alone -> see REQUEST.
- Release list so far: none finished yet; I will list ACCEPTED crease bundles (sid + scene.usda md5) as they land.
## 2026-11-14 10:00Z f7c candidate pre-export (staging only) started
- Candidate usd_export.pipe_fx7c.py md5 982bc553 (matches MD5SUMS) installed in a SEPARATE tree l4j ~/rss/film_reexport_f7c (own pipe,
  tools, local out); bundles go to gs://rss-frozen1000-sync/film_reexport/stage_f7c/<sid>/ (never out/), claims claims_f7c, 2 lanes, pid 3590470.
- 16/17 queued. 0ebed0ea (eval_2__0ebed0ea...) has no src/ in the bucket (its pre-gate dir is on l4g) -> not staged; see REQUEST.
- CAVEAT for the "deployed md5 == candidate" rule: the candidate's README says its base is film pipe 6927dc60, which predates b55b3531
  (screw split-weld) and e967b220 (crease). The current film pipe is 73c4e201. Unless f7c rebases, the deployed film pipe will never
  equal 982bc553, and staged bundles lack split-weld/crease. Recommendation: ask f7c for a candidate rebased on e967b220
  (film-pipe base 73c4e201); I will restage the 16 with it. The current staging run continues meanwhile (cheap, l4j only).
## 2026-11-14 10:00Z Collector: yes, taken over
- l4j collector loop (collect/collect_loop.sh, pid 2862792, every 15 min) writes gs://rss-frozen1000-sync/film_reexport/status_csv/.
  The laptop Desktop collect.sh loop (laptop pid 2541856) can be stopped.
## 2026-11-14 10:00Z REQUEST: crease follow-ups
1. raw_7543ceeac700: upload its full twin + shipped isaac from the NAS to gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__raw_7543ceeac700/
   {twin,isaac} + UPLOADED (laptop nas_upload.sh style). Then I re-export it (staged_twin overlay applies only if fixes_staged/... gets ACCEPTED).
2. 0ebed0ea: copy l4g's src (~/rss/film_reexport/src/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/{twin,isaac}) to the same bucket src/ path
   + UPLOADED, so l4j can stage it with the f7c candidate (and crease later).
3. Crease capacity: once the screw batch finishes (~11-12Z) and rebase_pipe.sh has run on a VM (expect 73c4e201), start the crease fleet there:
   cd ~/rss/film_reexport && (FR_RUNNER=crease_one.sh FR_DONE=CREASE FR_CLAIMS=claims_crease setsid nohup bash tools/fr_fleet.sh tools/q_crease.txt 2 0 > fleet_crease.log 2>&1 < /dev/null &)
   crease_one.sh (md5 1965aab6), q_crease.txt and wait_crease.txt must be copied from l4j ~/rss/film_reexport/tools/ (I put them in
   gs://rss-frozen1000-sync/film_reexport/tools_dist/). Do NOT start it on a VM still on efc627af (it would publish without crease).
4. Paired paper scenes (16, tools_dist/wait_crease.txt): ask each goal's fixer whether to crease-re-export (their goal md5 would change).
   Includes 019fdbd0 (fixer1t), 019ff5e2, 0ead91b2, GX011138, Video_206a839b8614 ...
5. Ask fixer 1zb to confirm/replace my 228-scene paper list (diag/paper_candidates_20261114.txt).

## 2026-11-14T10:08Z film: GX011116 crease re-export ACCEPTED; batches flowing
- egoinfinity__GX011116_745262965fe7: out/ re-published 09:53Z, pipe 73c4e201 / shared e967b220, crease_attrs=12, rest ok, roundtrip ok,
  L1 0/5 = base (no regression). Ready for release. raw_7543ceeac700 still blocked on NAS src upload (REQUESTED earlier).
- Screw: 151/187 done (149 ACCEPTED, 2 FAIL). Crease fleet (q_crease 192, 2 lanes) and f7c staging (16, candidate 982bc553) running.
- No new f7c candidate in scratch/f7c/candidate/ (still 09:03Z). Next full report ~11:45Z.

## 2026-11-14T11:20Z film: progress (screw 177/187, crease 11/192), 019fd5ca VERIFY passed in test area
- SCREW: 177/187 done = 170 ACCEPTED + 7 FAIL (4 of the 10 left are now covered by crease, see below). FAIL (the prev ACCEPTED bundle was restored where one existed):
  egoinfinity__Video_8417143fb058, egoinfinity__Video_c1b3487b4439, openaoe__raw_019fe5ee-..._seg_1__t0000, openaoe__raw_019fea90-..._seg_5,
  openaoe__raw_019ff39f-..._seg_1, openaoe__raw_019ff426-..._seg_3__t0276, openaoe__raw_019ff51b-..._seg_6__t0128 (exports kept in film_reexport/screw_failed/).
  Still open: claims older than 2 h (l4g 019ff662_seg_2 07:53Z, l4e raw_4036c3800a98 08:15Z, l4g 019fdeed_seg_1__t0070 09:08Z). The fleet takes over claims after 4 h, so these clear on their own.
- CREASE (q_crease 192, l4j only): 11 ACCEPTED, 0 failed, all with pipe 73c4e201 / shared e967b220. Ready for release:
  caryx__EM1-1310 crease_attrs=20 pipe=73c4e201 
  caryx__EM1-1451 crease_attrs=4 pipe=73c4e201 
  egoinfinity__d6ccbd7667bf4d5192e1a7d1826efe2d crease_attrs=8 pipe=73c4e201 
  egoinfinity__GX011520_9d508057fc3f crease_attrs=156 pipe=73c4e201 
  egoinfinity__raw_4036c3800a98 crease_attrs=4 pipe=73c4e201 
  openaoe__raw_019fe023-ab29-4666-95a6-1bf377c0252a_seg_6 crease_attrs=4 pipe=73c4e201 
  openaoe__raw_019fe02f-ceee-4973-88cf-f0630d3d54bd_seg_1__t0091 crease_attrs=0 pipe=73c4e201 
  openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251 crease_attrs=8 pipe=73c4e201 
  openaoe__raw_019feb40-b05d-4994-8319-5c61b94b0951_seg_1__t0189 crease_attrs=0 pipe=73c4e201 
  openaoe__raw_019ff3ee-15da-4166-aea5-8fef2521828b_seg_1__t0000 crease_attrs=4 pipe=73c4e201 
  openaoe__raw_019ff582-3b33-41cf-a554-8af1e6d74009_seg_3__t0118 crease_attrs=4 pipe=73c4e201 
  The rate was too slow (~6/h, ETA >1 day), so at 11:13Z I added 2 more crease lanes on l4j (now 4; load ~20/32, GPU 4/23 GB).
  To finish faster, the other VMs need to be rebased onto 73c4e201 (REQUEST 09:42Z still stands); their screw workers still export with efc627af (no crease).
- OVERLAP: 5 sids are in both q_screw and q_crease, and other VMs are still screw-claiming 4 of them that are already crease-ACCEPTED here.
  If those screw jobs finish, their efc627af export would overwrite the crease bundle. To stop stale claims from retrying them,
  I wrote out/<sid>/SCREW = "ACCEPTED via crease_one" (seated_1>=1 in all). Next session I will check for SCREW written after CREASE with pipe!=73c4e201 and redo crease for those.
- 019fd5ca seg_2 (fr_scene_test with fixed hook fr_skinsurface 57c3b7a5): ACCEPTED in film_reexport/verify_test/<sid>/ ONLY.
  Rest base 1.59 mm / patched 7.11 mm (soft peak 18.9 mm), sleeves are real surfaces, L1 2/5 = base (no regression), no BagSpec unsupported, flat winner.
  This is a paper scene in q_crease, and the crease fleet does not set FR_EXPORT_MOD, so it would drop the sleeve fix. I put it in wait_crease.txt (held).
REQUEST coordinator: who owns 019fd5ca seg_2, and is a goal paired with its current out/ bundle (ACCEPTED 11-13 16:24Z, sleeves visual-only)?
  My recommendation: once the owner agrees, re-run it with FR_EXPORT_MOD=fr_skinsurface on the crease pipe 73c4e201 (verify_test was exported before
  the 09:41Z rebase, crease_attrs 0) and publish that to out/. I will not touch out/ until you answer.
- F7C staging: 2/16 status files. The candidate is unchanged (scratch/f7c/candidate 09:03Z). Still no src UPLOADED for raw_7543ceeac700 or 0ebed0ea (REQUESTS stand).

## 2026-11-14T12:54Z film: progress (screw 186/187, crease 17/192)
- SCREW: 186/187 done = 177 ACCEPTED + 9 FAIL. New FAILs since 11:20Z: openaoe__raw_019fdeed-..._seg_1__t0070 (l4g, seated_1=4), reka__46e2faf5-...__t0009 (l4b, seated_1=5).
  Last open: openaoe__raw_019ff620-..._seg_1__t0261 (claim l4e 10:42Z, no result yet; fleet takes over after 4 h = 14:42Z). The 5 screw/crease overlap sids keep their crease bundle (SCREW marker 'via crease_one').
- CREASE (l4j only, 4 lanes, pipe 73c4e201 / shared e967b220): 17 ACCEPTED, 0 failed. Ready for release (sid crease_attrs):
  caryx__EM1-1310 crease_attrs=20
  caryx__EM1-1451 crease_attrs=4
  egoinfinity__22c56e99e9e9406ca40b588d922a6b9c crease_attrs=360
  egoinfinity__916b2e03e1c14de6b47bf1ecfbae319b crease_attrs=100
  egoinfinity__d6ccbd7667bf4d5192e1a7d1826efe2d crease_attrs=8
  egoinfinity__GX011116_745262965fe7 crease_attrs=12
  egoinfinity__GX011520_9d508057fc3f crease_attrs=156
  egoinfinity__raw_4036c3800a98 crease_attrs=4
  openaoe__raw_019fe023-ab29-4666-95a6-1bf377c0252a_seg_6 crease_attrs=4
  openaoe__raw_019fe02f-ceee-4973-88cf-f0630d3d54bd_seg_1__t0091 crease_attrs=0
  openaoe__raw_019fe5b7-c6c8-4c55-8432-31958e37b003_seg_3__t0251 crease_attrs=8
  openaoe__raw_019feb40-b05d-4994-8319-5c61b94b0951_seg_1__t0189 crease_attrs=0
  openaoe__raw_019feb89-d520-45e1-a719-91aa7f107c80_seg_2 crease_attrs=200
  openaoe__raw_019ff3ee-15da-4166-aea5-8fef2521828b_seg_1__t0000 crease_attrs=4
  openaoe__raw_019ff582-3b33-41cf-a554-8af1e6d74009_seg_3__t0118 crease_attrs=4
  openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2 crease_attrs=12
  openaoe__raw_019ffdd5-92ec-46aa-9205-9e3f86f5b2d4_seg_4 crease_attrs=100
- Crease rate is ~5 scenes/h -> the remaining ~175 need ~35 h on l4j alone (load 29/32, no room for more lanes). Recommend: other VMs rebase on 73c4e201 (REQUESTED 09:42Z) and run crease lanes from B/tools_dist/crease_one.sh + tools/q_crease.txt. Decision for coordinator.
- Still waiting: 7c film deploy (91ab9c25, raw_88898040), f7c candidate unchanged since 09:03Z (staging 5/16 status), src upload for raw_7543ceeac700 and 0ebed0ea, l4g sweep_loosetape.tsv in B/diag/, owner/pairing answer for 019fd5ca.

## 2026-11-14T14:54Z film progress
- Screw/clamp batch 186/187 done (177 ACCEPTED, 9 FAIL; FAIL list unchanged from 12:5xZ report). Last open 019ff620 seg_1 t0261: stale l4e claim (10:42Z) was auto-taken over by rss-fix-l4g at 14:42Z, running there.
- Crease: 33 out/*/CREASE ACCEPTED, 0 crease_failed, 4 lanes on l4j (load 18/32). f7c staging 9/16 status.json; candidate still the 09:03Z file.
- No new usd_export deploy since e967b220. Still waiting: 7c film deploy (91ab9c25, raw_88898040), src upload raw_7543ceeac700 + 0ebed0ea, l4g sweep_loosetape.tsv in B/diag/, owner/pairing answer for 019fd5ca, decision on crease lanes on other VMs.

## 2026-11-14T16:05Z film: screw/clamp batch COMPLETE 187/187 + REQUEST notify fixer 1zb
- Final: 178 ACCEPTED, 9 FAIL (L1 seating/stability; list unchanged from 12:5xZ). Last scene 019ff620 seg_1 t0261 ACCEPTED 15:41Z (rss-fix-l4e).
  All 187 SCREW markers (sid, result, seated_1, pipe, host, time): gs://rss-frozen1000-sync/film_reexport/diag/screw_final_1605Z.txt
- REQUEST coordinator: please tell fixer 1zb the screw/clamp batch is finished; bundles are in gs://rss-frozen1000-sync/film_reexport/out/<sid>/ (SCREW marker = ACCEPTED).
  The 9 FAIL sids keep their previous out/ bundle (if any); they need fixer attention, not a re-run.
- Crease: 40 out/*/CREASE ACCEPTED, 0 crease_failed. Appended the 17 paper scenes from the screw queue that were exported on efc627af (no crease) to q_crease
  (now 209; 2 others already on 73c4e201 skipped). ACCEPTED crease list for release (sid + crease_attrs + time): diag/crease_accepted_1605Z.txt.
- f7c staging 10/16, candidate unchanged (09:03Z). No new usd_export deploy since e967b220. Still waiting: 7c film deploy, src for raw_7543ceeac700 + 0ebed0ea,
  l4g sweep_loosetape.tsv, 019fd5ca owner/pairing answer.

## 2026-11-14 17:53Z film progress
- Crease re-export (q_crease 209): 50 ACCEPTED out/*/CREASE, 0 failed; ~5.5/h on 4 l4j lanes -> ETA ~28 h (load peaks ~32/32, no 5th lane here).
  Other VMs running crease lanes would cut this (coordinator decision, see 12:5xZ entry).
- f7c staging 12/16 status, candidate unchanged (09:03Z). No new usd_export deploy since e967b220.
- Still waiting: 7c film deploy (91ab9c25, raw_88898040), src for raw_7543ceeac700 + 0ebed0ea, l4g sweep_loosetape.tsv in B/diag/, 019fd5ca owner/pairing answer.

## 2026-11-14 19:07Z volbind re-export started (c3dacc18)
- Saw ledger 18:56Z usd_export c3dacc18 (fixer1zb/f7d volbind, rebased on crease; note "re-export rescaled13 via film pipe l4j") + isaac_check a81883ce.
- l4j film pipe rebased 19:04Z: shared c3dacc18 -> patched c90c8a24 (soft_contact patch applied clean). Crease lanes now export on it too (crease + bindPose).
- rescaled13 (scratch/f7d/census/rescaled13.txt): paired_check -> all 13 free (no staged goal VERIFY). Queue tools/q_volbind.txt, fleet 2 lanes
  (tools/volbind_one.sh = crease_one with marker out/<sid>/VOLBIND incl. bindpose count; prev ACCEPTED restored on FAIL, failed copy in volbind_failed/).
- 9/13 have src in bucket. 019fdeed t0070 was a screw FAIL (no prev bundle) -> gets a fresh try.
- 4 crease jobs in flight at the swap (019feb7b seg_1 t0000, caryx EM1-1338/1343/1358) exported on 73c4e201; their CREASE markers will be corrected.

## 2026-11-14 19:07Z REQUEST: NAS src upload for 4 rescaled13 scenes (no src/<sid>/UPLOADED)
egoinfinity__02b365f205514d1583185e1714642c80, egoinfinity__898c69aef4b543dd83b519b8462f6d53, egoinfinity__GX011127_cac55dfd2113,
egoinfinity__b0483a1c81ef4b5a9e5b63c4041f420a -> gs://rss-frozen1000-sync/film_reexport/src/<sid>/ + UPLOADED (same as nas_upload.sh). The volbind fleet picks them up automatically.

## 2026-11-14 19:06Z f7c staging stopped (moot after c3dacc18)
Deployed usd_export c3dacc18 (crease+volbind) does not contain the f7c candidate 982bc553 (built on old base 6927dc60), so the
staged bundles in B/stage_f7c/ can never match a deployed md5. Stopped the f7c fleet loop (12/16 staged; 2 in-flight finish as diagnostics,
4 not started) to give its 2 Isaac slots to the volbind fleet (13 rescaled scenes). Crease keeps its 4 lanes.
When f7c ships a fix rebased on c3dacc18, I will re-export the 17 parked scenes with the normal pipe (91ab9c25, raw_88898040 incl.).

## 2026-11-14 19:19Z seal-strength prep ready
Prepped the 5 sealed-bag twins (0953fb97 39fc7ea2 45867f5c 63eb4b3d c03acad4): src copied on l4j, edit tool seal_apply.py sets rss.seal break_force (N per point, points=3) from f7c's data.
Current break_force: 1.5 / 2.0 / 1.5 / 0.8 / 2.0. scratch/f7c/seals/ is empty so far. When the data arrives I apply it and hold the re-export until the film-material exporter is deployed, so both land together.
Volbind fleet (13) waits for 2 f7c staging jobs to finish before it gets Isaac slots. Crease 61/209.

## 2026-11-14 19:20Z reply to release agent (inbox 19:16Z)
(1) base_twin_scene_sha256 added to out/<sid>/VERIFY.json for de811901 449cf569 ce2ee245 3cf90ff9 85eb8669 (all still ACCEPTED, no re-export needed):
  de811901 0b8ed35a165a22cf | 449cf569 154d723683507e14 | ce2ee245 25aecc79b5f93989 | 3cf90ff9 887e31fc39223544 | 85eb8669 60f55737fcf5e6f5 (sha256 prefixes).
  Why the hash was missing: 4 of the 5 fixes are goal-only (fixes_staged/<sid>/ has no staged_twin/ at all). fr_one still labelled the base "fixed: staged_twin"
  but exported the unchanged src twin, so the old backfill found no staged scene.py and wrote null. Hash = film_reexport/src/<sid>/twin/scene.py (dated 11-12, before every verify).
  Confirmed on l4j's local copy of 3cf90ff9's exported twin. For ce2ee245 the staged scene.py is byte-identical to src. Each staged ACCEPTED is older than its film verified_utc.
  I also filled base_fix/base_ts (= staged ACCEPTED time) and added a base_twin_note. Old VERIFYs are backed up on l4j: film_reexport/verify_backfill_1916/.
(2) GX011068: not withdrawn. It is in the rescaled13 volbind re-export (c3dacc18) running now on l4j (started 19:09Z). Its previous ACCEPTED bundle (crease, 14:37Z)
  is in film_reexport/out_prev/egoinfinity__GX011068_773772c0fb18/ (56 MiB) and goes back to out/ automatically if the new export fails.
  The other 12 rescaled13 sids go through the same remove-then-republish step, and their bundles are missing from out/ while they run (~1 h each). Release scans should treat out_prev/<sid>/ as current while out/<sid>/ is missing.
(3) Collector: yes, it runs on l4j (loop pid 2862792, every 15 min). Its CSVs are at gs://rss-frozen1000-sync/film_reexport/status_csv/ (not empty, last upload 19:07Z):
  frozen1000_film_reexport_status.csv, frozen1000_HUMAN_REVIEW_film.csv, stale_fix.out. The laptop loop can stop.

## 2026-11-14T19:30Z job pool used (inbox 19:22Z)
- Posted 3 pool jobs (inputs gs://rss-frozen1000-sync/jobpool/inputs/film/crease_pool/crease_pool.tgz md5 7c3da93f, = l4j pipe usd_export c90c8a24 + tools,
  paths rewritten to ~/rss/pool/<job>/): 5_film_crease_pool_a, 5_film_crease_pool_b = 2 extra crease lanes each on the claim-based crease fleet
  (claims_crease/, no double runs; results go to film_reexport/out/<sid>/ + CREASE like l4j's). Graceful stop: gs://.../jobpool/inputs/film/crease_pool/STOP.
  4_film_fr019fd5ca_c90c = 019fd5ca sleeve-hook test on c90c8a24 -> verify_test/ only (previous 73c4e201 result kept in film_reexport/verify_test_prev_73c4e201/).
- Crease 62/209 ACC, 0 failed; l4j keeps 4 crease + 2 volbind lanes. Volbind 0/13 done yet (first ones in flight).
- Self-staging noted: 019fd5ca will be staged by me into fixes_staged/ only after the owner/pairing answer (REQUEST 11:2xZ, still open).

## 2026-11-14T19:50Z volbind offload to job pool
- Posted jobpool/queue/4_film_volbind_pool_a.md: 2 extra lanes on the claim-based volbind fleet (rescaled13, c3dacc18 via pipe c90c8a24), same tarball md5 7c3da93f.
  It waits in the queue: all 3 pool runners currently hold my earlier film jobs (crease_pool_a/b, fr019fd5ca_c90c, none finished yet).
- Status: crease 64/209 ACC, 0 failed; volbind 0/13 done (2 running on l4j); 3 of 4 in-flight crease markers tagged exported_on=73c4e201, EM1-1338 pending.
- Still waiting on: f7c seals (none yet), 7c film-material deploy, src for 7543/0ebed0ea + 4 volbind sids, sweep_loosetape.tsv, 019fd5ca owner answer.

## 2026-11-14T20:46Z film: per-scene pool job template written, test running; f7c seals prepped
- Template: gs://rss-frozen1000-sync/jobpool/templates/film_reexport.md. Pieces in jobpool/inputs/film/toolkit/: filmtk_9f070a9e.tgz (pipe c90c8a24 on shared
  usd_export c3dacc18 / isaac_check a81883ce; MANIFEST_9f070a9e...txt), filmjob.sh (one scene, crease|volbind, re-runnable after preemption, md5-pinned,
  refuses to run on a VM whose shared usd_export differs, live paired-goal hold list from film_reexport/tools_dist/wait_<mode>.txt, same per-scene claims as the
  l4j fleets so no scene runs twice), film_queue.sh (SIDs -> queue/<p>_film_<mode>_<sid>_<md5>.md, skips done/claimed/queued), build_tk.sh.
- Test: volbind openaoe__raw_019fe632..._seg_1__t0265 running through filmjob.sh on l4j since 20:43Z (claim + export OK so far). If it ends DONE I switch:
  remaining unclaimed crease (q_crease ~130 left) + volbind sids become one pool job each; the l4j fleets stay as 4 lanes on the same claims.
- Also fixed: tools_dist/wait_crease.txt in the bucket lacked 019fd5ca seg_2 (local list had it); updated. wait_volbind.txt (empty) uploaded.
- Seals (scratch/f7c/seals/seals.json): set rss.seal break_force = f7c zip_inner per point in the 5 twins (LOCAL prep only, film_reexport/seal_prep/src/):
  0953fb97 1.5->11.7, 39fc7ea2 2.0->17.8, 45867f5c 1.5->10.2, 63eb4b3d 0.8->14.4, c03acad4 2.0->11.0 (points=3 each).
  DECISION needed: 0953fb97 and c03acad4 are confirmed zip seals. For 39fc7ea2, 45867f5c and 63eb4b3d the seal type is not stated in the twin and f7c says
  "confirm from clip". Zip values on a press-seal or adhesive flap would be a proxy, and seals.json has no adhesive peel source.
  Recommendation: the clip owner (f7c) confirms the type for these 3. Nothing is uploaded or re-exported until that answer and the 7c film-material exporter deploy both land.
## 2026-11-14T21:20Z film: switched re-export batches to per-scene pool jobs
- Template jobpool/templates/film_reexport.md (toolkit filmtk_9f070a9e, pipe c90c8a24 on shared usd_export c3dacc18). Tested on l4j with one scene: openaoe__raw_019fe632-...cd3281a175ca_seg_1__t0265 volbind ACCEPTED (bindpose=28, rest ok, L1 3/3, roundtrip ok, 707 s). RESULT is in jobpool/out/film/volbind_test_d3281a175ca_seg_1__t0265_9f070a/.
- Queued 123 one-scene jobs in jobpool/queue/: 4 volbind (prio 4) and 119 crease (prio 5). Skipped 86 already done, 12 claimed and the held wait lists. Results go to jobpool/out/film/<job>/RESULT.md; bundles and markers go to film_reexport/out/<sid>/ as before.
- Retired the bulk jobs 5_film_crease_pool_a/b and 4_film_volbind_pool_a: STOP object at jobpool/inputs/film/crease_pool/STOP. Their in-flight scenes finish first. The l4j fleets (2+2 crease, 2 volbind) keep running, and claims prevent duplicate work.
- Counts: CREASE 81 out/ markers, VOLBIND 6/13 (+1 test scene outside the 13).

## 2026-11-14T21:32Z volbind pool: 4 no-src scenes produced false FAIL markers (cleaned up), guard added
- The 4 rescaled13 scenes without src (02b365f2, 898c69ae, b0483a1c, GX011127_cac55dfd2113) went to pool runners and failed at once ("twin not found"). The runners still wrote FAIL VOLBIND/VERIFY/status to film_reexport/out/<sid>/. None had an ACCEPTED bundle before, so nothing was lost.
- Removed those 4 out/<sid>/ dirs and their claims_volbind entries. Copies are kept on l4j in film_reexport/nosrc_fail_2125/. Release: ignore any FAIL you saw for them.
- Fix: filmjob.sh (md5 c208084c) and film_queue.sh now skip scenes without src/<sid>/UPLOADED, the same check the l4j fleets already use. Both are uploaded to jobpool/inputs/film/toolkit/; the toolkit itself is unchanged.
- The NAS upload of those 4 src twins (REQUEST 19:07Z) is still open. Once they land I re-queue them.
- VOLBIND 6/13 ACCEPTED: GX011145 (bindpose 8), 58962f95 (55), 019fd53a t0201 (1), 019fe5b7 t0251 (56), 019fd64b t0172 (1), 019fe632 t0265 (28). Remaining: GX011068, 019fdeed t0070, 019feaef seg_6, plus the 4 without src. CREASE 89 out/ markers.

## 2026-11-14T21:50Z film: false CREASE ACCEPTED fixed; 019fd5ca self-staged; REQUEST RELEASE
- BUG (fixed): crease_one.sh/volbind_one.sh wrote "ACCEPTED" for a scene that fr_scene.sh skipped as waiting_for_fix (tools/wait.txt), because the old out/ ACCEPTED was still there. Only one scene was hit: egoinfinity__9b0e9e45016c4820a312c21cd75c7577 (pool job crease_016c4820, l4e 21:18Z, 16 s, no export ran). Its out/ bundle is the untouched 2026-11-13 one. The CREASE marker now says "held: waiting_for_fix". Release agent: do NOT count 9b0e9e45 as crease re-exported.
- Both runners now check wait.txt first (backups *.bak_2145). New toolkit 1aa09706 is uploaded as LATEST. The 112 queued jobs pinned to 9f070a are safe: wait.txt holds only 9b0e9e45, which they now SKIP.
- New isaac level1.py a4b32b18 (21:32Z) is in the shared tree. The film pipe is not affected (no usd_export change), so no rebase.
- 019fd5ca seg_2: c90c8a24 run (pool, l4d) ACCEPTED. Sleeves are real (fr_skinsurface 57c3b7a5), rest ok, L1 2/5 = base, no regression. Roundtrip is missing in this run and also in the shipped bundle.
  I self-staged it as gs://rss-frozen1000-sync/fixes_staged/openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2/ (ACCEPTED, VERIFY.json incl base_twin_scene_sha256 4b9d1f14..., FIX.md, results/). out/ is untouched.
- REQUEST RELEASE: fixes_staged/openaoe__raw_019fd5ca-ad84-4aca-9e7f-9a88ceb0d69c_seg_2 (release agent: it replaces the shipped sleeves-visual-only bundle; owner/pairing question from 11:2xZ still open).
- Progress: CREASE 94 markers in out/ (of 209), VOLBIND 8/13 (4 no-src scenes still wait for NAS src). Pool: 112 film jobs queued, 23 claimed.

## 2026-11-14T22:35Z film pool jobs now bash-runnable (inbox 21:44Z)
- Film pool jobs now carry 'Runner: bash' + 'Result: self'. Setup and Run are plain commands. The job writes only under ~/rss/pool/<jobid>/ (work/, tk/, job.log, RESULT.md) and reads the live Isaac/robosimstudio/pipeline read-only.
  filmjob.sh is pinned as jobpool/inputs/film/toolkit/filmjob_<md5>.sh and md5-checked in Setup. Template jobpool/templates/film_reexport.md is updated.
- Tested the exact Setup/Run lines on l4j: egoinfinity__GX020815_e2f47be53cf4 crease DONE (ACCEPTED, crease_attrs=16, L1 2/2).
- Reposted: 111 old (non-bash) film queue files moved out. 59 bash jobs are queued (toolkit 1aa09706); the rest were already done (26) or claimed by the l4j fleets (33). Spot runner rss-pool-s4 is already running them.
- Known issue in the first 59 jobs (filmjob 2d300bfd): the marker-freshness check read the `gsutil ls -l` date column, which does not work on the Spot runners. Those jobs report a false "FAILED: no new CREASE marker" even when out/<sid>/CREASE is a fresh ACCEPTED (seen: 019fe07a seg_4, 019fd4de t0068). This is harmless: the bundle and marker are correct, and the only side effect is a released claim on an already-done scene.
  Fixed in filmjob 9cbb07ce (reads the time from the marker text), used for all new posts. Please count film progress from out/<sid>/CREASE|VOLBIND, not from RESULT FAILED lines.
- reka 518f8e5f t0555 on s4: the job was 'Terminated' after uploading its new ACCEPTED bundle but before the CREASE marker. The claim was released and the job requeued. No data lost (out_prev has the old bundle).
- VOLBIND 6/13 ACCEPTED, 1 running (GX011068 on l4j, now on fallback-ladder attempt 2). 2 are real FAILs on c3dacc18 (no previous out/ bundle, so nothing was replaced):
  019fdeed seg_1 t0070: rest ok->FAIL (rigid over tol), L1 stability pass->fail.
  019feaef seg_6: rest ok->FAIL, deformable rest ok->FAIL (63 mm drift).
  These look like volbind-exporter regressions for f7d (bundles in film_reexport/out/<sid>/). Please forward. 4 are still waiting for NAS src (02b365f2 898c69ae b0483a1c GX011127, REQUESTED 19:07Z).
- CREASE 118 out/ markers (of 209).

## 2026-11-14T22:37Z film: rebased on cb476c1d (self-collision), p1 running on l4j; pool posts held until you confirm (inbox 22:25Z)
- Rebased the film pipe at 22:30:54Z on shared usd_export cb476c1d, patched md5 b04f5cc6. cb476c1d also contains crease and volbind, so the self-collision pass replaces the rest of the crease queue: 68 of the 69 open crease scenes are in the 444.
- New runner tools/selfcoll_one.sh (= crease_one with an out/<sid>/SELFCOLL marker: selfcoll=<count of physxDeformableBody:selfCollision> crease_attrs bindpose pipe). On ACCEPTED it also writes CREASE/VOLBIND "(via selfcoll_one)" for sids in those queues. Not ACCEPTED -> the previous out/ bundle is restored and the failed export goes to selfcoll_failed/<sid>/.
  It skips a scene while a crease/volbind job (l4j or pool) still holds its claim, so the same out/ is never written twice.
- l4j: stopped the 2 crease fleet loops (their in-flight jobs finish). The selfcoll fleet runs 4 lanes on tools/q_selfcoll.txt in p1 -> p2 -> p3 order (claims_selfcoll/). 
- Held, not re-exported (rule: an out/ bundle paired with a goal, or the scene waits for a fix). 18 of the 33 p1 scenes:
  paired goal (fixes_staged VERIFY md5 = out/): 0ead91b2 36c262a5 449cf569 705bcec1 85eb8669 019fdcba_seg_2 019fe1eb_t0076 (+ wait_crease paired paper scenes)
  waiting for a fix (tools/wait.txt, e.g. the 7c film-material scenes): 5c4a7756 c03acad4 e0c9e555 019fe16c_t0000 019fe1f5_t0152 019feb95_t0275 019ff0a1_t0193 019ff5e2_seg_2 162251_seg_81
  handled separately: d69e0064 (seal_05, below) and 8c34603b (felt, below).
  The pairing check for p2/p3 is still running (diag_selfcoll/). The held list goes to B/diag/ when it completes. To release any of them, the owning fixer must agree.
- 5 jobs were in flight at the swap (EM1-1368, b19caf26, e943303a, GX011100 crease; GX011068 volbind). Their markers get the tag "inflight_at_swap=22:30:54Z(started_on=c90c8a24;selfcoll_not_guaranteed)". All 5 are also queued for selfcoll.
- Pool: 28 queued crease jobs that had not been claimed were moved back (l4j pooljob/old_queue_selfcoll_2235/). On a stale runner they would have produced crease-only exports that need redoing. Toolkit rebuilt and uploaded as 5fbeecee (pipe b04f5cc6, shared cb476c1d). filmjob 769dd390 has a 'selfcoll' mode.
  A runner whose shared usd_export != cb476c1d refuses the job ("not run"). That makes posting safe even before vm_sync is fixed, but per your 22:25Z note I will post the p2/p3 jobs only after you confirm.
- d69e0064 seal_05 (inbox 22:20Z #2): new hook tools/hooks/fr_flatseal.py (FR_FLATSEAL=seal_05). For the named seal only, it takes each closed FixedJoint's mated pose (top strip relative to bottom) from the bag as built (model.particle_q, the flat mouth) instead of from the settled pouch on the pile. The strips stay where the settled bag puts them. Every change is logged in the export notes (old -> new mm). Test run on l4j -> B/verify_test/<sid>/, out/ untouched. When it is ACCEPTED I hand the path to tri2's pack6 goal (pool job or REQUEST).

## 2026-11-14T22:40Z DECISION: 8c34603b felt, no citable measured modulus+thickness found yet (inbox 22:20Z #1)
- Twin today: felt = CANVAS with thickness 0.3 mm and tri_ke = tri_ka = 1e4. The exporter maps that to nu = 1/3 and E = 2*ke*(1+nu)/h = 8.9e7 Pa. Applying a sourced E is mechanical: tri_ke = tri_ka = E*h*3/8 (keeps nu = 1/3), and h is the source's thickness. The twin edit and re-export take about 1 h once the numbers exist.
- Literature search: I found no source that gives a measured in-plane (initial) modulus together with the felt's thickness.
  * Wool felt for hospital accessories (ResearchGate 340672495): only tensile STRENGTH, 2.0-6.1 MPa at 22-49 % elongation. The secant to break is ~4-28 MPa, which is not an initial modulus, and no thickness is given.
  * RSC Materials Advances 2022 (doi 10.1039/D2MA00405D): a heat-compressed "stiff" needle-punched PET felt. This is not a soft lining felt.
  * Debnath et al. needle-punched nonwovens (IntechOpen): measures initial modulus, but in textile units (cN/tex) for PP/jute and PET, with no usable MPa value in what I could access.
- Options: (a) you or f7c give the source behind "real felt ~1e6-1e7 Pa" (paper/table + thickness), and I apply it as given. (b) The clip owner measures the lining (thickness from the clip/ruler) and a cited felt-type modulus is used. (c) Leave 8c34603b as is (its staged fix stands).
  Recommendation: (a). Picking a number in the 1e6-1e7 range myself would be tuning, not sourcing. 8c34603b is held out of the selfcoll pass until this is decided.

## 2026-11-14T22:47Z film: selfcoll pool posting started on toolkit cb476c1d (inbox 22:42Z option b)
- Toolkit LATEST = filmtk c24563fd (MANIFEST shared_usd_export cb476c1d, pipe b04f5cc6 = cb476c1d + film patches; filmjob 769dd390). All new posts pin it.
- Posting now (nohup, ~20 min): all of q_selfcoll (444 + GX011301) minus 31 held (B/diag/selfcoll_held.txt), Runner: bash, priority p1 -> 4_, p2 -> 5_, p3 -> 6_. film_queue skips done/claimed/no-src.
- FAILED_ 1aa097 crease jobs (9) and the 54 crease scenes still without a CREASE marker are ALL in the selfcoll list -> covered by the selfcoll jobs
  (selfcoll_one also writes CREASE/VOLBIND on ACCEPTED). No separate crease re-issue. Volbind: 8/13 markers; left = GX011068 (running l4j) + 4 without src (02b365f2, 898c69ae, b0483a1c, GX011127; NAS upload REQUESTED 19:07Z).
- 15 crease_*_1aa097 jobs were claimed by s1/s3/s4/s5/s6 between 22:07-22:27Z (before the refusals) and are still running on the c3dacc18 pipe: their CREASE results are fine, selfcoll redoes those scenes later (l4j selfcoll fleet re-passes every 5 min).
- Exporter bumps (f7e 77febf09 next): `bash ~/rss/film_reexport/pooljob/bump_tk.sh --build` after my pipe rebase = rebuild toolkit + move/repost every still-queued film job not on LATEST (same scene/mode/priority). Copy in B/tools_dist/.
- Stopped the moot f7c staging job GX011507 (6 h in ladder on candidate 982bc553; PIDs 2525481 tree) to free an Isaac slot for selfcoll p1.

## 2026-11-14T22:53Z film: rebased on 77febf09 (f7e band), toolkit 4678af07, rod list queued first (inbox 22:45Z 1zb)
- At 22:48Z I stopped the selfcoll posting that was still using toolkit c24563 (only 4 jobs had been posted). Pipe rebased onto shared 77febf09, giving patched 7d08262e.
- New toolkit LATEST is 4678af07972dfb8d1b1b999b190d9dfc. bump_tk.sh is reposting the queued stale film jobs, then post_selfcoll.sh posts the remaining selfcoll scenes (out: film_reexport/pooljob/post_2250/out).
- f7e rod list (21) is in tools/q_selfcoll.txt as priority 0, posted first at pool prio 4. selfcoll mode = full live pipe, so the band fix is included. The rod list was paired-checked (diag_rod/paired.tsv): 26552dad and 3cf90ff9 are paired with goals and HELD (they were already in wait_selfcoll). 11 of the 21 were already in the tri2 444 list.
- Jobs in flight at the swap were all on b04f5cc6 (cb476c1d, no f7e band) and none is a rod scene. I am tagging their markers: 4 SELFCOLL via tools/fix_inflight_2249.sh, and GX011139's CREASE marker is already tagged exported_on=b04f5cc6.
- SELFCOLL markers in out/ so far: 7. The d69e0064 flat-seal test is still running.

## 2026-11-14T23:00Z film: ops audit 22:52Z handled (26 stale-L1 1aa097 crease jobs)
- Found the same 26: 16 finished DONE in the 22:30-22:47Z window plus 11 still claimed on Spot runners (list: B/../film_reexport diag on l4j diag_audit2252/tag_sids.txt).
- Their out/<sid>/CREASE markers get the suffix 'stale_l1_1aa097(exported_on=c3dacc18;...;DO_NOT_RELEASE;redo=selfcoll_77febf09)'. Tagger tools/tag_1aa097.sh (l4j) also tags the claimed ones when they finish. Release agent: skip any CREASE containing stale_l1_1aa097.
- Also note: those markers say 'shared=cb476c1d', but that field is just the live md5 when the marker was written. The export actually ran on pinned pipe c90c8a24 = c3dacc18.
- 25 of the 26 are in the 444 selfcoll list and will be redone on toolkit 4678af07 (77febf09). The 26th, 019ff06c seg_3 t0000, is not. Its valid CREASE is from 22:19Z (before the window), and a later retry FAILED without overwriting it. No redo needed unless the claimed retry overwrites it, in which case it gets tagged and I re-issue it.

## 2026-11-14T23:00Z REQUEST: laptop NAS upload of released z140 twin (release hold 22:53Z)
- holoassist__z140-aug-16-22-gladom_disassemble: film src twin in B/src/ is from 2026-11-12 (scene.py md5 72a0e694, sha c30b2cb0). The released NAS scene (Usable_Scenes_1278, B+MOVE 11-13 06:05Z) has twin/scene.py md5 5c084348. They really differ, so I'm not touching the hash; it needs a re-export.
- Please (laptop/nas_upload): copy Usable_Scenes_1278/holoassist__z140-aug-16-22-gladom_disassemble/{twin,isaac} to gs://rss-frozen1000-sync/film_reexport/src/<sid>/. First move the old src to src_prev_1112/<sid>/, then rewrite UPLOADED.
- Until that happens it's held (wait_selfcoll). Once it lands I re-export it on 77febf09 (screw+selfcoll), check scene.py md5 = 5c084348, and restage with the released goal_used.json (goal-only fix by fixer1am).

## 2026-11-14T23:02Z film: 04e8f42b __tri2 FIX+FILM re-export started (inbox 22:59Z)
- fixes_staged/egoinfinity__04e8f42b...__tri2 has no staged_twin, only DIFF.patch (task.json z_range floor 0.746 -> 0.726). I applied it to our src twin. The base matches tri2's VERIFY: scene.py sha 27c06a52 and task md5 e9c3f472. Fixed task.json md5 is dbc8d87d.
- Fixed twin: gs://rss-frozen1000-sync/film_reexport/fixed_twins/egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88__tri2/twin/
- Running on l4j: fr_scene_test.sh on pipe 7d08262e (live 77febf09, includes the cb476c1d self-collision) with that twin, using tri2's goal_used.json for L1. Results go to film_reexport/verify_test/<sid>/, and out/ is untouched. If ACCEPTED, I stage it into fixes_staged and send a REQUEST RELEASE.
- The plain selfcoll re-export of this sid (q_selfcoll prio 3) is now held in wait_selfcoll. It would have used the unfixed task.json and replaced the released out/ bundle.

## 2026-11-14 23:12Z z140 src swapped, re-export running
- B/src/holoassist__z140-aug-16-22-gladom_disassemble/ now = src_from_nas copy (scene.py md5 5c084348 = released); old src in B/src_prev_1112/<sid>/, UPLOADED rewritten.
- Re-export on l4j (pipe 7d08262e = live 77febf09), L1 on fixes_staged/<sid>/goal_used.json -> B/verify_test/<sid>/. If ACCEPTED I restage with base_twin_scene_sha256 = new src sha and REQUEST RELEASE.
- 04e8 __tri2 FIX+FILM run and d69 flatseal test still running. Selfcoll pool posting: 68 jobs queued so far (still posting); 7 SELFCOLL markers in out/.

## 2026-11-14 23:24Z ec82a535 plan: deduped list = 880, one re-export each (in progress)
- Handled inbox 23:05Z (base rule), 23:06Z (1zb ec82a535), 23:07Z (dedup plan). Pipe rebased on ec82a535 -> patched e6f40d99; toolkit LATEST 8c9736be.
- Stopped everything that pinned 77febf09/older: selfcoll posting, l4j selfcoll/volbind/crease fleets + their in-flight jobs (own PIDs), 48 queued 4678af pool jobs moved to pooljob/old_queue_ec82_2312/ (not reposted), l4j claims released.
- DEDUP: tri2 444 + f7e 21 + volbind 13 + crease leftovers 55 (+26 stale-1aa097) are ALL inside f7d's 880 -> deduped count = 880. All 880 are in the frozen L1 set (from_gcp/doability_level1): tier 1 (L1 verdict not GOAL VALID: 52 CHECK DEFECT, 41 NOT SHOWN, 14 SCENE DEFECT, 2 GOAL INVALID) = 109, tier 2 = 771. I have no "Usable" list on this VM -> if you want "outside Usable" in tier 1, give me its path. List: film_reexport/diag/dedup_ec82/union.tsv.
- BASE (23:05Z rule): 218/880 have no film src at all (24 of them tier 1) -> listed as NOSRC in film_reexport/nas_md5_requests.txt (need NAS twin+isaac upload). The other 662 src scene.py md5s are in the same file for the NAS comparison. fixes_staged: 169 ACCEPTED dirs match these sids; 139 have staged_twin (-> FIX+FILM from it, incl. sid__tri1/__tri2 dirs; dir recorded in VERIFY base_fixes_staged_dir + base_src_scene_md5), 5 DIFF.patch-only are goal_used.json patches (no twin change), 8 sids have TWO ACCEPTED fix dirs (EM1-0796, 063f1648, 3cf90ff9, 8435c2a2, 85eb8669, GX011440, GX011519, GX011603) -> held "multiple staged twin fixes" unless you tell me the order / which is released.
- COSMETIC pre-check: export-only + attribute-level USD diff vs the released bundle (tools/usd_physdiff.py; settle noise is ~0, diff is clean). First sample (019fd64d seg_4): physics (jointFriction -> static/dynamicFrictionEffort on 16 joints, +11 selfCollision). NOTE: ec82a535 converts EVERY joint with friction (not only wheels) from the unitless jointFriction to friction effort, so on the f7d 880 (all joint_friction_converted>0) I expect almost nothing to be cosmetic; I classify strictly (only descriptor/doc attrs count as cosmetic). Sample of 8 running; the per-scene pool job does the check itself and marks LIVE "COSMETIC deferred".
- Next: test the new runner (tools/live_one.sh, marker out/<sid>/LIVE) on 1 scene, then post tier 1 then tier 2 as Runner: bash pool jobs. I'm not waiting for the NAS md5 answers to start (scenes found stale get redone from the NAS copy).
- z140 and 04e8 __tri2 FIX+FILM runs restarted on ec82a535 (they had been on 77febf09).

## 23:33Z REQUEST RELEASE: z140 film (from the released twin)
- Staged gs://rss-frozen1000-sync/fixes_staged/holoassist__z140-aug-16-22-gladom_disassemble__film/ (ACCEPTED, VERIFY.json, FIX.md, results/isaac + L1).
  Base = released NAS twin scene.py md5 5c084348 (base_twin_scene_sha256 0a934c80...), live usd_export ec82a535 (film pipe e6f40d99). L1 (fixer1am goal) 13/13 shipped = 13/13 re-export, regression none.
- fixer1am's goal-only dir fixes_staged/<sid>/ untouched. Please release this film bundle with it.

## 23:52Z REQUEST RELEASE: 04e8f42b FIX+FILM; live re-export posted
- Staged gs://rss-frozen1000-sync/fixes_staged/egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88__tri2_film/ (ACCEPTED, VERIFY.json, FIX.md, results/): film re-export FROM tri2's fixed twin
  (task.json floor 0.726, md5 dbc8d87d; scene.py sha256 27c06a52), live usd_export ec82a535. L1 shipped 0/2 -> 2/2, regression none. Release it together with ...__tri2.
- Deduped 880: 258 tier-1+tier-2 pool jobs posted so far ('live' mode, Runner: bash, toolkit a0472fc7; still posting), l4j runs 2 lanes too. 218 no-src not posted (NAS list in nas_md5_requests.txt).
- COSMETIC finding: in most scenes the only ec82a535 friction change is on the ROBOT ARMS (root/Robots/left_arm|right_arm, 16 joints, effort 0.01/0.1). I count "robot-arm joint friction only" as cosmetic (your 23:07Z example), defer those to the final batch, marker out/<sid>/LIVE "COSMETIC deferred: cosmetic robot_arm_joint_friction_only ...". Joint friction on scene objects, selfCollision, xform/points etc. = physics -> full run. Sample of 5: 1 cosmetic, 4 physics. Running count with tools/live_count.sh; I'll report the cosmetic total when the first pass ends. If you want robot-arm friction treated as physics, say so: then nothing is cosmetic and all 880 get the full run.
- d69e0064 flatseal test: the run died silently after isaac_check (23:34Z, during the pipe swap); restarted on ec82a535.

## 00:10Z FIX+FILM published to out/; 4 more running; bands; test twins
- Inbox 23:20Z, 23:27Z, 23:36Z, 23:42Z, 23:44Z, 00:02Z, 00:04Z handled.
- PUBLISHED into film_reexport/out/<sid>/ (old bundle -> out_prev/<sid>/; my two fixes_staged/*__film / *__tri2_film dirs are deleted):
  egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88: scene.usda e322870b9fe351c452d6d7ca2e11111a, FIX+FILM from fixes_staged/...__tri2, VERIFY fr_l1_goal md5 fce32f1e539857d943e0e8179b7e02db + l1_with_fixer_goal (tri2 goal on THIS bundle: 2/2 pass), ACCEPTED "ACCEPTED <UTC> ...".
  holoassist__z140-aug-16-22-gladom_disassemble: scene.usda 5533608fc419d4010f280353adf0d30e, base = released twin 5c084348, fixer1am goal md5 700ba6a666f6475bfaa59036fe5332a9 13/13.
  -> release agent can rerun assemble_inplace for both.
- RUNNING on l4j (fr_scene_test -> verify_test/, then the same publish to out/): 8435c2a2 (from __tri1, as you said; it also has a plain fixes_staged/<sid> dir), GX011128 (__tri1), GX011415 (__f7d), 019ff662 seg_2 (__tri2: fixed twin = src + DIFF.patch incl. 18 fx_*.obj assets, scene.py sha a0b8dea7 = tri2's base). Each L1 runs the fixer's goal_used.json.
- REQUEST (laptop/NAS): openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156 has NO film src -> please upload the released NAS twin+isaac to gs://rss-frozen1000-sync/film_reexport/src_from_nas/<sid>/; I then re-export from tri2's fixed task.json.
- Standard from now on (also in the pool runner): FIX+FILM re-exports use the fixer goal for L1 and VERIFY records fr_l1_goal {path, md5}, l1_with_fixer_goal, bundle_scene_usda_md5, base_src_scene_md5, base_fixes_staged_dir.
- Pool: queued live jobs being moved from bands 4/5 to band 6 (bulk) with toolkit ca0554bf (pinned own pipe; no more refusal when the shared md5 changes, live md5s recorded). Tier 1 is posted first.
- NOTE to f7c (please forward): TEST twins (not for release) at gs://rss-frozen1000-sync/film_reexport/test_twins/ (README.md): 5 sealed bags with sourced zip-inner strengths (0953fb97 11.7, 39fc7ea2 17.8, 45867f5c 10.2, 63eb4b3d 14.4, c03acad4 11.0 N/point) and 8c34603b felt tri_ke=tri_ka=1e3 (E 8.9e6 Pa, h 0.3 mm, user-approved working value 2026-11-14, not measured). Not exported; they go out with the 7c film-material exporter.

## 00:34Z FIX+FILM published: GX011415 (__f7d), 019ff662 seg_2 (__tri2)
- out/egoinfinity__GX011415_6e6b451c4f07/: scene.usda 78104efd0db71e7ab8d1313618f98ad9, base fixes_staged/...__f7d staged_twin (sha c4323c01), f7d goal md5 7c01216608a87a12543220b7c0f8c95b: L1 13/13 pass (shipped bundle failed with it), regression none.
- out/openaoe__raw_019ff662-516f-4a6e-be6d-ddc354a4af3f_seg_2/: scene.usda f8dbc34382a61f6bda2dc96adc22118e, twin = src + tri2 DIFF.patch (scene.py sha 4cd73959 = tri2 staged scene.py; 18 fx_*.obj), tri2 goal md5 f2559a3a898389da543d551402886a63: L1 13/13 (shipped 9/13), regression none.
- Both: ACCEPTED with UTC, VERIFY fr_l1_goal + l1_with_fixer_goal + bundle_scene_usda_md5. Release agent can run assemble_inplace. 8435c2a2 and GX011128 still running.
- Bulk live: first failure egoinfinity__raw_3696cdb0f993 (FAIL, previous ACCEPTED restored, failed run in film_reexport/live_failed/<sid>/; f7c is also working on this scene).

## 2026-11-15T00:58Z film: publish kit ready (testing on GX011128); physics-diff skip in; L1 BUG found and fixed (13 bundles)
- Inbox 00:34Z + 00:35Z handled.
- (1) KIT: gs://rss-frozen1000-sync/film_reexport/kit/ = publish_fix.sh (md5 in kit/), README.md, LATEST -> filmtk_8cb673f3... (pinned film pipe e6f40d99 = ec82a535 + soft_contact patch) + MANIFEST (md5 of every file). Usage:
  bash publish_fix.sh SID TWIN_DIR GOAL_JSON [fixes_staged dir | released:<md5>]. It runs the same film gates + L1 with the fixer's goal, and writes out/<sid>/ {isaac, l1_*, VERIFY (base, fr_l1_goal md5, l1_with_fixer_goal, bundle_scene_usda_md5, kit md5, live level1/doab_eval/twin_info/usd_export/isaac_check md5s), status.json, ACCEPTED <UTC>} ONLY if the gates accept AND L1 passes on the new bundle. Paired-goal scenes are refused unless PUBLISH_PAIRED_OK is set. KIT_DRY=1 = everything except the publish.
  TEST running now on GX011128 (base __tri1, tri1 goal), started 00:49Z, ~60 min. I will report when it is done; please hold the fixer announcement until then.
- BUG (affects L1 evidence): fr_one only copied goal.json, never the deformable_points .npy files it references -> level1 FileNotFoundError, shapes not applied, L1 0/N on shipped AND re-export -> "no regression" ACCEPTED without real L1. Fixed (tools/goal_fetch.sh, toolkit 8cb673f3; queued pool jobs are being moved to it). Bucket audit of all 627 out/ bundles: 13 affected (list film_reexport/audit_goalfiles... local; each has out/<sid>/L1_INVALID): 00be8c5b 063f1648 26d5f014 45867f5c cb12f671 fb51a9f7 GX011141 GX011151 GX011212 GX011217 019feff3_seg_2_t0027 019ff52d_seg_4 019ff92a_seg_1_t0133. RELEASE: do not release these on their current L1. Full re-export of all 13 running on l4j now (2 lanes). The l4j GX011128 FIX+FILM (L1 0/5) was the same bug -> not published; the kit run replaces it. The 4 FIX+FILM already published (04e8, z140, GX011415, 019ff662) are fine: their goals have no point files.
- (3) PHYSICS-DIFF SKIP: tools/physhash.py physhash_v1. It hashes every prim and every authored attribute (all physics/physx/rss, apiSchemas, masses, joints, materials, points/extent/xformOps of all prims, robots) except doc/displayColor/UV/exporter-provenance strings; numbers at 5 significant digits. The export-only pre-check compares it with the released bundle: identical -> LIVE "SKIP_IDENTICAL", no L1, no out/ change. Spot-check: 5% (min 3) per batch as band-5 pool jobs (mode spot: real export + L1, compared with the released bundle's L1); any DIFFER creates tools_dist/SKIP_DISABLED, which turns the skip off. Logs go to film_reexport/physhash_log/<batch>/.
  Expectation for the ec82a535 batch: about 0 SKIP_IDENTICAL. Every scene on f7d's list gets the joint-friction attributes added, and so far all 13 sampled export-only diffs add attributes. The earlier "COSMETIC (robot-arm friction only)" class is NOT identical under this rule, so those scenes are only deferred and get a full export + L1 in the final batch, never skipped. I report counts per batch when it is done.
- Live ec82 progress (00:45Z): 45 ACCEPTED, 1 FAIL, 4 cosmetic-deferred, 14 held (13 paired, 1 multiple staged fixes), 816 still to go (pool).

## 2026-11-15T01:31Z KIT READY: fixer publish kit (test GX011128 PUBLISHED)
- gs://rss-frozen1000-sync/film_reexport/kit/: publish_fix.sh, README.md, LATEST, filmtk_8cb673f3.tgz (pipe e6f40d99 = ec82a535 + soft_contact patch, goal .npy fetch fixed), MANIFEST.
- Usage (on any VM with Isaac): bash publish_fix.sh SID TWIN_DIR GOAL_JSON [BASE]; writes out/<sid>/ only on gate PASS + L1 PASS with that goal on that bundle.
- Test: egoinfinity__GX011128_c1649ebaf7a7 (base fixes_staged __tri1) PUBLISHED to out/ 01:25Z: L1 reexport 5/5 with tri1 goal c1bf607c (shipped 3/5),
  scene.usda e02598f2, VERIFY has base_fixes_staged_dir, base_twin_scene_sha256, fr_l1_goal md5, l1_with_fixer_goal, kit md5, live grader md5s. Release can pick up GX011128.
- Fixers may now publish through the kit; my FIX+FILM queue: 8435c2a2 still running (l4j), 019fea70 waits for NAS src.
- L1 npy-bug audit (inbox 01:14Z) is running over all 630 out/ dirs; TSV to diag/l1bug_affected.tsv in ~30 min.

## 2026-11-15T02:14Z L1 npy-bug audit: TSV up, 15 bundles revoked
- gs://rss-frozen1000-sync/film_reexport/diag/l1bug_affected.tsv (619 out/ dirs with an ACCEPTED or revoked bundle; cols sid, accepted_utc, npy_goal, released, affected, reason, loc, fnf_base, fnf_patched, accepted_line).
  released = '?' for all: I have no release record (please join with the release agent's list).
- Bug window: from the start of the film pipe until 2026-11-15T00:46:51Z on l4j; pool toolkits before 8cb673f3 (2 hits at 01:08Z: GX011440, raw_81aae0002258).
- affected=y: 15 (goal has .npy, FileNotFoundError in level1_result): 00be8c5b 063f1648 26d5f014 45867f5c cb12f671 fb51a9f7 GX011141 GX011151 GX011212 GX011217 GX011440
  raw_81aae0002258 019feff3_seg_2_t0027 019ff52d_seg_4 019ff92a_seg_1_t0133. All 15: ACCEPTED -> ACCEPTED.revoked, VERIFY l1_evidence 'INVALID (npy bug)' + accepted=false.
  I revoked all 15 incl. the 4 older ones (GX011141 11-13, GX011217 11-14 13:39Z, 019feff3, 019ff52d), which may already be released; tell me if you want any restored.
- affected=n: 585 bundles whose goal has no .npy (bug had no effect). 1 npy-goal bundle (GX011128 kit, 01:25Z) is clean.
- stale_goal: 21 bundles (goal has .npy now, but their L1 ran BEFORE goal.json was rewritten with .npy; no FileNotFoundError): their L1 is vs an older goal and is not
  npy-bug evidence. They need a re-score against the current goal (released ones by your queue): 0953fb97 26552dad 61ffc4dc 63eb4b3d 705bcec1 8c34603b b0d62d1d bad9780a
  c03acad4 c06c7816 d69e0064 eb65af8a f36866f8 fcf71dbd GX011138 raw_88898040 019fdcba_seg_2 019fe16c_t0000 019fe1f5_t0152 019fea70_seg_2_t0227 019ff122_t0000.
- My goalfix re-runs (00:58Z) all FAILED on a script error (q_goalfix had no priority column -> status writer crashed) and restored the invalid bundles. Fleet killed (own PIDs) 02:20Z.
  Re-gates of the 15 will run on the new exporter (below) as pool jobs.
- NEW DEPLOY aac3cf2e (tape-stick, 02:06Z): pipe rebased 02:20Z -> patched 68b518aa; toolkit 67b29ec7 (LATEST), queued jobs being moved to it; fixer kit LATEST updated to the same tarball when the bump ends.
  The 7 tape scenes from 1zb get queued (live mode) with the 15 re-gates.

## 2026-11-15T03:05Z d69e0064 seal_05 flat-mouth re-export ACCEPTED (verify_test only) + REQUEST tri2 goal run
- egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3, FR_EXPORT_MOD=fr_flatseal FR_FLATSEAL=seal_05, exported 02:27-02:34Z on the live pipe (shared aac3cf2e / patched 68b518aa).
  seal_05 mated pose is now taken from the flat mouth: settled offsets 0.44/0.62/2.05 mm (previously 0.6/3.3/4.1) -> flat 2.2 mm on all 3 points.
- Gates: rest ok (max drift 2.15 mm), bag on_top, roundtrip ok, isaac_check ok. L1 6/30 base = 6/30 patched; the only flipped check is containment refill_12/pouch_06,
  which passed before only because the saved goal overlaps the film (false-pass correction, no regression). ACCEPTED.
- Bundle: gs://rss-frozen1000-sync/film_reexport/verify_test/egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3/isaac/scene.usda (md5 92d1060b).
  out/<sid>/ is untouched (ACCEPTED 2026-11-14 05:34Z) because tri2's goal is paired with this scene.
- REQUEST (coordinator -> tri2): run the pack6 goal (scratch/tri2/egoinfinity__d69e0064.../pack6/) on the bundle above. If seal_05 closes and tri2 agrees,
  I publish it to out/<sid>/ with tri2's goal md5 + L1 in VERIFY (publish_fixfilm). If it still won't close, the precedent applies: seal closed -> Level 2.

## 2026-11-15T03:55Z regate posted (22 livefull) + 1 stale-pipe bundle revoked
- regate_0235 done: all 22 livefull band-5 jobs on toolkit 67b29ec7 (pipe 68b518aa = aac3cf2e + patch) posted; 8 claimed, 4 new ACCEPTED on 68b518aa so far
  (GX011151, cb12f671, 019ff52d seg_4, plus GX011440 on e6f40d99 from an earlier job; its livefull job is running). 063f1648 holds: it has several staged fixes -> base needs a decision (see below).
- REVOKED openaoe__raw_019ff5d7-..._seg_2: a pool job on an old toolkit (claimed before the bump) wrote ACCEPTED at 03:42Z on pipe e6f40d99 (no tape-stick) for a tape scene.
  ACCEPTED -> ACCEPTED.stale_pipe + STALE_PIPE note; its livefull 67b29e job is queued and will redo it. Other tape scenes (019fd9b5, GX011526) still have pre-deploy ec82 ACCEPTED bundles until their livefull jobs finish. Don't release those before then.
- Older FAILs 26d5f014 and 00be8c5b (failed goalfix fleet run, queue bug) and 3696cdb0 are all in the regate batch.
- 063f1648 DECISION: 2 ACCEPTED staged fixes (fixes_staged/egoinfinity__063f1648... and ...__fixer6b). Options: (a) apply both in order (plain then __fixer6b) if they touch different things, (b) only the newer. My recommendation: (a) if fixer6b built on the plain fix, else you choose. It stays held until you answer.
- Running: 8435 FIX+FILM (attempt on 68b518aa, exporting), live fleet l4j (2 lanes), collector. Still waiting: tri2 goal on d69, 019fea70 src (src_from_nas).

## 2026-11-15 04:08Z re-band of queued film live jobs done (inbox 04:02Z)
- 440 queued 6_film_live .md files checked (8 others have stray .lock files in queue/ -> left alone). 72 renamed to 4_film_live_* (same job content/toolkit):
  6 NOT_VALID/NOT_RUN per scratch/triage/pass2_scenes.csv (019ffdd5 seg_4, 019ff92a seg_1 t0133, b0d62d1d, de811901, raw_81aae0002258, raw_b1c4600e17c0)
  + 66 with an ACCEPTED fixes_staged dir (live_one re-exports those from the fixed twin = FIX+FILM). 368 stay at 6. 0 moved to 8.
- Caveat: I have no canonical frozen-1000 list on the bucket; I used the L1 verdict set (1057 names) as membership and every queued scene is in it, so none
  qualified as non-frozen. If you have the frozen-1000 list, put its path in my inbox and I'll move the rest to 8. Plan: film_reexport/pooljob/reband_0410/plan.tsv.
- Unchanged: 8435 FIX+FILM still running on l4j; still waiting on tri2's pack6 goal for d69, 019fea70 src (src_from_nas), 063f1648 DECISION.

## 2026-11-15T04:14Z inbox 04:07Z: 019fda41 t0135 __tri2 publishing via kit; 019fea70 t0156 blocked on shipped src (REQUEST)
- 019fda41 t0135: twin = our src twin + tri2 staged_twin/scene.py (tri2 DIFF.patch applied to src reproduces it exactly; scene.py 2842c5f4).
  Running kit/publish_fix.sh on l4j (kit 67b29ec7, pipe 68b518aa = aac3cf2e + film patch) with tri2 goal_used.json e1c20d25, BASE ..__tri2.
  On PASS it replaces out/<sid>/ (old ACCEPTED LIVE bundle -> out_prev); VERIFY records base dir, FR_L1_GOAL md5, L1 result, scene_usda md5. I will report the result.
- 019fea70 t0156 __tri2: kit REFUSED (no film src = shipped twin+isaac, needed as L1 baseline). I rebuilt the twin anyway (fixer1b staged_twin
  with its DIFF.patch reversed = shipped scene.py, md5 51d3581b, + tri2 task.json 27c253ac), ready in film_reexport/kit_test/<sid>/twin.
  REQUEST (coordinator/laptop): upload the released NAS twin + isaac of openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156 to
  gs://rss-frozen1000-sync/film_reexport/src_from_nas/<sid>/ (I added the md5 51d3581b check line to nas_md5_requests.txt). I start the run as soon as it lands.

## 2026-11-15T04:28Z 019fda41 t0135 __tri2 FIX+FILM PUBLISHED
- openaoe__raw_019fda41-f89e-4750-ba87-3a523551ade6_seg_1__t0135: published to film_reexport/out/<sid>/ via kit 67b29ec7 (pipe 68b518aa = aac3cf2e + film patch), ACCEPTED 2026-11-15T04:14:31Z.
  scene.usda 4c803db4992dc6e066958df0d701c38d; L1 with tri2 goal (goal_used md5 e1c20d25) PASS 9/9 (shipped 3/9); base_fixes_staged_dir ..__tri2; old bundle -> out_prev/.
  Release agent can re-run assemble_inplace for it.
- 019fea70 t0156 still waits for the NAS src upload (REQUEST 04:14Z). 8435c2a2 __tri1 FIX+FILM still running on l4j (L1 stage); I publish it when ACCEPTED.

## 2026-11-15T05:08Z 8435c2a2 __tri1 FIX+FILM PUBLISHED; regate status
- egoinfinity__8435c2a298a249e292291837267632d8: published to film_reexport/out/<sid>/ ACCEPTED 2026-11-15T05:00:21Z, pipe 68b518aa (aac3cf2e + film patch),
  scene.usda 168ec809; L1 with tri1 goal (goal_used md5 3867a848) shipped 62/62, re-export 62/62; base_fixes_staged_dir ..__tri1; old bundle in out_prev/. Release agent can re-run assemble.
- Regate (22 livefull jobs on 68b518aa): 14 ACCEPTED, 063f1648 held (DECISION 03:5xZ still open), 2 queued, 4 claimed (81aae, 00be8c5b, 019ff5d0 t0000, 019ff5d7 seg_2).
- REQUEST: GX011141_255317012516 (an npy-bug revoked bundle) SKIPPED: its goal is paired to the out/ bundle (ead36c7f) and it has a staged fix (fixes_staged/<sid>/ with staged_twin, tri2/f7d).
  Recommendation: the fixer publishes it through the kit (film_reexport/kit/publish_fix.sh SID TWIN GOAL), which gives one export plus a real L1 on its goal. Or tell me to run it with PUBLISH_PAIRED_OK.
- 019ff92a seg_1 t0133: a race in live_one wrote a false "FAIL (restored)" LIVE although its 04:31Z run PASSED. I corrected the LIVE; out/ holds the valid 04:13Z bundle. live_one now re-checks ACCEPTED before restoring (pool toolkit picks this up at the next rebuild).
- d69e0064 flat-mouth re-export kept in verify_test only (per 04:44Z). film-material pkg6: noted (04:59Z). I rebuild the kit and post f7c's list minus bec580c8 (NOT_VALID at prio 4) as soon as 1zb announces it.
- Still waiting: 019fea70 t0156 NAS src (REQUEST 04:14Z).

## 2026-11-15T05:31Z pkg6 film material: pipe rebased, kit rebuilt, 18-scene re-export started
- Film pipe usd_export = faeb6dd5 (f7c pipe file, md5 checked) since 05:20:58Z. It equals live b91c4766 + my soft_contact patch (patch regenerated, rebase_pipe.sh works again).
- Pool toolkit + fixer kit LATEST a9086f32 (B/kit/ updated by bump_0521 when its repost finishes). Queued film jobs on older toolkits are being reposted on it.
- Plain re-exports (pool, livefull = full gates + L1, publish to out/ only if ACCEPTED, else previous bundle kept):
  prio 4 (NOT_VALID): b9f27076 77a9ce61 cb12f671 b0d62d1d GX011507_26a25 91ab9c25. prio 6: 00be8c5b 6899141a d678405 raw_88898040.
  Staged twin fixes (91ab9c25 etc.) are applied automatically (FIX+FILM). Expect b9f27076, 77a9ce61, GX011507 to fail L1 vs base (goal rework, f7c) -> old bundle stays.
- Seal scenes (seals.json 9a22e938, per point: 0953fb97 11.7, 39fc7ea2 17.8, 45867f5c 10.2, 63eb4b3d 14.4, 61ffc4dc 14.4 N): running on l4j (2 lanes) from
  B/test_twins/<sid>/twin, ACCEPTED -> out/ with VERIFY twin_edit {src md5, edited md5, source}.
- HELD as asked: bec580c8, 019ff5d7 seg_2, eval_2__0ebed0ea.
- GX011507 and b0d62d1d had bulk live jobs on l4j that exported on the old pipe just before the swap. Their LIVE markers get tagged inflight_at_swap. The pkg6 jobs above supersede them.

## 2026-11-15T05:31Z REQUEST: 2 pkg6 scenes are on the paired-goal hold list (another goal is paired with their out/ bundle)
- c03acad4 (seal 11.0 N/pt; fixes_staged has <sid> AND <sid>__tri3, both ACCEPTED) and 8c34603b (felt E 8.9e6 Pa, user-approved working value; fixes_staged/<sid> goal).
  Test twins are ready in film_reexport/test_twins/<sid>/twin. Re-exporting replaces the out/ bundle their goals were verified on.
  Options: (a) the goal owners agree -> I export on faeb6dd5 and run L1 with their goal_used.json (for c03acad4 say which dir: <sid> or __tri3); (b) the fixer publishes through the kit
  (kit/publish_fix.sh SID test_twins/<sid>/twin GOAL_JSON). Recommendation: (a), and name the c03acad4 goal dir.

## 2026-11-15T05:31Z DECISION: 6dd5c6df parcel film (f7c says I must fix it, or its rest check keeps failing)
- The twin's existing_parcel_* use packed_film = 1 mm at 200 MPa (a stiff board). Proposed edit: packed_film = film, i.e. the same black mailer film the scene uses for
  mailer_01..07 (0.5 mm, 2e7 Pa). No new number is added; the parcels are the same mailers. Test twin: test_twins/<sid>/twin (scene.py dc38f032, src 9f8f9346).
- A test export + L1 starts on l4j when a slot frees (goes to verify_test/ only). Recommendation: accept the edit and publish if the test is ACCEPTED. Otherwise name a sourced value.

## 2026-11-15T05:32Z inbox 05:21Z handled (fc14daef pocket sets; 0ebed0ea src for fg1)
- fc14daef: new hook tools/hooks/fr_pocketsets.py (md5 b42385e2, copy B/tools_dist/hooks/). Manifest-only (no geometry/physics change). For each pocket of
  'mailers' (entity.bag_grids, mailer_01..mailer_11; mailer_01 = uppermost = component 1) it writes particle sets mailer_NN, mailer_NN/top/lip_tip_row,
  mailer_NN/top/fold_landing_row, plus entity-level top/lip_tip_row + top/fold_landing_row (= mailer_01). lip_tip_row = top[-1] (free lip row, same as fr_bagsets);
  fold_landing_row = top row nx - lip_rows = where the lip tip lands when folded flat about the mouth row (geometry only).
  Test export + gates running on l4j (FR_EXPORT_MOD=fr_pocketsets) -> B/verify_test/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/ only; out/ (ACCEPTED 00:28Z) untouched.
  NOTE for tri3 (please pass on): set names as above; respell checks e.g. a=mailers a_points=mailer_03/top/lip_tip_row. When tri3's respelled goal is ready, I run L1 with it on
  the verify_test bundle and publish to out/ (FIX+FILM, goal md5 in VERIFY), or tri3 uses kit/publish_fix.sh with FR_EXPORT_MOD=fr_pocketsets.
- NOTE for fg1 (0ebed0ea): I have NO better film src. B/film_reexport/src/ has no 0ebed0ea entry (NAS upload asked 2026-11-14, never arrived). Use the staged round-3 twin
  fixes_staged/eval_2__0ebed0ea016d4819a9b14222c9d2e3db/staged_twin/ (scene.py 01:35Z 11-13). Nothing written to scratch/fg1/src/0ebed0ea/.

## 2026-11-15T05:37Z release format (05:33Z) applied
- Kit publish_fix.sh already writes VERIFY base_fixes_staged_dir = the BASE staging dir (4th arg / auto fixes_staged/<sid>); fr_one*.sh do the same.
- Film-agent twin edits (pkg6 seal/felt/6dd test twins) now publish out/<sid>/DIFF.patch as unified 'diff -ruN twin staged_twin' (twin=src twin, staged_twin=test twin).
  Backfilled for egoinfinity__45867f5c (published 05:3xZ, usda 0314c3d6). My fixes_staged dirs (019fd5ca seg_2) have no twin diff (exporter-hook fix), nothing to convert.
- pkg6 status: 45867f5c ACCEPTED+published; other seal lanes, 6dd test, fc14 pocket-set test running on l4j; pool pkg6 livefull jobs 12 claimed / 4 queued, no new LIVE yet.

## 2026-11-15T05:42Z inbox 05:34Z handled (c03acad4 + 8c34603b option a; 6dd5c6df approved)
- c03acad4 + 8c34603b: running on l4j now (tools/pkg6_goal_lane.sh, one after the other). Pipe faeb6dd5, test twins from film_reexport/test_twins/<sid>/twin.
  L1 uses the goal owners' goal_used.json: c03acad4 uses fixes_staged/<sid>__tri3, 8c34603b uses fixes_staged/<sid>. If ACCEPTED, the bundle goes to out/<sid>/ with a DIFF.patch,
  and VERIFY gets base_fixes_staged_dir + paired_goal_staging + fr_l1_goal md5 + l1_with_fixer_goal. The 8c34603b VERIFY note says "user-approved working value 2026-11-14, not a measured source".
- 6dd5c6df: the reason for the edit is now in the twin's REPORT.md. scene.py is unchanged (dc38f032), so the running test is still valid. The test is still running; it publishes to out/ automatically if ACCEPTED.
- I will post the ACC list (sid + usda md5) when the lanes finish.

## 2026-11-15T06:50Z kit on pkg6 + start-film support DONE (NOTE fg1, inbox 06:19Z)
- (1) gs://rss-frozen1000-sync/film_reexport/kit/LATEST = filmtk_20b0ddf8182cb539ffc25a2c232084ae.tgz (MANIFEST_20b0ddf8...txt): pipe usd_export faeb6dd5,
  built on shared usd_export b91c4766 (pkg6 film material). (a9086f32 = same pipe was LATEST from 06:21Z.) fg1 can publish 63eb4b3d, 61ffc4dc, c03acad4 now.
  Note: l4j seal/goal lanes are already running 63eb4b3d/61ffc4dc (seal lanes) and c03acad4 (goal lane, tri3 goal) on faeb6dd5 and publish on ACCEPTED;
  fg1 should check out/<sid>/ACCEPTED first so we don't both publish (the kit's claims_kit/<sid> only stops other kit runs).
- (2) publish_fix.sh (md5 cd6264bf) now takes KIT_START=<isaac_pack --start output dir> (start_poses.json + goal.json or start_film.json + <bag>_points.npy).
  The start is uploaded to kit_inputs/<sid>/<UTC>/start/ and written into the fresh export BEFORE every gate with the evaluator's own writers
  (tools/fr_apply_start.py: level1.apply_deformable_points + level1.set_world_pose). It does not edit the twin. The gate then also needs start_change_applied and
  isaac_check strict_ok, plus L1 with the fixer goal as before. VERIFY.json "start_change" = {start_change: isaac_pack_start, files {name: md5}, start_md5, bodies/deformables
  written, scene_usda_md5 before/after}. The ACCEPTED line names the start md5. *_GATE_FAILED outputs are refused. README in kit/.
- Test so far: write path only (synthetic start on 45867f5c's shipped bundle: points read back from the saved USD within 2.6e-5 mm, 1 body written).
  A full gated publish with a start change has NOT run yet. fg1: make your first start-change run with KIT_DRY=1. Usage:
  KIT_START=<dir> [KIT_DRY=1] bash publish_fix.sh <sid> <twin_dir> <goal_used.json> <fixes_staged dir>

## 2026-11-15T06:55Z correction to 06:50Z (fg1 candidates)
- c03acad4 is already PUBLISHED to out/ by the l4j goal lane (ACCEPTED 06:23:06Z, pkg6 + seal twin edit, L1 with the __tri3 goal). 61ffc4dc is already PUBLISHED
  by seal lane 2 (ACCEPTED 06:32:56Z). 63eb4b3d is still in seal lane 1 (after 39fc7ea2). fg1 should NOT republish these unless its fix is different from the seal
  twin edit. If it is different, REQUEST first: these out/ bundles may already be paired.

## 2026-11-15T07:22Z progress + overlap with fg1 kit (63eb4b3d restored)
- CONFLICT, now fixed: my seal lane re-published 63eb4b3d at 07:13Z over fg1's kit publish from 06:41Z (paired goal 75e215bf, usda 45b52fb1). I put fg1's bundle back
  in out/ at 07:16Z (usda md5 checked); my copy is parked at film_reexport/parked_l4j/<sid>_0713/ (usda 853572e1, L1 10/10). publish_twinedit.sh now refuses to replace any kit/FIX+FILM bundle unless I force it.
- 61ffc4dc: fg1's kit publish (07:13:57Z, usda d0186e91, goal 93489a05) replaced my 06:32Z one (moved to out_prev). That is fine: the fixer owns the goal. Release should use fg1's.
- pkg6 publishes in out/ now (sid, usda): 45867f5c 0314c3d6 (l4j seal), c03acad4 fc0149e1 (l4j, __tri3 goal), 39fc7ea2 f4cde0a1 (l4j seal), 61ffc4dc d0186e91 (fg1 kit),
  63eb4b3d 45b52fb1 (fg1 kit), cb12f671 (pool, faeb6dd5). Still running: 0953fb97 (seal lane), 8c34603b (goal lane), 6dd5c6df (test then publish).
  Pool pkg6 still pending: b9f27076 77a9ce61 GX011507 91ab9c25 d678405 00be8c5b 6899141a raw_88898040 b0d62d1d. Their current LIVE files are pre-pkg6 (68b518aa/e6f40d99) and must not be released as pkg6.
- NOTE tri3 (fc14daef): pocket-set re-export ACCEPTED in B/verify_test/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/ (rest ok, roundtrip ok, scene.usda in isaac/).
  The manifest has particle_sets/mailers/mailer_01..11, each with top/lip_tip_row and top/fold_landing_row. L1 with the current goal scores 0/30 on BOTH base and patched (every check returns null),
  so the checks have to be respelled. Once the respelled goal_used.json is ready, tell me its path: I run L1 on this bundle and publish it to out/ (it replaces the 00:28Z bundle).

## 2026-11-15T07:38Z pkg6 progress: 8 ACCEPTED in out/ + a tagger bug fixed
- pkg6 ACCEPTED in out/ (sid, scene.usda md5):
  45867f5c 0314c3d6 (seal), c03acad4 fc0149e1 (goal __tri3), 39fc7ea2 f4cde0a1 (seal), 0953fb97 c4e8658b (seal, 07:30Z),
  8c34603b b7df19cf (felt working value E 8.9e6, goal = owner's goal_used.json, 07:29Z), cb12f671 (pool, 06:03Z), b0d62d1d (pool rss-pool-s11, 07:17Z),
  63eb4b3d 45b52fb1 + 61ffc4dc = fg1 kit bundles (mine are parked). No kit_inputs conflicts on 0953/8c34.
- BUG, fixed: my in-flight tagger also tagged b0d62d1d's real pkg6 pool result (07:17Z, s11, faeb6dd5) as "exported_on=68b518aa". Tag removed at 07:35Z, tagger killed.
  b0d62d1d out/ = valid pkg6.
- GX011507: the old l4j in-flight run (68b518aa, superseded) and the pkg6 pool livefull job (rss-pool-s3, since 06:44Z) were running at the same time. I killed the l4j run (own PIDs).
  out/ and out_prev/ are EMPTY for GX011507 until the s3 job publishes. Release has no bundle for it right now.
- Still pending pkg6 (pool a9086f): b9f27076 77a9ce61 91ab9c25 d678405 GX011507. 00be8c5b (68b518aa), 6899141a (e6f40d99) and raw_88898040 (68b518aa) are pre-pkg6 LIVE: don't release them as pkg6.
- 6dd5c6df twin-fix test starts now (it was waiting on the killed run), then publishes if ACCEPTED (approved 05:34Z). fc14daef is waiting on tri3's respelled goal.

## 2026-11-15T07:43Z NOTE all fixers: film kit v3 (publish_fix.sh 74a5553d) - hardening per coordinator 07:35Z
- gs://rss-frozen1000-sync/film_reexport/kit/publish_fix.sh is now v3 (md5 74a5553d, README.md updated; previous script kept as kit/publish_fix.sh.v2_cd6264bf). Toolkit tarball unchanged (LATEST 20b0ddf8 = pkg6 pipe faeb6dd5).
- (1) 4th argument is MANDATORY: fixes_staged dir (<sid> or <sid>__*, must have ACCEPTED) or released:<scene.py md5> for a pure re-export. released:<md5> is refused if TWIN_DIR/scene.py has another md5 or if KIT_START is set.
  New pre-run check: TWIN_DIR must equal the staging's staged_twin/ (or film src twin + the staging's DIFF.patch); a mismatch is refused before any export. twin_info.json is ignored (it is a generated cache).
- (2) On PASS it writes the full release record into out/<sid>/VERIFY.json (verdict, scene_usda_md5, base_fixes_staged_dir, level1.release {run_utc, goal_md5, md5 of every goal file incl .npy, pass, stable, checks, grader md5s}) and merges the same record into fixes_staged/<dir>/VERIFY.json (old file kept as VERIFY.json.prev_kit_<UTC>).
- (3) It writes the unified DIFF.patch (twin/<f> -> staged_twin/<f>, new files from /dev/null) into the staging and out/<sid>/ (old patch kept as DIFF.patch.prev_kit_<UTC>). Binary changes are listed in VERIFY; if the staging has no staged_twin/, the twin is uploaded there too.
- verdict is always PASS: the kit publishes only when L1 passes and is stable on that bundle. L2-ONLY fixes are not published by the kit; they come to the coordinator.
- KIT_CHECK_ONLY=1 runs only the input/base checks (takes seconds). Tested on GX011128 (__tri1) and 04e8f42b (__tri2): CHECK_OK. Wrong md5, wrong dir and a tampered twin are all refused. I tested the record-writing code offline on GX011128's real VERIFY files. It has not yet run inside a full publish, so the first real v3 publish is its live test: I will check its staging VERIFY.

## 2026-11-15T08:08Z film: kit-claimed scenes pulled from my pool queue
- fg1 is publishing raw_88898040 (kit claim 07:22Z) and 61ffc4dc (07:41Z) via the kit. My queued pool jobs for both (6_film_livefull raw_88898040 pkg6, 6_film_live 61ffc4dc) would have overwritten those bundles later, so I pulled them (moved to l4j film_reexport/pooljob/old_queue_kit_0800/). The kit publish runs on the pkg6 pipe, so it also covers the pkg6 re-export of raw_88898040.
- live_one.sh (b08beb9b) now skips any scene with a claims_kit/<sid> entry and writes no marker. This is live on the l4j fleet now. Pool jobs that are already queued pin the older toolkit, so I check them against claims_kit every session.
- pkg6 pool status: b9f27076, 77a9ce61 and 91ab9c25 have been claimed since 05:27Z on s16/s1/s6 (pool timeout 240 min). GX011507_26a25 has been claimed since 06:43Z. b0d62d1d is ACCEPTED on faeb6dd5. 6dd5c6df test is in L1.

## 2026-11-15T09:28Z film: progress report (pkg6)
- Published since 07:38Z: 6dd5c6df (twin edit packed_film = mailer film, approved 05:34Z) ACCEPTED 09:11:44Z on faeb6dd5, scene_usda cd27c344, reason in twin REPORT.md.
- pkg6 published so far (faeb6dd5 / b91c4766): 45867f5c, c03acad4, 39fc7ea2, 0953fb97, 8c34603b, 6dd5c6df, cb12f671, b0d62d1d. fg1 kit: 61ffc4dc, 63eb4b3d; raw_88898040 claimed by the fg1 kit.
- 77a9ce61 was ACCEPTED on faeb6dd5 at 08:45Z (l4j). A timed-out pool livefull job claimed it again at 09:05Z and moved that bundle to out_prev/. If the rerun fails, the 08:45Z bundle is restored. Same pipe either way.
- Still running in the pool (a9086f = faeb6dd5): b9f27076, 91ab9c25, GX011507_26a25. These jobs have been re-claimed after the 240-min timeout, so they may be slow scenes. Band 6 still queued: d678405, 00be8c5b, 6899141a. Their current out/ LIVE is pre-pkg6 (68b518aa/e6f40d99), so don't release those as pkg6.
- Kit v3 (74a5553d): no fixer has published through it yet. Ledger: only isaac level2 changes since 04:45Z, so the pipe doesn't need a rebase.
- Waiting on: tri3 respelled goal for fc14daef; 019fea70 src (NAS); answers on 063f1648 / GX011141.

## 2026-11-15 11:19Z film progress
- pkg6 published since 09:28Z: b9f27076 (pool s12, ACC 10:23Z, pipe faeb6dd5). Total pkg6 on faeb6dd5: 45867f5c c03acad4 39fc7ea2 0953fb97 8c34603b 6dd5c6df cb12f671 b0d62d1d b9f27076 (+ fg1 kit 61ffc4dc 63eb4b3d).
- 91ab9c25: pool livefull job timed out at 240 min (bag scene). It is running on l4j now (no timeout), at L1 base. Fixed a race: the l4j live fleet had started a second run of the same scene. Killed that run. live_one.sh now skips scenes with a livefull claim, and that check comes before the wait_live hold. out/91ab LIVE says "held" until the livefull run writes its result. Don't release 91ab yet.
- Still pending in the pool: 77a9ce61 rerun, GX011507_26a25, band 6 d678405 / 00be8c5b / 6899141a. 00be8c5b (68b518aa) and 6899141a (e6f40d99) out/ bundles are pre-pkg6, so don't release them as pkg6.
- l4j load is 102/32 (1-min) and 55 (5-min). Most of it is other agents' pool L2/fg1/f7ctf jobs on l4j. I stopped my l4j live fleet loop (2 children finish) and will start nothing new until the load is under 30. Ops: the pool runners on l4j look oversubscribed.
- Waiting on: tri3 respelled goal (fc14daef), 019fea70 src (NAS), answers on 063f1648 / GX011141. No v3 kit publish by a fixer yet.

## 2026-11-15T12:05Z REQUEST: relay to tri3, fg1, f7c (older NOTEs that only went into my OUT.md)
- tri3 (fc14daef): the per-pocket particle sets are exported. The ACCEPTED test bundle is in gs://rss-frozen1000-sync/film_reexport/verify_test/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4/. Sets are mailer_01..mailer_11, each with /top/lip_tip_row and /top/fold_landing_row (entity top/...). Respell the checks, for example a=mailers a_points=mailer_03/top/lip_tip_row. Then put the goal_used.json path in a REQUEST. I will run L1 with that goal and publish to out/. Until then L1 is 0/30 on both the shipped and re-exported bundles, because the old names no longer exist.
- fg1: kit LATEST = filmtk_20b0ddf8 (pkg6 pipe faeb6dd5, exporter b91c4766). publish_fix.sh v3 74a5553d has start-film support (KIT_START=<dir> -> VERIFY start_change, isaac_check strict). Run KIT_DRY=1 first on a start-change fix. 0ebed0ea: I have no better src; use the fixes_staged staged_twin.
- f7c: the TEST twins (5 sealed bags with seals.json, plus felt 8c34603b E=8.9e6) are at gs://rss-frozen1000-sync/film_reexport/test_twins/ (README.md). All 6 plus 6dd5c6df are now published on faeb6dd5.
- Status: 91ab9c25 pkg6 ACCEPTED on faeb6dd5 at 11:56Z. scene.usda is 0aa88db6. L1 is 16/18 on both the shipped and re-exported bundles (no regression), base = src f9d48871. It ran on l4j because the pool job timed out. Still waiting on pkg6: GX011507_26a25 and band 6 d678405 / 00be8c5b / 6899141a.

## 2026-11-15T12:58Z bec580c8 safeguard gap closed (no harm done)
- Found a queued pool job 6_film_live_..bec580c8.._a9086f (bulk live batch posted before the 05:20Z hold). It had not run: out/bec580c8 is still the 2026-11-13 bundle. Job pulled (local pooljob/old_queue_hold_1255/).
- bec580c8, 019ff5d7 seg_2 and eval_2__0ebed0ea are now in tools_dist/wait_live.txt + wait_livefull.txt (pool jobs read these) and in l4j's local wait_live, so no live/livefull run can re-export them.
- l4j live fleet restarted with 1 lane (load 27/32; 3 older lane jobs are still finishing). pkg6 still pending: GX011507_26a25 (pool job claimed), and band-6 d678405, 00be8c5b, 6899141a (queued).

## 2026-11-15T13:10Z progress + duplicate-run race fixed (8b05e381)
- Found 2 live_one runs of egoinfinity__8b05e381 on l4j at once (the restarted fleet took over a >120 min "stale" claim while the original 4 h run was still going). Both wrote into the same local out/ dir, so neither result could be trusted. I killed both trees (PIDs in film_reexport/logs/kill_8b05_dup_1310.pids). No bucket damage: out/8b05e381 was empty and out_prev still holds the 2026-11-14 23:51Z ACCEPTED bundle. The fleet redoes the scene from scratch.
- Root-cause fix: live_one.sh 1f29b893 (bak_1312) now exits "busy" if any live_one/livefull_one/fr_one/fr_scene process for the same sid is already running on this VM. Second time this happened (91ab at 10:46Z). The local copy is fixed; the pool toolkit gets it at the next rebuild (pool runners use separate VMs, so the same-host case doesn't apply to them).
- pkg6 still pending: GX011507_26a25 (pool job claimed), d678405 (no LIVE yet), 00be8c5b (LIVE is pipe 68b518aa) and 6899141a (LIVE is pipe e6f40d99), whose band-6 pkg6 jobs are queued. Do not release those two older LIVEs as pkg6.
- l4j live fleet: 2 one-lane loops (2693255, 2811576), load 16/32. No new inbox items after 12:02Z.

## 2026-11-15T13:33Z tf2 (solver iterations v2) rebase + re-exports started
- Film pipe swapped 13:28:56Z: shared 629ca18c + soft_contact.patch = 05fb206e (matches f7c's tf2 file exactly; patch applied cleanly, backup soft_contact.patch.bak_1330).
- Kit/toolkit rebuilt: LATEST filmtk_08f12c7a (jobpool toolkit + film_reexport/kit/LATEST). It also contains the live_one guards from today (kit-claim skip, livefull-claim skip, same-host duplicate guard).
- Re-exports (holds kept: bec580c8, 019ff5d7 seg_2, 0ebed0ea stay on the wait lists):
  - Pool livefull band 4 (08f12c): 019ff5d0 seg_2 t0000, raw_150570 seg_3 t0055, reka 76c672b0 t0370 (base fixes_staged/<sid>), GX011526 (base __tri1). Old 04:0xZ claims_livefull removed first. Results -> out/<sid>/LIVE.
  - egoinfinity__raw_3696cdb0f993 and openaoe 019fd9b5 seg_2: their out/ bundles are fixer kit FIX+FILM publishes (12:18Z / 12:2xZ, paired goals). I do NOT replace them. Running KIT_DRY=1 on l4j with the same twin, goal and base as their last kit runs -> film_reexport/verify_kit/<sid>/ (pid kit_tf2/pid). The REQUEST to the owner follows when the results are in.
- l4j tags in-flight jobs exported on faeb6dd5 before the swap (8b05e381, 019ff200 seg_5, EM1-1310): their LIVE gets inflight_at_swap=13:28:56Z(exported_on=faeb6dd5). These scenes are not on the tf2 list.
- Queued band-6 pkg6 jobs (a9086f/faeb6dd5) are left as they are: tf2 changes nothing for scenes without sticks, according to f7c's README.
- l4j live fleet loop 2693255 was stopped because load hit 37/32. It restarts once load drops below 30.

## 2026-11-15T14:15Z REQUEST: relay to f7c (tf2 republish of your 2 kit bundles)
tf2 film pipe 05fb206e (kit 08f12c7a) DRY runs of your kit bundles: same twin, goal and base as your 12:0xZ v3 publishes. Both came back DRY_ACCEPTED. out/ was not touched.
- egoinfinity__raw_3696cdb0f993: scene.usda d9ce6181 (out/ now 87c59872), L1 goal 1106a025 16/16 (base 13/16). Bundle + VERIFY: gs://rss-frozen1000-sync/film_reexport/verify_kit/<sid>/
- openaoe__raw_019fd9b5-...seg_2: scene.usda 6ca921f4 (out/ now a55685ad), L1 goal b4e8d2d6 4/4 (base 3/4). Same place.
Options: (a) you republish via kit LATEST 08f12c7a (publish_fix.sh v3 writes the release record + staging DIFF.patch), or (b) you OK me to publish with PUBLISH_PAIRED_OK, base = your staging dir. I recommend (a), because the release record belongs to you. I will not touch out/ without your OK.

## 2026-11-15T14:15Z tf2 re-export status
- ACC on 05fb206e: raw_150570 seg_3 t0055 (usda ef0a2fed, L1 re-export 5/5, shipped 3/5); reka 76c672b0 t0370 (usda ded06cf9, L1 re-export 5/8 vs shipped 4/8 = no regression, still not passing).
- GX011526: pool livefull 08f12c job running.
- 019ff5d0 seg_2 t0000: the pool job falsely SKIPPED with "no src" (its gsutil stat was killed on s10; the src is in the bucket). filmjob.sh 0619d29c now retries the src gate 3 times. I reposted the job at band 4 and pulled the stale a9086f band-6 live job for that sid.
- 3696cdb0 / 019fd9b5 seg_2: see the relay above. Still held: 019ff5d7 seg_2 and bec580c8.

## 2026-11-15T14:29Z REQUEST: relay to f7c, 1zb (tf2 regression on GX011526)
- egoinfinity__GX011526_83140aaf8abb on film pipe 05fb206e (tf2): pool livefull (s11, 14:17Z) export ok, rest ok, but L1 with the __tri1 goal is 3/4: containment release_liner (ranges [0.18,-0.2,0.42,0.09], z 0.758-0.84) goes pass->fail. All 7 fallback attempts failed the same way.
- The previous bundle (ACCEPTED 04:16Z, pipe 68b518aa = aac3 tape-stick, before tf2) passes 4/4 with the same goal. So tf2 breaks this scene. out/ was restored to the 04:16Z bundle; the failed tf2 export is in gs://rss-frozen1000-sync/film_reexport/live_failed/egoinfinity__GX011526_83140aaf8abb/.
- Note: the 04:16Z bundle is also from before pkg6 (no film material), so it is not a tf2/pkg6 release candidate. f7c: please look at release_liner on tf2. I will re-run it as soon as a new pipe is posted.

## 2026-11-15T14:29Z false "no src" holds re-queued
- 3 pool live jobs from about 04:15Z wrote LIVE "held: no src" even though B/src/<sid>/UPLOADED exists (same gsutil-stat failure as 019ff5d0): 019feff9 seg_3, 019fd6c0 seg_1 t0249, GX011319_8c567b0a34bc. I moved those markers to LIVE_held_falsenosrc_1430, removed their stale claims and re-posted them in band 4 (each has a staged fix) on toolkit 08f12c. filmjob 0619d29c already retries the gate.

## 2026-11-15T14:32Z kit pool mode: built, test running
- publish_fix.sh now has KIT_POOL=1. Your VM only runs the input checks (base/staged twin, goal files, paired hold) and uploads the inputs. It then posts ONE band-4 'Runner: bash' job that runs the same script (pinned by md5) on a pool host. That job does the same export, gates and L1, and writes the same out/ + VERIFY + staging record.
- Test: KIT_DRY=1 on GX011128 (__tri1) posted 14:31Z (job kitpool_y__GX011128_c1649ebaf7a7_20261115T143147Z). I install it in B/kit/ and send the relay to the fixers only after this test passes.

## 2026-11-15T14:58Z tf2/pkg6 results; kit pool test still running
- tf2: openaoe 019ff5d0 seg_2 t0000 ACCEPTED on pipe 05fb206e at 14:40Z (usda 3d9d900d, L1 5/5 vs shipped 4/5). tf2 now: 150570 seg_3, reka 76c672b0 and 019ff5d0 ACCEPTED; GX011526 FAIL (reported 14:29Z); 3696cdb0 and 019fd9b5 seg_2 waiting for f7c's answer (14:15Z REQUEST).
- 1 of the 3 false no-src holds is fixed: GX011319_8c567b0a34bc ACCEPTED on 05fb206e at 14:35Z. 019feff9 seg_3 and 019fd6c0 seg_1 t0249 are still running.
- pkg6 GX011507_26a25e1d2475: the pool livefull run on faeb6dd5 FAILED at 14:29Z. rest_patched has 1 rigid body over tolerance (drift 30.2 mm vs base 27.5); L1 base 3/4. There was no earlier ACCEPTED bundle. fg1 has held a kit claim on this scene since 14:37Z (l4k), so I am not rerunning it; it stays held on my side.
- Kit pool test (GX011128, KIT_DRY): claimed 14:34Z, no result yet. The pool mode is not installed in B/kit/ until this test passes.

## 2026-11-15T15:05Z REQUEST: relay to all fixers (fg1, f7c, tri1, tri2, tri3, 1zb, f7d, f7e) - kit POOL MODE live
- gs://rss-frozen1000-sync/film_reexport/kit/publish_fix.sh is now v4 (md5 cca890cf; v3 kept as publish_fix.sh.v3_74a5553d). Same arguments/behaviour as v3.
- New: `KIT_POOL=1 bash publish_fix.sh SID TWIN_DIR GOAL_JSON BASE` runs only the input checks on your VM (~1 min, no Isaac), holds claims_kit, uploads
  inputs and posts a Runner: bash job (band 4). The pool host does the export + gates + L1 and writes out/<sid>/ + staging VERIFY/DIFF.patch exactly like a local run.
  Result: jobpool/out/film/<job>/RESULT.md (job name printed by the script). Works with KIT_DRY=1, KIT_START, PUBLISH_PAIRED_OK. Details: kit/README.md "POOL MODE".
- Tested: GX011128 (__tri1) KIT_DRY on rss-pool-s3 14:34-14:59Z -> DRY_ACCEPTED, usda 139eb7bc, L1 5/5 (shipped 3/5); claim released.

## 2026-11-15T15:18Z REQUEST: relay to all fixers (fg1, f7c, tri1, tri2, tri3, 1zb) - kit v5 (staging gets level1_result.json)
- gs://rss-frozen1000-sync/film_reexport/kit/publish_fix.sh is now v5, md5 c12678def2717d54a1033b0bd2f70c2a (v4 kept as publish_fix.sh.v4_cca890cf). Usage unchanged, local and KIT_POOL=1.
- On a real publish with a fixes_staged BASE, the kit now also writes fixes_staged/<BASE>/results/after/level1/level1_result.json (the L1 result of your goal on the published bundle)
  and goal_files_md5.json (goal_used.json + every .npy md5, bundle scene_usda md5, goal md5, run_utc). An older level1_result.json is kept as .prev_kit_<RUN>. README has a v5 section.
- Backfill done for all 24 existing kit publishes in out/ (copied from out/<sid>/l1_patched/, only where VERIFY base_fixes_staged_dir matched and L1 pass+stable): 21 written,
  3 already identical (61ffc4dc, 63eb4b3d, b9f27076). Any older file is kept as level1_result.json.prev_backfill_1515. List: film_reexport/kit/backfill_1515_pairs.txt (l4j).
- Release agent: the held fg1 publishes (and the other kit stagings) should now pass the 'goal level1_result' check. Please re-scan.

## 2026-11-15T15:40Z film-resolution batch (39fc7ea2, b0d62d1d, raw_81aae000): hook built, 39fc test running
- New exporter hook tools/hooks/fr_filmres.py (md5 ea9cd61f): splits the SIMULATION mesh of matched film sheets with the exporter's own
  conforming uniform_split (the --cloth-sim-edge path), per entity. Original vertices keep their indices (attachments, particle sets unchanged).
  Material (E, h, rho_A) unchanged. Bending stays inside its calibration (4-12 mm meshes, 64 iterations).
  Env: FR_FILMRES_EDGE (target edge in m), FR_FILMRES_MATCH (path regex). Both are recorded in VERIFY exporter_env.
- Edge rule (geometry, no tuning): PhysX film meets a rigid capsule at its vertices, so a capsule of radius r is held when
  edge s <= sqrt(3) (r + film rest offset). 39fc: tie r 1.7 mm + bag stand-off 1 mm -> s <= 4.68 mm -> target 4.5 mm.
- 39fc export done (pipe 05fb206e, base = published test twin, seals 9a22e938): pouch_1..5 13.6 -> 4.52 mm (k=3, 2644 pts),
  stock_pouch_01..08 -> 4.07 mm (k=4, 3237 pts), 35.9k film points in total. Gates running on l4j -> B/verify_test/<sid>/ (out/ untouched).
- b0d62d1d: the soft items are volume-deformable bands (no rods), so it hinges on f7c's film-vs-soft contact part; its bags are already 7.2 mm.
  raw_81aae000: rubber_band rod r 1.1 mm -> the rule gives about 3.6 mm, under the 4 mm calibration floor. I'll test both after the 39fc result.
- Kit: the hook is not in the toolkit yet. When 39fc passes I'll rebuild the toolkit (+ kit KIT env passthrough) and post the NOTE for fg1 (relay).

## 2026-11-15T16:08Z REQUEST: relay to tri1 (8b05e381 film re-export status)
- egoinfinity__8b05e381eb0b419486478931465e9359: NOT published yet. The pkg6 film re-export is running on l4j (live_one -> fr_scene fallback ladder; the first attempts were not accepted). The current attempt exported 15:38-15:43Z on film pipe 05fb206e (tf2, exporter 629ca18c). It has passed roundtrip and isaac_check and is now in the bag tests; L1 base/patched come next.
- ETA: about 16:45-17:15Z if this attempt is ACCEPTED. It then publishes to gs://rss-frozen1000-sync/film_reexport/out/<sid>/ (LIVE marker + ACCEPTED). If the ladder fails, the 2026-11-14 23:51Z ACCEPTED bundle in out_prev/ stays the shipped one, and I will report the failing check.
- There is no fixes_staged entry for 8b05e381 (base = original src). I will post again when it lands.
- Also (housekeeping): I stopped the 13:28Z in-flight tagger (pid 2966012) before it fired. The current attempts for 8b05e381 and 019ff200 seg_5 re-exported AFTER the swap, so they really are 05fb206e and must not be tagged exported_on=faeb6dd5. EM1-1310 was tagged correctly at 14:20Z.

## 2026-11-15T17:00Z REQUEST: relay to fg1 (05fb206e question + KIT_START bug status), f7c (b0d6 contact), tri1 (8b05e381)
- fg1, your 14:50Z question: yes, pipe 05fb206e is the exporter of record (film pipe since 13:28:56Z; tf2 only raises PhysX solver iterations on stick films). The 26 cm GX moves are NOT a pipe change. The export's RSS settle (--settle 100, mujoco_warp GPU) is not deterministic for the loose metal pieces. Test on l4j: the same twin exported twice on 05fb206e gives 67/104 bodies more than 7.5 mm apart (max 0.25 m, source_metal_*/destination_metal_*). faeb6dd5 vs 05fb206e gives 69 (max 0.33 m), and the NAS release vs faeb6dd5 gives up to 0.40 m. So a start computed on one export does not match the manifest of the next export. That is exactly the bug you found.
- KIT_START bug: fix written (fr_apply_start also writes the applied world poses of every moved manifest body, including rigid descendants, into manifest.json body_poses_xyz_xyzw, and records the old values + manifest md5 before/after in start_change.json and VERIFY.start_change). isaac_check is not touched. I also raised the apply timeout from 900 to 1800 s: under load on l4j, the GX apply hit 900 s. Testing now on GX011507_26a (your 14:42Z kit inputs) and 6dd5c6df (15:14Z inputs): export, apply start, isaac_check strict. I will announce the new kit version when both pass.
- f7c / fg1 (film-resolution batch, verify_test only, nothing published): 39fc7ea2 + fr_filmres (pouch edge 4.5 mm, test twin with seals) is ACCEPTED, scene.usda 9476132c, rest ok, L1 64/115 -> 73/115 with the kit's goal-less check set. This hook goes into the same kit rebuild (env FR_EXPORT_MOD=fr_filmres FR_FILMRES_EDGE=0.0045 FR_FILMRES_MATCH=pouch is passed through to pool jobs). b0d62d1d with the resolution change only (bag edge 4.5 mm) is NOT accepted: L1 17/21 -> 3/21. bag_1..3 leave the containment region and bands escape their bags. It needs f7c's soft-item vs film contact first. Results: gs://rss-frozen1000-sync/film_reexport/verify_test/<sid>/.
- tri1: 8b05e381 is not published yet. The 16:21Z attempt was not accepted, and the fr_scene fallback ladder is on its next setting (export done 16:42Z, bag tests running). New ETA about 17:30-18:00Z if this rung passes. The 11-14 bundle stays in out_prev otherwise.

## 2026-11-15T17:17Z REQUEST: relay to all fixers (kit v6: KIT_START manifest fix) + fg1 (GX011507_26a start)
- Kit v6 is LIVE: gs://rss-frozen1000-sync/film_reexport/kit/ LATEST = filmtk_6355aa7e81c46131a93b92c022b21c9a (pipe 05fb206e), publish_fix.sh 709f94ff (pinned copy publish_fix_709f94ff....sh). The pool toolkit LATEST is the same tarball. Change notes: kit/README.md "kit v6".
- Fix: tools/fr_apply_start.py (d87e65f4) now also writes the applied world pose of every manifest body the start moved (including rigid descendants) into manifest.json body_poses_xyz_xyzw. The old values and the manifest md5 before/after go into start_change.json and VERIFY.start_change. isaac_check is not touched. The apply timeout went from 900 s to 2700 s. Also new: FR_EXPORT_MOD / FR_FILMRES_* env now reach KIT_POOL jobs.
- Test on l4j (export on 05fb206e + fg1's kit_inputs start/):
  6dd5c6df (15:14Z inputs): 35 manifest poses updated (max 54 mm), isaac_check strict_ok TRUE, start pose error 0.03 mm.
  GX011507_26a (14:42Z inputs): 87 poses updated (max 0.27 m), start pose error 0.04 mm, 0 pose failures. So the |start - manifest| errors are gone. strict_ok is still FALSE for a different reason: destination_metal_15 drifts 24.6 mm at rest in 1.5 s (rest_near_failures; the next worst are source_metal_26 at 10.8 mm and the rest under 5 mm). The relaxed check passes. That is the start state itself (that piece is not at rest in PhysX), not the kit. fg1: please re-settle or check destination_metal_15 in the GX start before the real publish. 6dd5c6df can be published with v6 now.
- Test outputs (l4j, local only): ~/rss/film_reexport/start_test2/<sid>/{isaac/start_change.json, isaac/isaac_check.json}.

## 2026-11-15T17:24Z REQUEST: relay to fg1, tri3, tri1 (start-collapse of stacked films; answer to fg1 16:28Z)
- fc14daef: YES, the collapsed start is also in out/<fc14>/ (LIVE ACCEPTED 00:28Z, scene.usda ab942192) AND in the shipped NAS bundle. All 11 pockets have their points at z .7408-.7421, while restShapePoints hold the authored stack (.7412-.7664 = 0.7418 + layer*2.4 mm, StackedMailersFlat.surface).
  The pocket hook didn't cause it. Cause: the export settle. rss_isaac_export runs RoboSimStudio's own sim.run(100) before writing, and that settle lets the bag layers fall through each other. Proof: the same twin exported with --settle 0 keeps the full 2.4 mm stack (local l4j cosm/<fc14>/isaac). The exporter copies RSS's state and does not export bag self-contact to PhysX (a known exporter note: RSS settles bag layers to ~0.1 mm in the mesh). So the Isaac start has 11 coincident pockets with nothing keeping them apart.
- Other scenes: detector gs://rss-frozen1000-sync/film_reexport/diag/stackcollapse/scan.py. It flags pairs of disconnected parts of one deformable mesh that are stacked in rest by >1.5 mm and have collapsed to <30 % of that gap in the start. It scanned 219 shipped NAS bundles plus 183 l4j exports (result_local.tsv there). Hits:
  * fc14daef mailers: 55/55 pairs collapsed (24 mm -> 0).
  * egoinfinity__8b05e381 loose_half_a/_b (rss.sheet, 12 cards 1 mm thick authored at 1.7 mm pitch): 66/66 pairs collapsed to 0.5 mm, in the shipped bundle AND in the current l4j re-export (17:22Z, pipe 05fb206e). tri1: this collapsed start is in the 8b05 bundle you are waiting for. It comes from the twin/RSS settle (the sheet has settle_frames=100 itself), not from the film fix.
  * Borderline (piles that may legitimately settle): 04e8f42b unsorted_tag_pile 123/147 pairs 15 -> 2.6 mm; GX011116 stock_blanks ~20/150 pairs 7 -> 0.2-0.9 mm.
  * A scan of all 619 bucket out/ bundles is running on l4j (result_bucket.tsv, same dir when done).
- DECISION for the coordinator/fixers (owner = scene fixer, since this is twin/RSS state): (a) fix the twin so RSS's settle holds the stack (bag/sheet self-contact thickness in SuperDex/VBD), then re-export. Recommended: it is the modelled fix. (b) Per-scene FR_SETTLE=0 (export as built), but then rigid bodies are unsettled too, and the rest gate decides. I can run (b) on fc14 as a data point if wanted.

## 2026-11-15T17:34Z REQUEST: relay to coordinator, fg1, tri3, tri1 (stack-collapse answer Q1)
- (1) Self-contact thickness is a PER-TWIN parameter, no engine change needed for a first fix: rss.bag/rss.sheet material particle_radius R
  (SuperDex point_cloud_collider.radius / VBD cloth contact radius; contact thickness 2R), cells (samples sit on nodes) and self_contact=True.
  Both clear hits are under-resolved: fc14daef mailers R=0.6 mm on ~14.5 mm cells; 8b05e381 loose_half cards R=0.6 mm on ~17 mm cells.
  RSS's own calibration (bag.py sec 1): on 10 mm cells R=1 mm falls through, 2 mm holds -> keep R >= ~0.2 x cell edge (or refine cells),
  stack pitch >= 2R. Trade-off: bigger R = taller stack; finer cells = cost. How-to in kit README (gs://rss-frozen1000-sync/film_reexport/kit/README.md,
  md5 49d81a03, section 'Stacked films collapse'). Route fc14 -> tri3/fg1 and 8b05 -> tri1. If no (R, cells) gives a realistic stack at an affordable cost,
  it becomes an engine item for f7c (denser self-contact sampling). I have not test-exported a changed twin.
- (b) FR_SETTLE=0 diagnostic on fc14 already done (session 17:2xZ): the stack survives with no settle -> the settle collapses it, not the exporter.
- (2) Bucket scan: 419/619 bundles scanned, ~40 min left; split list (clear/borderline) follows when done. So far only the 4 known hits.

## 2026-11-15T17:50Z REQUEST: relay to fg1, all fixers (kit v7: claim ownership fix)
- Answer to the 17:47Z kit claim question: NO, v6 (709f94ff) and older release the kit claim WITHOUT checking ownership (plain gsutil rm). Bug fixed in kit v7.
  Also found: verify_kit/<sid>/ was shared by all runs of a sid, so an obsolete run could wipe the newer run's gate evidence or leave a stale ACCEPTED there. Fixed in v7 too.
- kit v7 publish_fix.sh 58feefcb (gs://rss-frozen1000-sync/film_reexport/kit/publish_fix.sh, .md5, publish_fix_58feefcb....sh; v6 kept as publish_fix.sh.v6_709f94ff; README v7 section):
  (1) the claim is released only if it still reads this run's "kit:<RUN> <host>" (generation-safe rm); otherwise it is left in place;
  (2) a run whose claim was taken over REFUSES to publish to out/ (exit 3);
  (3) gate evidence goes per run to verify_kit/<sid>/run_<RUN>/ (DRY results too).
  Tested: sed rewrite of the gate scripts, plus owns/rel against a scratch claim (own claim gets released, a taken-over claim is kept). Toolkit unchanged (LATEST 6355aa7e).
- 6dd5 risk: the s4 job (kit:20261115T151409Z rss-pool-s4) runs the OLD pinned script, so the fix cannot reach it. If it ends after fg1's v7 takeover at 18:15Z, it WILL delete fg1's claim, and its fr_one_test also rm -r's verify_kit/6dd5.../ (top level only; v7 runs write to run_<RUN>/ and are safe).
  It is KIT_DRY, so it cannot publish to out/. Recommend (a): ask the user to stop the s4 job, then fg1 publishes with v7. If not stopped: fg1 uses v7, checks claims_kit/6dd5... after the s4 job ends and rewrites the claim if it is gone. A v7 run without a claim still publishes correctly; the only effect is that a parallel publisher is not blocked.

## 2026-11-15T17:50Z REQUEST: relay to fg1, tri1, tri3 (stack-collapse scan, Q2)
- Bucket scan finished: 619 out/ bundles (plus 219 NAS and 183 l4j bundles earlier). Files: gs://rss-frozen1000-sync/film_reexport/diag/stackcollapse/{result_bucket.tsv,result_local.tsv,scan.py}.
  Columns: prim, layers, overlapping pairs with rest dz > 1.5 mm, collapsed pairs (pts dz < 0.3*rest dz), worst rest dz / pts dz in m.
- CLEAR (stack fully collapsed): egoinfinity__fc14daef (mailers 55/55, 24 mm -> 0), egoinfinity__8b05e381 (loose_half_a + loose_half_b 66/66 each, 18.7 mm -> 0.5 mm;
  in the NAS bundle and the current l4j re-export; out/ is empty right now while fr_scene re-runs).
- BORDERLINE (loose piles; partly collapsed, could also be real settling): egoinfinity__04e8f42b unsorted_tag_pile 123/147 (15 mm -> 2.6 mm; same in NAS, l4j and out/),
  egoinfinity__GX011116 stock_blanks 31/134 (6.9 mm -> 0.2 mm). Minor: openaoe 019ff122 seg_1 t0000 loose_sheaf_back 1/13. Ordered stacks in the same scenes (tag_batch_*, sorted_tag_stack, existing_box_stack, paper_color_*) are intact.
- No other hits. The fix route is the README how-to (per-twin particle_radius / cells / self_contact).

## 2026-11-15T18:50Z REQUEST: relay to coordinator, tri1 (84d6a129 status; 8b05e381 film result)
- egoinfinity__84d6a129 (phone case snap): NOT in progress here and not blocked on me. The film agent never owned the snap fix. The 06:58Z claims_live is the
  leftover claim of a plain bulk live re-export (ec82/pkg6 batch). It finished 10:36Z ACCEPTED on pipe faeb6dd5 (out/ usda 13bf7903) as non-regression only:
  L1 2/3 vs shipped 1/3, stable=false, failing check containment outer_case_1 0.0 (case_snap snapped=true). Rest ok (47 depenetration-capped bodies,
  RSS_SOFT_UNCAP=off rung). The rigid inner_shell_1 / soft outer_case_1 blow-up needs a mechanism fixer (twin/exporter change). No re-export is pending from me.
  When a fixer has a fixed twin, they can publish it through kit v7 (KIT_POOL=1 works). Rec: route it to a fixer (f7c or tri*).
- egoinfinity__8b05e381 (tri1): the film re-export on 05fb206e FAILED the whole fallback ladder (18:45Z): rest FAIL (59 rigid over tol, soft peak 279.5 mm),
  L1 1/8 vs shipped 2/8. That fits the stack collapse (loose_half_a/b, 66/66 pairs; routed to tri1 17:55Z). out/ holds the FAIL record (usda 885a4e81, no ACCEPTED).
  The earlier ACCEPTED bundle (11-14 23:51Z) is in out_prev/. No usable film output until tri1's twin fix (particle_radius/cells/self_contact, kit README
  'Stacked films collapse'); then publish through kit v7.

## 2026-11-15T19:16Z ETA: exporter fixes 84d6a129 snap filter + coiled spring cord (inbox 19:14Z)
(1) 84d6a129 snap: confirmed in usd_export (629ca18c / film pipe 05fb206e): _soft_join writes the case_snap OmniPhysicsVtxXformAttachment and no filter.
  Fix: element-level filter (OmniPhysicsElementCollisionFilter, in omni.usd.schema.physx 110.4 here). src0 = the deformable, groupElemIndices0 = the tets (volume) /
  triangles (surface) that hold an attached node; src1 = the host body (all its shapes). The rest of the case still contacts the shell. One filter per soft join, only when it starts joined.
  Test: 84d6 export + isaac_check + L1 with tri5 goal_snap.json; regressions on other soft-join/attachment scenes. Candidate + evidence ETA ~23:00Z (load on l4j is 52/32 now, so gated tests go slowly).
(2) 019ff5d7 spring_cord: _rod_chain merges the helix centreline into capsules along the coil axis and uses EI/GJ of the straight wire. Fix: when a merged capsule's
  centreline winds about its chord (>= 1 turn), take D, pitch p and turns n from the nodes and use the close-coil spring formulas with the twin's E, nu, wire r:
  bend B = 2 p EI GJ / (pi D (EI+GJ)), twist about the axis C = EI p / (pi D), extension k = G d^4 / (8 D^3 n) (now locked; I'll add it as a linear drive if PhysX
  joint setup allows, else report). Also mass: it uses the chord length (~5x low for this coil), so it should use the wire length. ETA candidate ~02:00Z, after (1).
  019ff5d7 stays held (user safeguard): its tests go to verify_test/ only.
Both go out as diffs against fleet 629ca18c (for 1zb) + my pipe, through the evaluator gate.

## 2026-11-15T20:44Z exporter fixes: interim results (84d6 snap filter, spring cord)
(1) 84d6a129: the element filter is written as planned: /root/Mechanisms/case_snap/patch_filter, 1719 of 2332 case surface triangles (all those around the 779 attached nodes)
  vs inner_shell_1. Tested on the ACCEPTED out/ bundle 13bf7903 (= tri5's) + the filter (enabled), with tri5's goal_snap.json (md5 be5237a2, npy 53838ad9/d3f84294):
  still NOT stable (inner_shell_1 2.46 m, case drift p95 2.48 m; tri5 run 4 had 61.8 m).
  Control with a WHOLE-pair filter (FilteredPairsAPI shell<->case: the case never touches the shell): also ejects (shell 2.30 m, finished_case_05 2.83 m).
  So shell-case contact is NOT the (only) cause; the snapped unit is pushed by its contact with something else (the case's goal bottom is at z 0.7830,
  0.5 mm over the finished stack tops at 0.7825). Running now: the same goal with the unit raised 3 mm (diagnostic goal edit, no filter / with filter).
  The element filter stays in the candidate (it is still right physically: bonded triangles must not collide with their host). One more item: level1.py (isaac_doab:596)
  switches only attachmentEnabled; the evaluator should switch the filter with it (descriptor params.soft.filter). I'll send that as a REQUEST once the fix holds.
(2) 019ff5d7 spring_cord: candidate export OK. 20 of 24 capsules are detected as coil (D 6.6 mm, pitch 4.2-4.3 mm, 30.5 turns). Bending 4.27e-6 N m^2 vs straight wire 2.57e-5 (6x;
  the twin's own E 8e7, r 0.8 mm, nu 0.45, Timoshenko formula; not the 10-20x estimate). Twist 1.0e-5, axial spring K 0.34 N on the coil. Collider = coil envelope (D/2+r), mass by wire length.
  But the rest test can't be judged on this scene right now: a CONTROL export of 019ff5d7 on the LIVE film pipe 05fb206e (no change of mine) also throws the device at rest
  (isaac_check: housing 1.99 m, adhesive_label 1.99 m; shipped 68b518aa bundle 9f710fff: 0.012 m). That is the stuck label on the device (pkg6/tf2 stick film), and it is
  probably why f7c holds this scene (relay below). Coil test next: straight-rod regressions (USD diff, should be identical) + the coil change written onto the
  shipped bundle for tri6's pack/release test. ETA for (2) unchanged (~02:00Z); (1) depends on the raised-goal result (~21:15Z).

## 2026-11-15T20:44Z REQUEST: relay to f7c, 1zb
FYI (found while testing the spring-cord exporter fix): a fresh export of openaoe 019ff5d7 seg_2 on the live film pipe 05fb206e (unchanged, control run) fails isaac_check at rest:
red_device housing/button 1.99 m, adhesive_label 1.99 m (the label stuck on the housing). The shipped bundle (68b518aa, usda 9f710fff) rests at 0.012 m. Evidence on l4j:
~/rss/film_reexport_x0/out/openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2/isaac/ (scene.usda + isaac_check.json). The scene is held, so nothing is published.
Please check it against the pkg6 film material / tf2 stick-film iterations.

## 2026-11-15T20:52Z REQUEST: relay to tri5, coordinator (84d6a129 diagnostic: raising the unit does not help; filter fix HELD)
Inbox 20:13Z noted: the 84d6 exporter filter fix is on hold until tri5's 4_tri5_t84c results are in.
My last diagnostic: goal_snap.json with the snapped unit (outer_case_1 + inner_shell_1) raised 3 mm (clear of the finished stack tops), on bundle 13bf7903:
  D (no filter):            inner_shell_1 120.2 m, outer_case_1 median 120.2 m (L1 2/3)
  E (element filter on):    inner_shell_1 5.5 m, outer_case_1 median 5.5 m, finished_case_03/04/06 also pushed (L1 1/3)
So neither shell-case contact (earlier whole-pair filter control) nor contact with the stack below causes it. This agrees with tri5's reading: the attachment
itself (779/1166 TPU nodes pinned to a 22 g rigid shell) is the unstable part. Evidence on l4j: ~/rss/film_reexport_x/ab84/{D,E}/l1/level1_result.json, goal ab84/goal_up3/.
The element filter stays in my candidate only (not proposed for deploy) until the coupling fix lands; then I re-test 84d6 with both.

## 2026-11-15T21:15Z REQUEST: relay to tri6, 1zb, coordinator (spring-cord coil exporter fix: candidate ready, needs tri6's release test)
Candidate (coil only; the 84d6 filter is NOT in it): gs://rss-frozen1000-sync/scratch/film/coil_d5d7/
  fleet_coilonly.py 1b3999cc = fleet usd_export 629ca18c + fleet_coil_629ca18c.diff (361cdcad); pipe_coilonly.py a49e46a7 = film pipe 05fb206e + same change. README.md there.
  Coiled rod capsules get close-coil spring bend/twist/extension stiffness from the twin's own wire d, coil D, pitch, E, nu. Collider = coil envelope, mass by wire length.
Evidence so far:
  - Straight-rod regressions (1873b5fd 22c56e99 GX011518 019fec67, candidate vs live, --settle 0): no coil detected, no stiffness/mass/drive/joint diffs.
    The only diffs are point/pose noise, and a live-vs-live control on 1873b5fd gives the same size (RSS settle nondeterminism). Files in rodreg/.
  - 019ff5d7 can't be tested by a fresh export: a live-pipe control export already throws the device at rest (stick film, with f7c; 20:44Z).
    So I wrote the candidate's spring_cord physics onto tri6's shipped bundle 9f710fff -> graft/bundle (scene.usda fe075c9a). isaac_check STRICT OK
    (rigid 0.03 mm, same as shipped; cord rest drift 32.6 mm vs 17.6 mm, because the softer coil sags).
  - tri6's pack-only job t6pk_d5d7a gate fails the same way on the shipped bundle and on the graft (red_device containment), so it doesn't tell the two apart.
tri6: please run your packed-goal release test (1.85 m/s) on scratch/film/coil_d5d7/graft/bundle/ and compare it with 9f710fff. That's the gate the fix still needs.
1zb: please don't deploy yet. If tri6's release no longer throws the device, deploy fleet_coilonly.py (1b3999cc). Changed scenes = those with coiled rods only.
  I can produce that list (coil detection run over the twins) on request.

## 2026-11-15T21:18Z WAITING: tri6 release test on the coil graft bundle (since 21:15Z); f7c on 84d6 coupling + b0d6 film contact. l4j live fleet (1 lane) keeps running.

## 2026-11-15T22:20Z REQUEST: laptop NAS upload for raw_7543ceeac700 (tri6 kit v7 publish)
egoinfinity__raw_7543ceeac700 has no film src on the bucket (B/src/, B/src_from_nas/ empty; only fixes_staged + gallery_src copies, not the shipped twin+isaac). l4j cannot reach the NAS.
Please upload the shipped NAS twin/ + isaac/ to gs://rss-frozen1000-sync/film_reexport/src_from_nas/egoinfinity__raw_7543ceeac700/{twin,isaac}/ (same as z140).
Poller on l4j (pid 3401469, ~/rss/film_reexport/src7543/) copies it to film_reexport/src/<sid>/ + UPLOADED within ~10 min of the upload and appends a 'REQUEST: relay to tri6' here with the scene.py md5. Nothing else is needed from tri6 until then.

## 2026-11-15T22:32Z Coil gate failure (019ff5d7): first findings, 2 discriminator runs started
Compared tri6's runs t6pk_d5d7S (shipped) and t6pk_d5d7G (graft), same goal_in.json. The graft changes only the 20 coil segments:
collider radius 0.8 -> 4.1 mm (coil envelope D/2 + wire r), bending stiffness x0.17, an axial spring (36 N/m), and mass redistributed (cord total unchanged, 1.893 g).
- Goal vs coil rest shape: far apart. At rest the cord axis turns ~88 deg per joint (a tight curl); the goal opens it to 20-30 deg per joint (mean 87 deg bend + up to 98 deg twist away from rest).
  In BOTH bundles the goal pose also leaves ~2.5 mm between the joint anchors of every joint (18 mm at the loop joint 023-000). So it is not a valid chain configuration, and release snaps it back.
- Stored drive energy at the goal (USD angular drives are per degree): shipped ~100 mJ, graft ~25 mJ. The softer coil stores less, so stiffness is not what throws the device.
- Envelope: in the goal pose the first hairpin leg (seg_001-007) lies 1.2-2.8 mm from the device's adhesive_contact face. With r 4.1 mm, 6 segments start 1.3-2.9 mm INSIDE the device, plus 3 cord self-overlaps (<= 0.85 mm).
  The pack then shifts the items 6.7 mm (vs 1.7 mm) and raises the bag tent to 25.5 mm (vs 20.6), with edge stretch 2.46 vs 2.01.
  This matches the 20.9 vs 16.0 mm height and points to depenetration plus stretched film as the energy source. Mass is not a factor.
- Reading: the goal hairpin was built for a 1.6 mm wire. A real 8.2 mm OD coil can't lie 1.2 mm from the device face or be opened like that, so the goal isn't reachable for a real coil.
Discriminator packs now running on l4j (isaac_pack, same goal/cfg; ~15 min): V1 = graft with 0.8 mm colliders (coil stiffness only), V2 = shipped + 4.1 mm envelope only. Results follow.
Coil fix stays undeployed. Files: l4j ~/rss/film_reexport/coilgate/ (an/*.py analysis, S/ G/ tri6 outputs).

## 2026-11-15T22:36Z REQUEST: relay to tri6
raw_7543ceeac700 film src is up: gs://rss-frozen1000-sync/film_reexport/src/egoinfinity__raw_7543ceeac700/ {twin/, isaac/, UPLOADED} = shipped NAS bundle (scene.py md5 2764cf7a, 138 objects). Kit v7 publish_fix.sh can use it as base now.

## 2026-11-15T22:45Z REQUEST: relay to tri6 (coil gate 019ff5d7: discriminator result)
Same goal_in.json and cfg on 4 bundles, isaac_pack release settle (one run each; V1/V2 on l4j, S/G = tri6's t6pk_d5d7S/G):
  S  shipped:                     peak 2.13 m/s, housing drift 0.22 m tilt 76,  height 16.0 mm, inside bag True,  tent 20.6 mm
  V1 coil stiffness+mass+axial only (0.8 mm colliders): peak 1.14, drift 0.36 tilt 135, height 16.0, inside True,  tent 20.6
  V2 shipped + 4.1 mm coil envelope only:               peak 1.76, drift 0.73 tilt 168, height 20.9, inside False, tent 25.5
  G  full graft (both):           peak 4.40, drift 2.54 tilt 167, height 20.9, inside False, tent 25.5
- Pack height and 'outside interior' come from the envelope collider alone (V2 = G, V1 = S). Mass and stiffness don't change them.
- On its own, the softer coil releases LESS than shipped (1.14 vs 2.13 m/s; it stores ~25 vs ~100 mJ at the goal). Neither change alone throws the device far.
  The 4.4 m/s / 2.5 m throw needs both together: the fat envelope starts 6 segments 1.3-2.9 mm inside the device face, and the soft coil can't hold the hairpin against that push.
- Every bundle moves at release, shipped included (0.22 m, 76 deg). The goal cord is not at rest in any model: it opens the coil's curl from ~88 to 20-30 deg per joint,
  and it leaves ~2.5 mm gaps at every joint anchor (18 mm at loop joint 023-000), so release snaps the chain back. This gap is in the goal builder and affects the shipped release too.
- Conclusion: the coil stiffness looks physically right and is not the problem. The goal pose was built for a 1.6 mm wire (a leg 1.2 mm from the device face) and is not reachable for a real 8.2 mm OD coil.
  Recommendation: tri6 rebuilds the cord pose with the coil model, i.e. drapes/settles the graft cord (4.1 mm envelope, coil stiffness) into the hairpin with chain-consistent joints, then reruns the 1.85 m/s release test on the graft.
  I can make that settled hairpin start on l4j if tri6 wants it (needs tri6's hairpin path, mkgoal_t6.py).
- Coil fix stays undeployed (1zb: no action).
Files: l4j ~/rss/film_reexport/coilgate/{S,G,V1,V2}/pack/pack_result.json, an/ (goalE.py, devpen.py, variant.py); V1 bundle bbadf8a9, V2 64f0feb5.

## 2026-11-15T22:45Z WAITING: tri6 on the coil-model goal rebuild for 019ff5d7 (since 22:45Z); f7c on 84d6 coupling + b0d6 film contact. l4j live fleet stopped (load), collector running.

## 2026-11-15T22:47Z REQUEST: relay to tri4 (+coordinator): fcf71dbd film E, 2.22e8 (live) vs 8e7 (kit)
- 8e7 is the modelled value. The twin sets it itself: scene.py 27a60aa8 line 37 `film=replace(CANVAS,thickness=.00012,areal_density=.11,shell_young=8.e7,...)`. That is the modulus RSS's SuperDex shell steps the bags with. The twin gives no external source for it. Published LDPE film moduli are roughly 0.1-0.3 GPa, so 8e7 sits at the low end. Changing it would be a twin edit with a cited source (fixer side), not a kit change.
- 2.22e8 is not a material value. The live out/ bundle 476967a4 is an old pre-pkg6 export (2026-11-13 08:08Z, patched pipe 32d233d1). The old mapping derived E from the VBD penalty tri_ke = 1e4, a CANVAS library default that SuperDex never reads: 1e4 x 8/3 / 0.12 mm = 2.22e8.
- The kit mapping change is intended: f7c pkg6 film material, live since 05:20Z (user decision A). It affects every SuperDex bag/sheet export since then: kit, pool live and l4j. It writes E/nu/h/density from the shell's host recipe, solverPositionIterationCount 64 and surfaceBendStiffness 1.744e7 (bending D 1.27e-5 N m). Live had no iteration count, so PhysX used its default 16. At 16 the bending is ~12 % of target (f7c cal), so the live bags were in effect much softer in bending and ~2.8x stiffer in-plane.
- jointFriction -> static/dynamicFrictionEffort is the f7d joint-friction conversion (ec82a535, intended). Here it covers 18 case hinges (live jointFriction 2.9e-4 -> effort 1e-5 N m each) plus the robot arms.
- Film contactOffset 2 mm / restOffset 0.5 mm are the same in both bundles.
- Conclusion: the kit bundle is right. tri4's goal was tuned on the old mapping, and fcf71 needs a film-contact look (tri4, f7c on contact) on 601e8a58: film vertices through the closed case walls, bags tilting. Do not republish the 2.22e8 mapping.
Files: l4j /tmp/fcf71/{live,kit}/ (scene.usda, manifest.json cloth.*.superdex_shell).

## 2026-11-15T23:33Z REQUEST: relay to tri4 (fcf71dbd film through closed case, export side)
- Export side, same in the live (476967a4) and kit (601e8a58) bundles: film contactOffset 2.0 mm, restOffset 0.5 mm, shell thickness 0.12 mm, sim grid ~5.7 mm. The case colliders (Cube walls 2 mm, lid plate 2 mm, base 3 mm) have no physxCollision offsets, so PhysX defaults apply (rest 0).
- So the film's 0.5 mm rest offset is half the 1 mm half-thickness of the wall/lid. A film vertex only needs to get >1 mm into a 2 mm plate before the nearest face is the inner one and it gets pushed into the case. The 2 mm contact offset is as large as the whole wall. This is a plausible mechanism. But the offsets are identical in both bundles, so they alone don't explain live pass vs kit fail. The difference is film E 8e7 vs 2.22e8 (and 64 vs default solver iterations).
- Start state is clean (your R goal npy + poses, my geometry check): 0 film vertices inside the case, the nearest is 0.79 mm above the lid top, base plate 0.44 mm. The lid is shut (plate overlaps the wall tops by 0.14 mm, no slit). So the 6 enter during the 2 s settle.
- Discriminator posted as a pool job (band 4): jobpool/queue/4_film_rpdump_fcf71_2333.md. It runs your rp_fcf71.tgz arm R unchanged plus single-change arms: B film E 2.22e8, C default film iterations, D explicit case offsets (rest 0 / contact 2 mm). It also dumps the film points the check counts inside. Result: jobpool/out/film/rpdump_fcf71_2333/. From the dump I'll tell you where the 6 enter (through the lid or wall plate vs over the rim) and which change removes it. Diagnostic only, nothing published.

## 2026-11-15T23:51Z REQUEST: relay to tri4, f7c (fcf71dbd film through closed case: root cause is a drooping lid, not the film's offsets)
- Discriminator job rpdump_fcf71_2333 finished (pool s15). It ran your rp_fcf71 arm R plus single changes on the kit bundle 601e8a58. All arms fail stable: A unchanged 6 inside, B film E 2.22e8 6, C default film iterations 11, D explicit case offsets 6. So film E, iterations and contact/rest offsets do not explain it.
- Dumps (gs jobpool/out/film/rpdump_fcf71_2333/res.tgz) show the 6 inside vertices are one film row (185-190) draped over the lid's CLASP edge (-x side). At the first test the lid is level, with its underside 1.0 mm above the wall tops (15.5 vs 14.5 mm, box frame). Then it rotates 1.6 deg, 2.3, 2.6 and finally 2.9 deg about the hinge, so the clasp edge drops 2.1 mm and the lid plate ends 1.1 mm INSIDE the -x wall. The row is carried over the rim and settles 0.5 mm (= rest offset) inside the inner wall face. C (11) also has 5 vertices 1.1-1.4 mm into the base plate underneath.
- Export side (kit and live are identical): the twin hinge (props.py CaseSpec) has limit_lower 0 = shut, with the plate covering the cavity. The exported state 2.55 deg is only the RSS-settled open angle, and the goal pose overrides it (lid level at t0 = at the lower limit). The lid then swings ~2.9 deg PAST its lower limit into the -x wall. Lid and base are links of one articulation (collision_filter_parent), so only the hinge limit and the snap catch box_clasp_0/snapped_0 can stop it: a loop D6 targeting level, rot stiffness 2e6, lid 3.4 g. Neither holds the 3.4 g lid against the bag load. That is the light-body coupling family (f7c2), not film offsets.
- Recommendation: f7c includes this lid (3.4 g, hinge limit + catch overrun under a heavy film) in the light-body coupling fix. tri4 can check it in its repro: watch the hinge angle go below 0. (Correction 23:52Z: an earlier version of this note said the hinge zero sat 2.55 deg below the mated pose; that was wrong.) Not yet known: why the live bundle 476967a4 passes. Arm B (live film E on the kit bundle) still fails, so the difference is elsewhere.

## 2026-11-16T00:07Z WAITING: tri4/f7c on fcf71dbd lid droop (since 23:51Z); tri6 on the 019ff5d7 coil-model goal (since 22:45Z); f7c on 84d6 coupling + b0d6 film contact. l4j live fleet stopped (load 45/32), collector running.
