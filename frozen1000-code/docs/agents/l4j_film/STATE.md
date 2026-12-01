# film agent STATE (VM agent on rss-fix-l4j). Handover doc: ~/rss/film_reexport/STATE_film.md (read it; this file = deltas)
## PIPE (current): film pipe md5 05fb206e = shared usd_export 629ca18c (tf2 stick-film iterations v2) + soft_contact.patch (unchanged, bak_1330). Swapped 13:28:56Z. Toolkit/kit LATEST 08f12c7a. Older md5s are history.
## Session 1 (2026-11-14 ~08:25-09:00Z)
- inbox.md empty (nothing handled).
- Screw batch 08:35Z: done 48/187, all 48 ACCEPTED, FAIL 0, claims 60, NASCOPY uploads 76/114 (laptop nas_upload.sh still going).
  Count cmd (local): see ~/rss/film_reexport/tools/screw_count.sh
- No new shared usd_export deploy (ledger last 07:03Z crease.py/crease_runtime.py; pipe already contains them). 7c film fix NOT deployed
  -> 91ab9c25, raw_88898040 still parked.
- 0ebed0ea: fixes_staged entry is old (2026-11-13 01:34Z), no new staged twin / VERIFY request -> waiting.
- 019fd5ca seg_2 (openaoe__raw_019fd5ca-ad84-...seg_2): out/ holds ACCEPTED (status 16:24Z 11-13, sleeves visual-only).
  Bucket fixer1n/<sid>/ (00:36Z, pipe 6927dc60, flat): unsupported {} (BagSpec gone) but rest_ok False (packed_band_4 ~9.7 mm), L1 2/5.
  Third real-film run started on l4j: tools/fr_one_test.sh (= fr_one.sh but uploads to B/verify_test/<sid>/ NOT out/, so the ACCEPTED
  out/ bundle is untouched) FR_EXPORT_MOD=fr_skinsurface, pid in logs/fr_one_test_019fd5ca.pid, log logs/<sid>/ + logs/fr_one_test_019fd5ca.out.
  If ACCEPTED: REQUEST coordinator (owner? paired goal?) before copying into out/.
- Collector ported: ~/rss/film_reexport/collect/collect_vm.sh (writes collect/*.csv, uploads to B/status_csv/). Loop collect/collect_loop.sh
  every 15 min, pid in collect/collect_loop.pid (2862792), last output collect/collect_last.out. Fixed KeyError per_scene_attempts.
- Local tools/ is a subset of laptop_copy/tools (copied hooks/fr_loosetape.py). sweep_loosetape/backfill outputs live on l4g -> REQUEST.
## Waiting on
- coordinator: stuck=False tape list from l4g sweep_loosetape.tsv; 019fd5ca owner; stop laptop collector when happy with VM one.
- 019fd5ca run1 FAILED VERIFY: l4j's tools/hooks/fr_skinsurface.py was a STALE version (4e33f707, no entity.surface() rebuild) ->
  sleeves stayed visual-only (9 BagSpec) and rest FAIL (packed_charm_2 50.7 mm). Installed laptop_copy version 57c3b7a5; run2 started
  09:15Z (pid logs/fr_one_test_019fd5ca.pid), run1 logs in logs/<sid>.run1_stalehook. Stale hook only on l4j? other VMs unknown.
- 09:20Z OUT: REQUEST l4g sweep_loosetape.tsv + backfill_base.out copied to B/diag/; told coordinator laptop collector can stop.
- 09:41Z rebased l4j pipe on shared e967b220 (crease, deployed 08:48Z) -> patched 73c4e201. REQUESTED rebase on other VMs (OUT 09:42Z).
- 09:38Z screw: done 134/187 (133 ACC, 1 FAIL egoinfinity__Video_8417143fb058 L1 stability, no prev), uploads 114/114.
- 019fd5ca run2 (good hook): sleeves OK, rest FAIL packed_charm_0 33 mm, L1 2/5 = base. Logs logs/<sid>.run2_hookok.
  09:38Z started tools/fr_scene_test.sh (fallback ladder, uploads to B/verify_test/<sid>/) FR_EXPORT_MOD=fr_skinsurface,
  pid logs/fr_scene_test_019fd5ca.pid, output logs/fr_scene_test_019fd5ca.out. Next session: read result in B/verify_test/<sid>/status.json.
## Next session
- tools/screw_count.sh; report in OUT every ~2 h (last 09:42Z). When 187 done: tell fixer 1zb (via OUT REQUEST to coordinator).
- check fr_scene_test result for 019fd5ca; check inbox; check ledger for new usd_export -> tools/rebase_pipe.sh here + REQUEST others.
- check diag/ for sweep_loosetape.tsv (REQUESTED 09:20Z).
## Session 2 (2026-11-14 09:41-10:00Z)
- inbox handled: 08:49Z (crease rebase + re-exports) and 09:02Z (f7c candidate staging; collector confirm) -> OUT 10:00Z.
- screw 09:50Z: done 139/187 (138 ACC, 1 FAIL). Last progress report 09:42Z -> next ~11:45Z.
- CREASE: tools/crease_one.sh (md5 1965aab6; = screw_one with CREASE marker, crease_failed/, wait_crease.txt, crease_attrs=grep -c rss:crease).
  GX011116 running standalone (pid logs/crease_one_GX011116.pid). Fleet q_crease.txt (192) 2 lanes, pid ~/rss/film_reexport/fleet_crease.pid
  (3570979), log fleet_crease.log. wait_crease.txt = 16 paired paper scenes (held). diag_paper/crease_later_screwq.txt = 19 paper scenes
  in the screw queue -> append to q_crease after screw batch, skip ones whose SCREW marker says pipe=73c4e201 (already crease).
  Paper list derivation: diag_paper/paper_sids2.txt (228, PaperSpec|rss.paper( in src twin). Copies in B/tools_dist/, B/diag/.
  raw_7543ceeac700 has no src/ -> REQUESTED NAS upload.
- F7C STAGING: tree ~/rss/film_reexport_f7c (pipe usd_export = candidate 982bc553, tools sed'ed: R=film_reexport_f7c, uploads to
  B/stage_f7c/<sid>/), queue tools/q_f7c.txt (16; 0ebed0ea no src -> REQUESTED), claims_f7c, pid film_reexport_f7c/fleet_f7c.pid (3590470).
  Caveat reported: candidate base 6927dc60 (pre split-weld/crease) -> recommended f7c rebase on 73c4e201; restage if a new candidate comes.
- 019fd5ca fr_scene_test still running (pid 3352983) -> result in B/verify_test/<sid>/status.json.
## Next session
- screw_count.sh + report; crease fleet progress: gsutil cat B/out/<sid>/CREASE for q_crease sids; list ACCEPTED crease bundles (sid + md5) for release in OUT.
- check src/egoinfinity__raw_7543ceeac700/UPLOADED and src/eval_2__0ebed0ea.../UPLOADED; queue them (crease / f7c).
- check B/stage_f7c/ results; scratch/f7c/candidate for a rebased version; ledger for new deploys (rebase_pipe.sh).
- load: keep < 38 (32 cores). 10:00Z load ~11.
## Session 3 (2026-11-14 10:01-10:08Z)
- inbox: nothing new. GX011116 crease ACCEPTED (out/ 09:53Z) -> OUT 10:08Z. crease lines so far: logs/crease_*.line (4).
- screw 151/187 (149 ACC, 2 FAIL). fleets crease 3570979 / f7c 3590470 / collector 2862792 / 019fd5ca scene_test 3352983 all alive.
- verify_test/019fd5ca status.json not yet present. f7c candidate unchanged (09:03Z).
## Next session: same list as session 2; progress report due ~11:45Z.
## Session 4 (2026-11-14 10:18-10:22Z)
- inbox: nothing new. screw 163/187 (160 ACC, 3 FAIL). crease q_crease: 2/192 ACCEPTED (out/*/CREASE), 0 crease_failed. f7c staging: 1/16 status
  (bec580c8 export ok, rest ok). Candidate unchanged (09:03Z). 019fd5ca scene_test still running (no status.json). No src UPLOADED for 7543/0ebed0ea.
- All PIDs alive (2862792, 3570979, 3590470, 3352983). load ~17/32. No OUT entry (nothing new; report due ~11:45Z).
## Next session: same list as session 2; progress report due ~11:45Z.
## Session 5 (2026-11-14 10:35-10:38Z)
- inbox: nothing new. screw 168/187 (164 ACC, 4 FAIL). crease: 7 out/*/CREASE ACCEPTED, 0 crease_failed. f7c staging: 1 status (unchanged).
- Candidate unchanged (09:03Z). 019fd5ca scene_test still running (no status.json). No src UPLOADED for 7543/0ebed0ea.
- All PIDs alive (2862792, 3570979, 3590470, 3352983). load ~15/32. No OUT entry (report due ~11:45Z).
## Next session: same list as session 2; progress report due ~11:45Z (include crease ACCEPTED list sid+md5).
## Session 6 (2026-11-14 10:51-10:54Z)
- inbox: nothing new. screw 177/187 (171 ACC, 6 FAIL), claims 187. crease: 8 out/*/CREASE, 0 crease_failed. f7c staging: 1 status.
- Candidate unchanged (09:03Z). 019fd5ca scene_test alive, at L1 base/patched (logs 10:44Z), no status.json yet. No src UPLOADED for 7543/0ebed0ea.
- All PIDs alive (2862792, 3570979, 3590470, 3352983). load ~18/32. No OUT entry.
## Next session: same list as session 2; progress report due ~11:45Z (screw final counts + FAIL list, crease ACCEPTED sid+md5; when 187 done REQUEST tell fixer 1zb,
  then append diag_paper/crease_later_screwq.txt to q_crease skipping pipe=73c4e201 ones).
## Session 7 (2026-11-14 11:08-11:30Z)
- inbox: nothing new. screw 177/187 (170 ACC, 7 FAIL). crease 11/192 ACC, 0 failed. f7c 2/16 status. candidate unchanged. no src for 7543/0ebed0ea.
- 019fd5ca fr_scene_test DONE: ACCEPTED in B/verify_test/<sid>/ (rest ok, L1 2/5=base, sleeves real, no crease attrs). Added sid to
  film_reexport/tools/wait_crease.txt (crease fleet has no FR_EXPORT_MOD -> would drop sleeve fix). REQUESTED owner/pairing (OUT 11:2xZ).
  If OK: rerun fr_one/fr_scene with FR_EXPORT_MOD=fr_skinsurface on pipe 73c4e201 + crease, publish to out/ (+CREASE marker).
- Started 2nd crease fleet (2 more lanes): pid in film_reexport/fleet_crease2.pid (161673), log fleet_crease2.log. Fleet1 3570979.
- OVERLAP q_screw∩q_crease (5): wrote SCREW "ACCEPTED (via crease_one...)" for 4036c, 019fe023_seg_6, 019fe02f_t0091, 019ff3ee_t0000.
  019ff662_seg_2 crease running on l4j (screw claim l4g 07:53Z) -> write SCREW marker after its CREASE result.
  CHECK each session: for these 5, if SCREW pipe!=73c4e201 and newer than CREASE -> gsutil rm out/<sid>/CREASE (crease fleet redoes it).
- Other VMs' pipe = efc627af (no crease) confirmed in SCREW markers.
## Next session
- screw_count + overlap check above; report ~13:30Z. When screw 187 done: REQUEST tell fixer 1zb; append diag_paper/crease_later_screwq.txt
  to tools/q_crease.txt (skip pipe=73c4e201 ones). Crease list sid+crease_attrs in OUT for release. Answers to 019fd5ca REQUEST.
## Session 8 (2026-11-14 11:21-11:24Z)
- inbox: nothing new. screw 184/187 (175 ACC, 9 FAIL). Wrote SCREW marker for 019ff662_seg_2 (CREASE ACCEPTED 11:13Z, crease_attrs=12, seated_1=3).
  All 5 overlap sids now have SCREW "via crease_one" newer than CREASE (pipe 73c4e201) -> OK; keep checking that no other-VM SCREW overwrites them.
- PIDs alive: collector 2862792, crease 3570979 + 161673, f7c 3590470. load 28/32 (limit 38). No OUT entry (last 11:20Z).
## Next session: same as session 7 list; report ~13:30Z incl. the 2 new screw FAILs since 11:20Z (list from out/*/SCREW FAIL).
## Session 9 (2026-11-14 11:39-11:42Z)
- inbox: nothing new. screw 184/187 (175 ACC, 9 FAIL); remaining 3 claimed: 019ff3a2 t0035/t0157 (l4h 10:12Z), 019ff620 t0261 (l4e 10:42Z).
  If still undone at ~13:30Z (>3 h) mention as possibly stale in OUT.
- Overlap 5 sids: all SCREW = "via crease_one" pipe 73c4e201, OK. crease 14 out/*/CREASE, 0 failed. f7c 2/16. candidate unchanged (09:03Z).
  No src UPLOADED for 7543/0ebed0ea. PIDs alive (2862792, 3570979, 161673, 3590470). load 31/32 (limit 38). No OUT entry.
## Next session: same as session 7 list; report ~13:30Z.
## Session 10 (2026-11-14 11:56-12:00Z)
- inbox: nothing new. screw 184/187 (175 ACC, 9 FAIL), same 3 outstanding claims. crease 14 out/*/CREASE, 0 failed (4 lanes active, logs 11:48Z).
- f7c 2/16, candidate unchanged (09:03Z). Ledger: no new usd_export since e967b220 (last 09:40Z isaac level1.py). No src UPLOADED 7543/0ebed0ea, no diag sweep files.
- Overlap 5 sids SCREW still "via crease_one" OK. PIDs alive (2862792, 3570979, 161673, 3590470). load 32/32 (limit 38). No OUT entry.
## Next session: same as session 7 list; report ~13:30Z (flag the 3 screw claims >3 h old as possibly stale).
## Session 11 (2026-11-14 12:13-12:16Z)
- inbox: nothing new. screw 184/187 (175 ACC, 9 FAIL), same 3 outstanding claims. crease 15 out/*/CREASE, 0 failed. f7c 4/16 status.
- Candidate unchanged (09:03Z). Ledger: no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no diag sweep files.
- Overlap 5 sids SCREW still "via crease_one" OK. PIDs alive (2862792, 3570979, 161673, 3590470). load 20/32. No OUT entry.
## Next session: same as session 7 list; report ~13:30Z (flag the 3 screw claims >3 h old as possibly stale).
## Session 12 (2026-11-14 12:31-12:35Z)
- inbox: nothing new. screw 185/187 (176 ACC, 9 FAIL); outstanding claims: 019ff3a2 seg_3 t0157 (l4h 10:12Z), 019ff620 seg_1 t0261 (l4e 10:42Z).
- crease 15 out/*/CREASE, 0 failed. f7c 4/16. Candidate unchanged (09:03Z). Ledger: no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no diag sweep files.
- Overlap 5 sids SCREW still "via crease_one" OK. PIDs alive (2862792, 3570979, 161673, 3590470). load 20/32. No OUT entry.
- NOTE: bucket prefix B=gs://rss-frozen1000-sync/film_reexport (ledger is gs://rss-frozen1000-sync/deploy/ledger/).
## Next session: same as session 7 list; report ~13:30Z (flag the 2 screw claims >3 h old as possibly stale).
## Session 13 (2026-11-14 12:48-12:58Z)
- inbox: nothing new. screw 186/187 (177 ACC, 9 FAIL; new FAIL 019fdeed t0070, reka 46e2faf5 t0009). Last open: 019ff620 seg_1 t0261 (l4e 10:42Z; auto-takeover 14:42Z).
- crease 17 ACC, 0 failed, 22 claims; rate ~5/h -> ~35 h left; OUT 12:5xZ recommends other VMs run crease lanes (coordinator decision).
- f7c 5/16, candidate unchanged. Ledger no new deploy since 09:40Z. Overlap 5 sids OK. PIDs alive (2862792, 3570979, 161673, 3590470). load 29/32.
- TIP: fetch markers with xargs -P8 (serial gsutil cat over 186 sids times out).
## Next session: when 019ff620 t0261 done -> screw 187 complete: REQUEST tell fixer 1zb + append diag_paper/crease_later_screwq.txt to q_crease
  (skip pipe=73c4e201). Next progress report ~15:00Z. Rest same as session 7 list.
## Session 14 (2026-11-14 12:55-12:57Z)
- inbox: nothing new. screw still 186/187 (019ff620 seg_1 t0261 open, l4e claim 10:42Z; auto-takeover 14:42Z). out/*/CREASE 19.
- f7c candidate unchanged (09:03Z). PIDs alive (2862792, 3570979, 161673, 3590470). load 23/32. No OUT entry (nothing new).
## Next session: same as session 13 list; progress report ~15:00Z.
## Session 15 (2026-11-14 13:11-13:14Z)
- inbox: nothing new. screw 186/187 (177 ACC, 9 FAIL), 019ff620 seg_1 t0261 still open (auto-takeover 14:42Z). crease 21 out/*/CREASE. f7c 5/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. Overlap 5 sids OK.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 15/32. No OUT entry.
## Next session: same as session 13 list; progress report ~15:00Z.
## Session 16 (2026-11-14 13:28-13:30Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 still open (auto-takeover 14:42Z). crease 24 out/*/CREASE, 0 failed. f7c 6/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files in diag/.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 18/32. No OUT entry.
## Next session: same as session 13 list; progress report ~15:00Z.
## Session 17 (2026-11-14 13:45-13:48Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 still open (auto-takeover 14:42Z). crease 27 out/*/CREASE, 0 failed. f7c 6/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. Overlap 5 sids OK.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 13/32. No OUT entry.
## Next session: same as session 13 list; progress report ~15:00Z.
## Session 18 (2026-11-14 14:01-14:04Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 still open (l4e claim 10:42Z; auto-takeover 14:42Z). crease 28 out/*/CREASE, 0 failed. f7c 6/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. Overlap 5 sids OK.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 19/32. No OUT entry.
## Next session: same as session 13 list; progress report ~15:00Z.
## Session 19 (2026-11-14 14:17-14:20Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 still open (auto-takeover 14:42Z). crease 28 out/*/CREASE, 0 failed (4 lanes busy: GX011068, GX011514, GX011518 x2). f7c 7/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files in diag/.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 10/32. No OUT entry.
## Next session: same as session 13 list; progress report ~15:00Z.
## Session 20 (2026-11-14 14:34-14:37Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 still open (l4e claim 10:42Z, no out/ files; auto-takeover 14:42Z). crease 28 out/*/CREASE, 0 failed. f7c 7/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. Overlap 5 sids OK.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 19/32. No OUT entry.
## Next session: same as session 13 list; progress report ~15:00Z (if 019ff620 t0261 not taken over after 14:42Z, flag in OUT).
## Session 21 (2026-11-14 14:51-14:55Z)
- inbox: nothing new. screw 186/187 (177 ACC, 9 FAIL); 019ff620 seg_1 t0261 taken over by l4g 14:42Z. crease 33 out/*/CREASE, 0 failed. f7c 9/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files. Overlap 5 sids OK.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 18/32. OUT progress report 14:54Z.
## Next session: same as session 13 list (when t0261 done -> 187 complete actions); next progress report ~17:00Z.
## Session 22 (2026-11-14 15:08-15:10Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 running on l4g (claim 14:42Z, no out/ yet). crease 36 out/*/CREASE, 0 failed. f7c 10/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files. 
- PIDs alive (2862792, 3570979, 161673, 3590470). load 18/32. No OUT entry.
- Overlap 5 sids SCREW still "via crease_one" OK.
## Next session: same as session 13 list (when t0261 done -> 187 complete actions); next progress report ~17:00Z.
## Session 23 (2026-11-14 15:25-15:28Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 still running on l4g (claim 14:42Z, no out/). crease 39 out/*/CREASE, 0 failed. f7c 10/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files. Overlap 5 sids OK.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 18/32. No OUT entry.
## Next session: same as session 13 list (when t0261 done -> 187 complete actions); next progress report ~17:00Z.
## Session 24 (2026-11-14 15:41-15:44Z)
- inbox: nothing new. screw 186/187, 019ff620 seg_1 t0261 running on l4g (claim 14:42Z, out/ has l1_base+l1_patched, no SCREW yet). crease 39 out/*/CREASE, 0 failed. f7c 10/16.
- Candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z. No src UPLOADED 7543/0ebed0ea, no sweep files. Overlap 5 sids OK.
- PIDs alive (2862792, 3570979, 161673, 3590470). load 26/32. No OUT entry. (fleet_crease*.log are empty by design; per-sid logs in logs/.)
## Next session: same as session 13 list (when t0261 done -> 187 complete actions); next progress report ~17:00Z.
## Session 25 (2026-11-14 15:58-16:06Z)
- inbox: nothing new. SCREW BATCH COMPLETE 187/187 (178 ACC, 9 FAIL). OUT 16:05Z: final + REQUEST notify fixer 1zb; lists in B/diag/screw_final_1605Z.txt, crease_accepted_1605Z.txt.
- Appended 17 paper sids (crease_later_screwq minus 2 already pipe=73c4e201) to tools/q_crease.txt (209 lines; backup q_crease.txt.bak_1600; copy in B/tools_dist/).
- crease 40 ACC, 0 failed. f7c 10/16, candidate unchanged. PIDs alive (2862792, 3570979, 161673, 3590470). load 19/32.
## Next session: crease progress + overlap check (5 sids + now the 17 appended: their SCREW markers will stay efc627af; CREASE marker supersedes);
  report ~18:00Z. Waiting on: 7c deploy, src 7543/0ebed0ea, sweep_loosetape.tsv, 019fd5ca answer, f7c new candidate.
## Session 26 (2026-11-14 16:16-16:19Z)
- inbox: nothing new. crease 41 out/*/CREASE, 0 failed. f7c 10/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. Overlap 5 sids OK. PIDs alive (2862792, 3570979, 161673, 3590470). load 30/32. No OUT entry.
## Next session: same as session 25 list; report ~18:00Z.
## Session 27 (2026-11-14 16:32-16:35Z)
- inbox: nothing new. crease 42 out/*/CREASE, 0 failed. f7c 11/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. Screw batch complete -> overlap overwrite risk gone. PIDs alive (2862792, 3570979, 161673, 3590470). load 19/32. No OUT entry.
## Next session: same as session 25 list; report ~18:00Z.
## Session 28 (2026-11-14 16:48-16:50Z)
- inbox: nothing new. crease 42 out/*/CREASE, 0 failed. f7c 11/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 24/32. No OUT entry.
## Next session: same as session 25 list; report ~18:00Z.
## Session 29 (2026-11-14 17:04-17:06Z)
- inbox: nothing new. crease 44 out/*/CREASE (of 209), 0 failed (~4/h). f7c 12/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 13/32. No OUT entry.
## Next session: same as session 25 list; report ~18:00Z.
## Session 30 (2026-11-14 17:20-17:22Z)
- inbox: nothing new. crease 44 out/*/CREASE (of 209), 0 failed, lanes active (logs updated <20 min). f7c 12/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 18/32. No OUT entry.
## Next session: same as session 25 list; report ~18:00Z.
## Session 31 (2026-11-14 17:35-17:37Z)
- inbox: nothing new. crease 47 out/*/CREASE (of 209), 0 failed. f7c 12/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 12/32 (peaks ~32 with 4 lanes -> no 5th lane). No OUT entry.
## Next session: same as session 25 list; progress report due ~18:00Z (crease count + rate/ETA, f7c count, still-waiting list).
## Session 32 (2026-11-14 17:51-17:54Z)
- inbox: nothing new. crease 50 out/*/CREASE (of 209), 0 failed. f7c 12/16, candidate unchanged. Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files. PIDs alive (2862792, 3570979, 161673, 3590470). load 17/32. OUT progress report 17:53Z.
## Next session: same as session 25 list; next report ~20:00Z.
## Session 33 (2026-11-14 18:07-18:09Z)
- inbox: nothing new. crease 55 out/*/CREASE (of 209), 0 failed. f7c 12/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 20/32. No OUT entry (last report 17:53Z).
## Next session: same as session 25 list; next report ~20:00Z.
## Session 34 (2026-11-14 18:23-18:25Z)
- inbox: nothing new. crease 57 out/*/CREASE (of 209), 0 failed. f7c 12/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 26/32. No OUT entry (last report 17:53Z).
## Next session: same as session 25 list; next report ~20:00Z.
## Session 35 (2026-11-14 18:38-18:40Z)
- inbox: nothing new. crease 58 out/*/CREASE (of 209), 0 failed. f7c 12/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 15/32. No OUT entry (last report 17:53Z).
## Next session: same as session 25 list; next report ~20:00Z.
## Session 36 (2026-11-14 18:54-18:56Z)
- inbox: nothing new. crease 61 out/*/CREASE (of 209), 0 failed. f7c 12/16, candidate unchanged (09:03Z). Ledger no new deploy since 09:40Z.
- No src UPLOADED 7543/0ebed0ea, no sweep files in diag/. PIDs alive (2862792, 3570979, 161673, 3590470). load 16/32. No OUT entry (last report 17:53Z).
## Next session: same as session 25 list; next report ~20:00Z.
## Session 37 (2026-11-14 18:59-19:08Z)
- inbox 18:59Z (standing rule: never idle; WAITING header once when truly nothing left) -> noted, handled.
- NEW DEPLOY 18:56Z usd_export c3dacc18 (f7d volbind = crease + bindPose) + isaac_check a81883ce. Rebased pipe 19:04:53Z -> patched c90c8a24.
  In-flight crease jobs at swap (exported on 73c4e201, marker will say c90c8a24): 019feb7b-3206 seg_1 t0000, caryx__EM1-1338, EM1-1343, EM1-1358
  -> after they finish, append " exported_on=73c4e201" to their out/<sid>/CREASE (or let them be re-done if they are volume scenes).
- VOLBIND fleet: tools/q_volbind.txt (rescaled13, all free per paired_check, diag_volbind/paired.tsv), runner tools/volbind_one.sh, marker out/<sid>/VOLBIND,
  claims_volbind, 2 lanes, pid film_reexport/fleet_volbind.pid (3371419), log fleet_volbind.log. 4 sids lack src -> REQUESTED NAS upload (OUT 19:07Z).
- crease 62 out/*/CREASE, 0 failed. f7c 12/16 (2 running: GX011507, 91ab9c25), candidate unchanged (09:03Z; now probably moot vs c3dacc18 base).
## Next session
- VOLBIND progress (gsutil cat out/<sid>/VOLBIND for q_volbind); report ACCEPTED list sid+bindpose for release when done.
- fix the 4 in-flight CREASE markers. Then 019fd5ca prep: fr_scene_test.sh FR_EXPORT_MOD=fr_skinsurface on c90c8a24 (verify_test/, not out/) once f7c lanes free load.
- Usual: crease count, f7c, src 7543/0ebed0ea, sweep files, report ~20:00Z.
## Session 38 (2026-11-14 19:06-19:12Z)
- inbox: nothing new. Volbind fleet 3371419 was sleeping (no free Isaac slot: 4 crease + 2 f7c). Stopped f7c fleet loop 3590470 (moot vs c3dacc18; OUT 19:06Z);
  its 2 in-flight jobs (GX011507, 91ab9c25) finish, then volbind takes the 2 slots. Crease fleets 3570979/161673 stay at 2+2.
- tools/fix_inflight_crease.sh (pid logs/fix_inflight_crease.pid 3384792, out logs/fix_inflight_crease.out) appends exported_on=73c4e201 to
  the 4 in-flight CREASE markers when they appear (polls 5 min, max 10 h).
## Next session
- VOLBIND progress (out/<sid>/VOLBIND for tools/q_volbind.txt); ACCEPTED list sid+bindpose for release when done. Check fix_inflight_crease.out.
- 019fd5ca prep (fr_scene_test.sh FR_EXPORT_MOD=fr_skinsurface on c90c8a24 -> verify_test/) when a slot is free after volbind.
- Usual: crease count, src 7543/0ebed0ea + 4 volbind src, sweep files, ledger; report ~20:00Z.
## Session 39 (2026-11-14 19:12-19:20Z)
- inbox 19:12Z (f7c seal strengths for 0953fb97 39fc7ea2 45867f5c 63eb4b3d c03acad4) handled = PREP: src of all 5 copied to
  film_reexport/seal_prep/src/; tools seal_apply.py (seal_prep/tools/) sets break_force [N per point] in each rss.seal(...) from a TSV
  (dry-run diff by default, --write keeps scene.py.pre_seal). Current values: 0953 1.5, 39fc 2.0, 4586 1.5, 63eb 0.8, c03a 2.0 (all points=3).
  Seals not yet in scratch/f7c/seals/. When they appear: convert to N/point, apply, upload twin to B/src/<sid>/ (backup), re-export ONLY
  after the film-material (7c) exporter is deployed (both must land together).
- crease 61 out/*/CREASE. Volbind: no VOLBIND markers yet (waiting for f7c's 2 in-flight jobs to free slots). PIDs alive (2862792, 3570979, 161673, 3371419, 3384792). load 17/32.
## Next session: check scratch/f7c/seals/; VOLBIND progress; fix_inflight_crease.out; 019fd5ca prep; usual; report ~20:00Z.
## Session 40 (2026-11-14 19:16-19:21Z)
- inbox 19:16Z (release agent) handled -> OUT 19:20Z: (1) tools/sha_backfill5.py wrote base_twin_scene_sha256 (= src twin sha; 4 goal-only fixes w/o staged_twin,
  ce2ee245 staged==src) into out/ VERIFY of de811901 449cf569 ce2ee245 3cf90ff9 85eb8669; backups film_reexport/verify_backfill_1916/.
  Root cause: fr_one.sh sets BASE_NOTE "fixed: staged_twin" whenever fixes_staged ACCEPTED exists (fixed_twin always has src scene.py); base_twin_sha.txt is right now, so no edit.
  (2) GX011068 = in-flight volbind (out_prev holds the 14:37Z crease bundle). (3) collector CSVs confirmed in B/status_csv/.
- PIDs alive (2862792, 3570979, 161673, 3371419, 3384792). load 23/32.
## Next session: same as session 39 list (seals, VOLBIND progress, fix_inflight_crease.out, 019fd5ca prep, crease count); report ~20:00Z.
## Session 41 (2026-11-14 19:22-19:31Z)
- inbox 19:22Z (job pool + self-staging) handled -> OUT 19:30Z. Posted pool jobs: queue/5_film_crease_pool_a.md, 5_film_crease_pool_b.md (fr_fleet crease 2 lanes each,
  tarball jobpool/inputs/film/crease_pool/crease_pool.tgz md5 7c3da93f, build dir /tmp/film_crease_pool; fr_fleet copy has STOP check:
  ~/rss/pool/<job>/STOP or gs://.../jobpool/inputs/film/crease_pool/STOP) and 4_film_fr019fd5ca_c90c (fr_scene_test 019fd5ca, FR_EXPORT_MOD=fr_skinsurface,
  -> verify_test/; old result copied to B/verify_test_prev_73c4e201/). Results: jobpool/out/film/<job>/RESULT.md.
- NOTE: pool tarball has a SNAPSHOT of q_crease/wait_crease; if those change or the pipe is rebased -> create the STOP object, rebuild tarball, repost.
- crease 62 ACC. 019feb7b in-flight CREASE written (pipe c90c8a24) -> fix_inflight_crease (3384792) will append. Volbind 0/13 (GX011068 running).
- Self-staging rule: fixes I make (019fd5ca) must be staged by me into fixes_staged/<dir>/ (ACCEPTED + VERIFY incl base_twin_scene_sha256 + L1) then REQUEST RELEASE.
## Next session: pool jobs claimed? (jobpool/claimed/, done/, out/film/); VOLBIND progress; seals; fix_inflight_crease.out; crease count; report ~20:00Z.
## Session 42 (2026-11-14 19:40-19:50Z)
- inbox: nothing new. Pool jobs 4_film_fr019fd5ca_c90c, 5_film_crease_pool_a/_b all CLAIMED (no RESULT yet). Posted queue/4_film_volbind_pool_a.md
  (same tarball 7c3da93f, FR_RUNNER=volbind_one.sh FR_DONE=VOLBIND FR_CLAIMS=claims_volbind, q_volbind; shares the crease_pool STOP object).
- crease 64 out/*/CREASE, 0 failed. fix_inflight_crease fixed 019feb7b, EM1-1358, EM1-1343 (EM1-1338 pending). Volbind 0/13 (claims: 58962f95, GX011068).
- No seals yet, candidate unchanged, ledger last 18:58Z. PIDs alive (2862792, 3570979, 161673, 3371419, 3384792). load 16/32.
## Next session: pool RESULTs (jobpool/out/film/), VOLBIND markers, seals, EM1-1338 fix, crease count; progress report ~20:00Z (crease, volbind, pool).
## Session 43 (2026-11-14 19:57-20:00Z)
- inbox: nothing new. crease 66 out/*/CREASE, 0 failed. Volbind 0/13 markers; claims 4 (58962f95, GX011068 on l4j; GX011145, 019fd53a seg_1 t0201 = pool volbind_pool_a).
  GX011068 on retry export (export0.log 19:54Z). All 4 pool jobs claimed, no RESULT yet. No seals, ledger last 18:58Z. EM1-1338 fix pending.
- PIDs alive (2862792, 3570979, 161673, 3371419, 3384792). load 15/32. No OUT entry (last 19:50Z covers it).
## Next session: same as session 42 list; next progress report ~21:50Z.
## Session 44 (2026-11-14 20:13-20:17Z)
- inbox: nothing new. crease 72 out/*/CREASE, 0 failed. fix_inflight_crease DONE (all 4 tagged incl EM1-1338 20:03Z; pid 3384792 exited normally).
- VOLBIND 2/13 ACCEPTED (pool l4d): GX011145_1fdd67b368b4 bindpose=8, raw_019fd53a seg_1 t0201 bindpose=1. Claims 6 (58962f95, GX011068, 019fd64b seg_3 t0172, 019fdeed seg_1 t0070 running).
- Pool: all 4 film jobs claimed, no RESULT in jobpool/out/film/ yet. No seals, ledger last 18:58Z, volbind src (02b365f2, 898c69ae, b0483a1c, +1) still missing, no 7543/0ebed0ea src, no sweep files.
- PIDs alive (2862792, 3570979, 161673, 3371419). load 16/32. No OUT entry.
## Next session: same as session 42 list (minus EM1-1338); progress report ~21:50Z (crease, volbind ACC list sid+bindpose, pool).
## Session 45 (2026-11-14 20:30-20:33Z)
- inbox: nothing new. crease 75 out/*/CREASE, 0 failed. VOLBIND 3/13 ACC (+019fd64b seg_3 t0172 bindpose=1, l4d 20:19Z); claims 7 (58962f95 at L1, GX011068 re-export on l4j; 019fdeed t0070, 019fe5b7 seg_3 t0251 pool).
- Pool: no RESULT in jobpool/out/film/ yet. No seals, candidate unchanged, ledger last 18:58Z. PIDs alive (2862792, 3570979, 161673, 3371419). load 14/32. No OUT entry.
## Next session: same as session 42 list (minus EM1-1338); progress report ~21:50Z (crease, volbind ACC list sid+bindpose, pool).
## Session 46 (2026-11-14 20:39-20:47Z)
- inbox 20:39Z (Spot pool: per-scene job template, test on one scene, then switch) handled: ~/rss/film_reexport/pooljob/{build_tk.sh,filmjob.sh,film_queue.sh,film_reexport.md}
  uploaded to jobpool/inputs/film/toolkit/ (toolkit filmtk_9f070a9ea2e041103dc373a5e0b3fc2f, LATEST) + jobpool/templates/film_reexport.md.
  TEST on l4j: pid pooljob/test.pid, output pooljob/test_volbind_test_*.out, job dir ~/rss/pool/film/<job>/, result jobpool/out/film/volbind_test_d3281a175ca_seg_1__t0265_9f070a/RESULT.md.
  If DONE -> switch: `cd ~/rss/film_reexport && awk '{print $1}' tools/q_crease.txt | grep -vxFf tools/wait_crease.txt | bash pooljob/film_queue.sh crease -` (and volbind with -p 4).
  Then post the STOP object for crease_pool_a/b (jobpool/inputs/film/crease_pool/STOP) to retire the bulk jobs (claims make it safe either way).
  REBUILD toolkit (build_tk.sh --upload) after any rebase; keep B/tools_dist/wait_{crease,volbind}.txt synced with local tools/ when they change.
- Seals arrived; applied f7c zip_inner per point to seal_prep/src twins (backups scene.py.pre_seal, values seal_prep/values_inner.tsv). DECISION in OUT 20:46Z:
  seal type for 39fc/4586/63eb unconfirmed. Do not upload until the type is confirmed and the 7c film-material exporter is deployed.
- crease 77 out/*/CREASE, volbind 4/13. PIDs alive (2862792, 3570979, 161673, 3371419). load 17/32.
## Next session: test RESULT -> switch; volbind/crease progress; seal answer; 7c deploy; report ~21:50Z.
## Session 47 (2026-11-14 20:46-20:48Z)
- inbox: nothing new. Pool template test (pid 3923275, started 20:43Z) running on l4j, no result yet. load 15/32. Nothing else actionable (all other items waiting). No OUT entry.
## Next session: same as session 46 list.
## Session 48 (2026-11-14 21:01-21:20Z)
- Pool template test DONE (volbind 019fe632 t0265 ACCEPTED). SWITCHED: 123 per-scene jobs queued (out pooljob/switch_2102.out), crease_pool STOP posted 21:19Z
  (retires bulk crease_pool_a/b + volbind_pool_a). OUT 21:20Z. l4j fleets 3570979/161673 (crease) + 3371419 (volbind) still run; collector 2862792.
- CREASE 81, VOLBIND 6 out/ markers. Ledger last 18:58Z (no 7c deploy). No seal answer yet.
## Next session: pool RESULTs in jobpool/out/film/ (FAILED ones -> look at job.log); requeue anything unclaimed+undone with film_queue.sh (it skips done/claimed/queued);
  volbind ACC list sid+bindpose for release when 13 done; seal type answer; 7c deploy; rebuild toolkit after any rebase. Report ~23:00Z.
## Session 49 (2026-11-14 21:19-21:33Z)
- inbox: nothing new. Pool volbind jobs ran the 4 no-src sids -> false FAIL in out/. Removed out/<sid>/ + claims_volbind for 02b365f2 898c69ae b0483a1c GX011127
  (copies nosrc_fail_2125/). filmjob.sh (c208084c, bak_2128) + film_queue.sh (bak_2130) now gate on B/src/<sid>/UPLOADED; uploaded to jobpool toolkit dir. OUT 21:32Z.
- When those 4 src land: `bash pooljob/film_queue.sh -p 4 volbind <sids>` (same job ids as before -> check jobpool/done/ doesn't block a re-post; else use -t or rename).
- VOLBIND 6/13 ACC, CREASE 89. PIDs alive (2862792, 3570979, 161673, 3371419). load 15/32. seals.json present (type answer for 39fc/4586/63eb still pending).
## Next session: same as session 48 list.
## Session 50 (2026-11-14 21:38-21:52Z)
- inbox: nothing new. BUG: crease_one/volbind_one wrote ACCEPTED for wait.txt (waiting_for_fix) scenes -> fixed both (bak_2145), 9b0e9e45 CREASE marker corrected
  (old false one in logs/false_crease_9b0e9e45.marker). Toolkit rebuilt+uploaded LATEST 1aa09706 (queued jobs still pin 9f070a; safe since wait.txt=only 9b0e9e45).
- Ledger 21:32Z isaac level1.py a4b32b18: no pipe rebase needed.
- 019fd5ca c90c8a24 pool run ACCEPTED -> self-staged fixes_staged/<sid>/ (ACCEPTED, VERIFY, FIX.md, results/), REQUEST RELEASE in OUT 21:50Z. out/ untouched.
- CREASE 94, VOLBIND 8/13. Pool 112 queued / 23 claimed. PIDs alive (2862792, 3570979, 161673, 3371419). load 12/32.
## Next session: pool RESULTs (FAILED -> job.log); new film_queue posts use toolkit LATEST; volbind ACC list when 13 done; seal answer; 7c deploy;
  4 volbind src + 7543/0ebed0ea src; release answer on 019fd5ca. Report ~23:30Z.
## Session 51 (2026-11-14 21:44-)
- inbox 21:44Z (Runner: bash jobs) handling: filmjob.sh now writes only ~/rss/pool/<jobid>/ (work/, tk/, job.log, RESULT.md; bak_2150), md5 2d300bfd,
  uploaded as toolkit/filmjob_<md5>.sh (pinned+md5-checked in Setup). film_queue.sh writes 'Runner: bash' + 'Result: self' (bak_2150). build_tk.sh also uploads filmjob_<md5>.sh.
  Template jobpool/templates/film_reexport.md updated. Bash-runner sim test on l4j: GX020815 crease, job crease_y__GX020815_e2f47be53cf4_1aa097
  (old queue file moved to pooljob/old_queue/), cmds pooljob/bashtest/cmds.sh, pid pooljob/bashtest/pid, out ~/rss/pool/<jobid>/job.log.
  After export passes: bash pooljob/repost_bash.sh (moves unclaimed non-bash film queue files to old_queue/, reposts with LATEST).
- DONE 22:35Z: test DONE; reposted (59 bash jobs queued, old files in pooljob/old_queue/, out pooljob/repost_2215.out). repost_bash.sh is SLOW (>10 min) -> run with nohup.
- filmjob 9cbb07ce (bak_2230): marker freshness from marker text (ls -l check gave false FAILED on Spot runners); the 59 queued jobs pin 2d300bfd (false FAILED, harmless).
  Count progress from out/ markers. New posts automatically use 9cbb07ce (film_queue computes FJ from local filmjob.sh).
- VOLBIND 6 ACC, 2 FAIL (019fdeed t0070, 019feaef seg_6 = real regressions -> f7d via OUT 22:35Z), 1 running (GX011068 l4j fr_one attempt 2), 4 no-src. CREASE 118.
- PIDs alive (2862792, 3570979, 161673, 3371419). load ~16/32.
## Next session: pool RESULTs (FAILED with 'crease: ACCEPTED' in run.out = false); requeue scenes with no marker+no claim via film_queue.sh; volbind ACC list when complete;
  seal answer; 7c deploy; src for 4 volbind + 7543/0ebed0ea; release answer 019fd5ca. Report ~00:30Z.
## Session 52 (2026-11-14 22:29-22:42Z)
- inbox 22:20Z (8c34603b felt; d69e0064 seal_05 flat mouth) + 22:25Z (cb476c1d selfcoll, 444 scenes) handled -> OUT 22:37Z, 22:40Z.
- REBASE 22:30:54Z: pipe on cb476c1d -> patched b04f5cc6. In-flight tagger tools/fix_inflight_2230.sh (pid logs/fix_inflight_2230.pid, out logs/fix_inflight_2230.out)
  tags CREASE (EM1-1368, b19caf26, e943303a, GX011100) + VOLBIND (GX011068) with inflight_at_swap=...
- SELFCOLL: runner tools/selfcoll_one.sh (marker out/<sid>/SELFCOLL; on ACC also CREASE/VOLBIND "via selfcoll_one"; skips while claims_crease/claims_volbind
  held w/o marker -> a stale crease/volbind claim blocks the scene: check). Queue tools/q_selfcoll.txt (diag_selfcoll/q_all.txt p1->p3 + GX011301 prio 9).
  Holds tools/wait_selfcoll.txt (paired from diag_selfcoll/part_0*.tsv + wait_crease + wait_volbind + d69 + 8c34) + wait.txt.
  Fleet pid fleet_selfcoll.pid (752273) 4 lanes, claims_selfcoll. Crease fleet loops 3570979/161673 KILLED (children finish). Volbind fleet 3371419 still runs.
  TODO: when paired check (8 python procs in diag_selfcoll) finishes -> regenerate wait_selfcoll.txt (same cmd: paired + wait_crease + wait_volbind + d69 + 8c34),
  upload held list to B/diag/selfcoll_held.txt, rebuild toolkit (bash pooljob/build_tk.sh --upload).
- POOL: 28 unclaimed crease queue files moved to pooljob/old_queue_selfcoll_2235/. Toolkit 5fbeecee (pipe b04f5cc6), filmjob 769dd390 has selfcoll mode.
  WAIT for coordinator confirm (vm_sync) before posting: `awk '$2>=2{print $1}' tools/q_selfcoll.txt | grep -vxFf tools/wait_selfcoll.txt | bash pooljob/film_queue.sh -p 5 selfcoll -` (nohup).
- d69e0064: hook tools/hooks/fr_flatseal.py; test run FR_EXPORT_MOD=fr_flatseal FR_FLATSEAL=seal_05 fr_scene_test.sh (pid logs/fr_scene_test_d69_flatseal.pid,
  out logs/fr_scene_test_d69_flatseal.out) -> B/verify_test/<sid>/. If ACC: check export notes (fr_flatseal gaps), self-stage fixes_staged + hand to tri2 pack6 goal
  (scratch/tri2/<sid>/; pool job or REQUEST). If seal_05 won't close: precedent -> Level 2.
- 8c34603b felt: DECISION posted (no cited E+thickness found); prep dir felt_prep/twin. Apply: tri_ke=tri_ka=E*h*3/8, thickness=h.
## Next session: d69 result; paired check -> wait_selfcoll; coordinator confirm -> post pool selfcoll; SELFCOLL progress; felt answer; usual items.
- 22:45Z tools/selfcoll_held_finish.sh (out logs/selfcoll_held_finish.out) regenerates wait_selfcoll after paired check, uploads B/diag/selfcoll_held.txt + selfcoll_paired.tsv, rebuilds toolkit.
- GX011139_a19bd67c8d4b: crease_one started ~22:34Z by a crease fleet child just after the swap (exports on b04f5cc6 = full cb476c1d). When its CREASE is ACCEPTED
  with pipe=b04f5cc6 -> copy the line to out/<sid>/SELFCOLL "(via crease_one)" so it is not redone (check its start time vs 22:30:54Z in logs/<sid>/).
## Session 53 (2026-11-14 22:38-22:42Z)
- inbox: nothing new. selfcoll_held_finish DONE 22:38Z (wait_selfcoll=30, held=31 uploaded, toolkit rebuilt). fix_inflight_2230 still tagging (pid 595267).
- GX011139 crease started 22:34Z (after swap) -> poller tools/gx011139_selfcoll.sh (pid logs/gx011139_selfcoll.pid 813905, out logs/gx011139_selfcoll.out)
  writes out/<sid>/SELFCOLL "via crease_one" when CREASE ACCEPTED pipe=b04f5cc6.
- PIDs alive: collector 2862792, selfcoll fleet 752273 (4 lanes, p1 first), volbind 3371419, d69 flatseal test 739334. load 19/32.
## Next session: d69 result (B/verify_test/<sid>/); coordinator confirm -> post pool selfcoll (cmd in session 52); SELFCOLL progress; felt answer; usual items. Report ~00:30Z.
## Session 54 (2026-11-14 22:42-22:50Z)
- inbox 22:42Z (option b: toolkit on cb476c1d, reissue FAILED_ crease/volbind, add 444 selfcoll) handled -> OUT 22:47Z. Treated as the posting go-ahead.
- Toolkit LATEST c24563fd (cb476c1d / pipe b04f5cc6). POSTING selfcoll pool jobs: film_reexport/pooljob/post_selfcoll.sh (nohup, pid pooljob/post_2245/post_selfcoll.pid,
  out pooljob/post_2245/post_selfcoll.out), p1->4_, p2->5_, p3/9->6_, skips wait_selfcoll + wait.txt. Snapshot lists in pooljob/post_2245/.
- All 54 crease-left (incl. 9 FAILED_ 1aa097) are in q_selfcoll -> no crease reissue. Volbind left: GX011068 (l4j) + 4 no-src.
- New pooljob/bump_tk.sh [--build]: rebuild toolkit + move/repost queued film jobs not on LATEST. USE after the f7e 77febf09 deploy: tools/rebase_pipe.sh -> bump_tk.sh --build.
- Killed moot f7c fleet 3590470's last job GX011507 (PIDs 2525479/2525481/153690/641249/641252). f7c staging is over.
- Removed stale l4j claims_crease for 019fe5b7 seg_3 t0251 (VOLBIND ACC). 15 crease_*_1aa097 pool jobs still running (claims_crease pool:...): selfcoll_one SKIPs
  those while held; the l4j selfcoll fleet (752273, 30 passes) catches them later. Pool selfcoll jobs that SKIPPED for that reason are not reposted -> fleet covers.
- b19caf26 crease child re-exporting post-swap (22:44Z) -> fine, selfcoll redoes it.
## Next session: post_selfcoll.out finished? (count queued); ledger for f7e 77febf09 -> rebase + bump_tk.sh --build; SELFCOLL marker count; d69 flatseal result
  (logs/fr_scene_test_d69_flatseal.out, B/verify_test/<sid>/); felt held; volbind src; report ~00:30Z.
## Session 55 (2026-11-14 22:47-22:56Z)
- inbox 22:45Z (1zb: 77febf09 live; rebuild toolkit; tri2 444 + f7e rod 21) handled -> OUT 22:53Z.
- Killed post_selfcoll (861264/861270, was posting c24563). REBASE ~22:48Z on 77febf09 -> patched 7d08262e. Toolkit LATEST 4678af07.
- f7e rod list tools/q_rod_f7e.txt (21) prepended to tools/q_selfcoll.txt as prio 0 (bak q_selfcoll.txt.bak_2255); post_selfcoll.sh now posts "0 4" first.
  diag_rod/paired.tsv: 26552dad + 3cf90ff9 paired (held via wait_selfcoll).
- Posting: pooljob/post_2250.sh (bump_tk --build + post_selfcoll), nohup pid pooljob/post_2250/pid (920725), out pooljob/post_2250/out (SLOW).
- In-flight tagger tools/fix_inflight_2249.sh (pid logs/fix_inflight_2249.pid) for SELFCOLL 6dd5c6df 8be6936c 916b2e03 91ab9c25 (started on b04f5cc6). GX011139 CREASE tagged by hand.
- NOTE: markers read pipe md5 at write time -> any marker written after a swap for a job started before it is mislabelled; always tag in-flight.
- Running: collector 2862792, selfcoll fleet 752273, volbind 3371419 (GX011068), d69 flatseal test 739334, fix_inflight_2230 595267, gx011139 poller 813905.
## Next session: post_2250/out FINISHED? count queued; SELFCOLL marker count (rods first); d69 result -> self-stage + tri2 handoff; felt held; usual. Report ~00:30Z.
## Session 56 (2026-11-14 22:53-23:01Z)
- inbox 22:52Z (ops audit, 26 stale-L1 1aa097 crease jobs) handled: list diag_audit2252/tag_sids.txt (16 DONE + 11 claimed = 26). Tagger tools/tag_1aa097.sh
  (pid logs/tag_1aa097.pid, out logs/tag_1aa097.out) adds stale_l1_1aa097 ... DO_NOT_RELEASE to CREASE, polls until no 1aa097 claims are left. 25/26 in q_selfcoll.
  019ff06c seg_3 t0000 is not in q_selfcoll: its CREASE from 22:19Z is valid. If the tagger tags it -> re-issue crease with the LATEST toolkit.
- inbox 22:53Z (z140 gladom release hold) handled: src twin md5 72a0e694 != released 5c084348 -> REQUEST laptop NAS upload (OUT 23:00Z). Added to
  tools/wait_selfcoll.txt (+tools_dist). When src lands: remove from wait_selfcoll, re-export (selfcoll), check md5 5c084348, restage fixes_staged with
  the fixer1am goal_used.json (goal-only), base_twin_scene_sha256 = new src sha.
- d69 flatseal test still running (pid 739334). SELFCOLL 7 markers. post_2250 (920725) still posting. load 30/32.
## Next session: tag_1aa097.out; d69 result; z140 src; post_2250 done?; SELFCOLL count; felt; volbind src; report ~00:30Z.
## Session 57 (2026-11-14 22:59-23:03Z)
- inbox 22:59Z (04e8f42b __tri2 FIX+FILM) handling: fix = DIFF.patch only (task.json floor 0.726); fixed twin in fix_04e8_tri2/twin (+ B/fixed_twins/<sid>__tri2/twin/),
  base matches (scene sha 27c06a52, task e9c3f472). Running FR_TWIN_URL=.. FR_L1_GOAL=fixes_staged/<sid>__tri2/goal_used.json fr_scene_test.sh
  (pid logs/fr_scene_test_04e8_tri2.pid 1050417, out logs/fr_scene_test_04e8_tri2.out) -> B/verify_test/<sid>/. sid added to wait_selfcoll (+tools_dist). OUT 23:02Z.
  If ACC: self-stage fixes_staged/<sid>__tri2_film/ (or as the release agent prefers: copy the format of 019fd5ca's entry; base_twin_scene_sha256=27c06a52..., note task md5 dbc8d87d) -> REQUEST RELEASE.
- SELFCOLL 7 markers. tag_1aa097 (982053), post_2250 (920725), d69 test (739334), fix_inflight_2249 (919737) alive. load ~30/32.
## Next session: 04e8 result -> stage; d69 result; tag_1aa097.out; z140 src; post_2250 done?; SELFCOLL count; report ~00:30Z.
## Session 58 (2026-11-14 23:04-23:12Z)
- inbox 23:04Z (z140 src from NAS) handled: B/src/<sid> swapped (old -> B/src_prev_1112/<sid>), md5 5c084348 OK, UPLOADED rewritten. OUT 23:12Z.
- GOTCHA: fr_one_test only fetches src if local src/<sid>/twin/scene.py is missing -> after any B/src swap move the local src/<sid> aside first
  (z140 old local copy -> film_reexport/src_prev_1112_<sid>.local). First z140 run had started on the stale twin; killed (own PIDs) and restarted.
- z140 run: FR_L1_GOAL=fixes_staged/<sid>/goal_used.json fr_scene_test.sh <sid> 1, pid logs/fr_scene_test_z140.pid, -> B/verify_test/<sid>/.
  If ACC: stage (format of 019fd5ca entry; fixes_staged/<sid>/ is fixer1am's goal-only dir -> put film files beside it / ask release agent's format), base_twin_scene_sha256 = sha256 of new src scene.py; remove sid from wait_selfcoll; REQUEST RELEASE.
- Still running: 04e8 tri2 (1050417), d69 flatseal (739334), tag_1aa097 (982053), post_2250 (920725, 68 queued), fix_inflight_2249 (919737). load ~32/32.
## Next session: z140 + 04e8 + d69 results -> stage/REQUEST RELEASE; post_2250 finished?; SELFCOLL count; report ~00:30Z.
## Session 59 (2026-11-14 23:08-)
- inbox 23:05Z (base rule), 23:06Z (ec82a535), 23:07Z (dedup plan) handled -> OUT 23:24Z.
- KILLED (pids in logs/kill_2310.pids): post_2250, selfcoll fleet 752273, volbind fleet 3371419, crease children (b19caf26, EM1-1368), fix_inflight_2249. 48 queued 4678af jobs
  -> pooljob/old_queue_ec82_2312/ (NOT reposted; superseded by live). l4j claims_selfcoll released (6dd5c6df 8be6936c 916b2e03 91ab9c25).
- REBASE pipe on ec82a535 -> patched e6f40d99; toolkit 8c9736be (must rebuild again after tools changes below).
- DEDUP dir film_reexport/dedup_ec82/: union.tsv (880 = f7d list, superset of all), tiers.tsv (sid tier verdict sources; tier1=109 non-GOAL-VALID L1, tier2=771),
  nosrc.txt (218), fs_match.tsv/fs_contents.tsv (fixes_staged), nas_md5_requests.txt (uploaded to B/nas_md5_requests.txt).
- NEW tools: usd_physdiff.py (attr diff), export_only.sh (cosm/<sid>/diff.json), cosm_class.py (strict cosmetic rule), live_one.sh (marker out/<sid>/LIVE,
  claims_live, holds wait_live.txt(=wait_selfcoll)+wait.txt, multi staged fix hold, FR_FS_DIR for sid__* fixes, cosmetic defer unless FR_LIVE_FULL=1).
  fr_one.sh/fr_one_test.sh (bak_2330): FR_FS_DIR, stale local src refetch by md5, VERIFY base_src_scene_md5 + base_fixes_staged_dir. filmjob/film_queue: mode live (bak_2335).
  pooljob/post_live.sh posts tier1 prio4, tier2 prio5 (4 parallel posters).
- Running: cosm sample (pid cosm/sample_run.pid, 8 sids dedup_ec82/sample.txt), live_one test caryx__EM1-0728 (logs/live_test.pid, claim claims_live held by l4j-test),
  z140 (logs/fr_scene_test_z140.pid) + 04e8 tri2 (FR_FS_DIR=..__tri2) restarted on e6f40d99, d69 flatseal 739334 (may have been disturbed by fr_one_test edit -> check).
- l4j live fleet: pid fleet_live.pid, tools/q_live.txt (tier order), 2 lanes, FR_RUNNER=live_one.sh FR_DONE=LIVE FR_CLAIMS=claims_live.
- 23:31Z pool test live job (Video_1ddaa6) DONE in 47 s: COSMETIC robot_arm_joint_friction_only. Toolkit LATEST a0472fc7 (live mode). post_live.sh running (pid pooljob/post_live.pid, out pooljob/post_live_*/).
  FINDING: ec82a535 friction change in most scenes touches only the robot arms (root/Robots/*, 16 joints, 0.01/0.1 effort) -> cosm_class treats that as cosmetic (coordinator's own example); usd_physdiff prefixes Robots| (parser fixed for dict braces).
- z140 film ACCEPTED -> staged fixes_staged/<sid>__film/ + REQUEST RELEASE in OUT.
- fr_one*.sh fixed (via new-inode mv, safe for running bash): goal-only fixes_staged dirs (no staged_twin) keep src twin + BASE_TS = fix time (no false stale). Posted jobs (a0472f) have the old note behaviour (sha correct). NEVER edit running bash scripts in place: write .new + mv.
- tools/live_count.sh = progress (dedup_ec82/live_markers.tsv). Final batch for COSMETIC: needs a 'livefull' mode (FR_LIVE_FULL=1, new claims dir) - TODO when all others are done.
- 04e8 FIX+FILM ACCEPTED -> staged fixes_staged/<sid>__tri2_film/ + REQUEST RELEASE (OUT). d69 flatseal run died silently at 23:34Z -> restarted (logs/fr_scene_test_d69_flatseal.pid), d69 held in wait_live.
- livefull mode prepared: tools/livefull_one.sh, filmjob/film_queue 'livefull' (claims_livefull; film_queue DONE=LIVEFULL_NONE), tools_dist/wait_livefull.txt. filmjob md5 3451b152 uploaded.
  FINAL BATCH: bash pooljob/build_tk.sh --upload; then grep COSMETIC dedup_ec82/live_markers.tsv | cut -f1 | bash pooljob/film_queue.sh -p 6 livefull -
- When editing filmjob.sh: upload filmjob_<md5>.sh at once (film_queue pins the local md5).
- 00:00Z inbox 23:20/23:27/23:36/23:42/23:44/00:02/00:04 handled (OUT 00:1xZ). FIX+FILM now PUBLISH TO out/<sid>/ (release reads only out/): tools/publish_fixfilm.sh <sid> <fsdir>
  copies verify_test/<sid>/ -> out/<sid>/ (old -> out_prev), VERIFY + fr_l1_goal md5 + l1_with_fixer_goal + bundle md5, ACCEPTED with UTC, LIVE marker. Done: 04e8 (__tri2), z140.
- RUNNING FIX+FILM (pids logs/ff_<tag>.pid, out logs/ff_<tag>.out, result B/verify_test/<sid>/): 8435 (FR_FS_DIR __tri1), GX011128 (__tri1), GX011415 (__f7d),
  019ff662 (__tri2, FR_TWIN_URL B/fixed_twins/<d>/twin built from src+DIFF.patch in fixfilm/<d>/). When ACC: bash tools/publish_fixfilm.sh <sid> <fsdir>; tell coordinator.
  019fea70 seg_2 t0156 (__tri2, task.json only): NO src -> REQUESTED NAS upload to src_from_nas/.
- fr_one*.sh: VERIFY fr_l1_goal/l1_with_fixer_goal (when FR_L1_GOAL), bundle_scene_usda_md5. live_one: FR_L1_GOAL=fixer goal for FIX+FILM; busy only if old claim < 120 min.
- filmjob: no refusal on shared md5 mismatch (POOL toolkit pinning). Toolkit LATEST ca0554bf. requeue_live6.sh (out pooljob/requeue_live6.out) moves 4_/5_ live jobs -> band 6.
- l4j live fleet loop killed 00:08Z (to free slots for FIX+FILM); restart later: FR_RUNNER=live_one.sh FR_DONE=LIVE FR_CLAIMS=claims_live nohup bash tools/fr_fleet.sh tools/q_live.txt 2 0
- Test twins (seals 5 + felt) at B/test_twins/ + README; NOTE to f7c via OUT.
## Session 60 (2026-11-15 00:38-)
- Session 59 timed out after OUT 00:34Z (GX011415 + 019ff662 published). Inbox 00:34Z (publish kit + physics-diff skip) and 00:35Z (conservative hash + 5% spot-check) -> handling now.
- Running at start: ff_8435 2673766, ff_GX011128 2673767, d69 flatseal 2271303, collector 2862792. post_live finished.
- KIT (inbox 00:34Z #1): gs://.../film_reexport/kit/{publish_fix.sh (local kit/publish_fix.sh), README.md, LATEST, filmtk_<md5>.tgz = pool toolkit, MANIFEST}.
  publish_fix.sh SID TWIN_DIR GOAL_JSON [BASE]: kit_inputs/<sid>/<UTC>/, results verify_kit/<sid>/, out/ only if ACCEPTED + L1 reexport pass; claims_kit/<sid>;
  refuses wait_live (paired) w/o PUBLISH_PAIRED_OK. After every toolkit rebuild: copy new tarball+MANIFEST+LATEST into B/kit/ (done for 8cb673f3).
  TEST running: GX011128 (base __tri1) kit_test/<sid>/run.out, pid kit_test/<sid>/pid -> publishes to out/ if PASS.
- BUG FOUND: L1 goal deformable_points .npy files were never fetched (only goal.json) -> FileNotFoundError, shapes not applied, L1 0/N on BOTH
  shipped and re-export -> "no regression" ACCEPTED without real L1 evidence. Fixed: tools/goal_fetch.sh used by fr_one.sh/fr_one_test.sh
  (goal in src/<sid>/l1goal/). l4j ff_GX011128 result (L1 0/5) is INVALID, not published. Audit of all bucket out/: audit_goalfiles/ (result.tsv: sid, base|patched, count).
- PHYSICS SKIP (00:34Z #3, 00:35Z): tools/physhash.py (physhash_v1, conservative: all attrs except doc/display/uv/exporter-provenance, %.5g),
  export_only.sh writes cosm/<sid>/physhash.json, live_one.sh -> LIVE "SKIP_IDENTICAL ..." unless B/tools_dist/SKIP_DISABLED exists.
  Spot-check: tools/skip_spotcheck.sh <batch> dedup_ec82/live_markers.tsv (5%, min 3, pool band 5 mode spot -> tools/spot_one.sh, marker out/<sid>/SPOT,
  log B/physhash_log/<batch>/). DIFFER -> creates SKIP_DISABLED. Expect ~0 identical in ec82 batch (every listed scene has joint friction added).
- Toolkit LATEST 8cb673f3 (physhash, spot, goal_fetch). bump_tk running (pid pooljob/bump_0120.pid, out pooljob/bump_0120.out), old files pooljob/old_queue_0047/.
- Audit result: 13 affected out/ bundles (audit_goalfiles/affected_detail.txt); each got out/<sid>/L1_INVALID, LIVE moved to LIVE_superseded_goalfiles,
  claims_live freed; l4j fleet FR_RUNNER=livefull_one.sh on tools/q_goalfix.txt (2 lanes, pid fleet_goalfix.pid 4166220). OUT 00:58Z sent.
  Pool jobs still claimed on old toolkits (ca0554bf etc.) can make NEW affected bundles -> re-run audit_goalfiles/run.sh after they drain, requeue new hits same way.
## Next session
- kit test GX011128 (kit_test/<sid>/run.out): PUBLISHED -> OUT "kit ready" + tell coordinator GX011128 published; FAIL -> look at verify_kit/<sid>/.
- 8435 ff (logs/ff_8435.out; pid 2673766, started on OLD fr_one_test but goal has no files -> valid): ACC -> tools/publish_fixfilm.sh <sid> <sid>__tri1.
- d69 flatseal (2271303), goalfix fleet, bump_0120 finished?, live_count + SKIP_IDENTICAL count -> skip_spotcheck.sh when >0; 019fea70 src; report ~02:30Z.
## Session 61 (2026-11-15 00:58-01:01Z)
- inbox: nothing new after 00:35Z (handled in session 60; OUT 00:58Z sent). All running: kit test GX011128 (3875495), ff_8435 (2673766), d69 flatseal (2271303),
  goalfix fleet (4166220), bump_0120 (3751045), collector (2862792). load 25/32. live_count.sh >100 s -> run it with nohup next time. No OUT entry.
## Next session: same as session 60 list.
## Session 62 (2026-11-15 01:14-)
- inbox 01:14Z (L1 npy bug: TSV of every ACCEPTED bundle during bug, revoke unreleased, VERIFY 'l1_evidence: INVALID (npy bug)') handling.
  Audit dir film_reexport/audit_l1bug/: one.sh per sid (sid loc accepted_mtime accepted_line npy_goal goal_url fnf_base fnf_patched revoked),
  raw.tsv (630 sids incl out_prev for goalfix-rerunning ones), pid 251750. Fix went live on l4j 00:46:51Z (goal_fetch.sh); pool toolkit 8cb673f3+.
- Running: kit test GX011128 3875495, ff_8435 2673766, d69 flatseal 2271303, goalfix fleet 4166220, collector 2862792. bump_0120 done (LATEST 8cb673f3).
- 01:31Z OUT KIT READY (GX011128 published via kit, L1 5/5 real goal).
- L1 BUG AUDIT DONE: diag/l1bug_affected.tsv (local audit_l1bug/l1bug_affected.tsv; classify.py, one.sh). 15 affected=y -> revoke.sh: ACCEPTED->ACCEPTED.revoked,
  VERIFY l1_evidence 'INVALID (npy bug)', accepted=false (backups audit_l1bug/bak/). 21 stale_goal (L1 older than current npy goal) listed for coordinator. OUT 02:14Z.
- goalfix fleet 4166220 FAILED all runs (q_goalfix had no prio column -> st() ValueError -> restored invalid bundle). Killed 02:20Z (pids logs/kill_goalfix_0220.pids).
  RULE: fr_fleet queue files need "sid prio" lines.
- inbox 02:06Z: usd_export aac3cf2e (tape-stick). Rebased pipe -> patched 68b518aa. bump: pooljob/bump_0220/run.sh (pid file, out) = bump_tk --build + copy tarball/MANIFEST/LATEST to B/kit/.
  Toolkit 67b29ec7. regate: pooljob/regate_0235/run.sh waits bump DONE then posts 22 livefull band-5 jobs (15 affected + 7 tape scenes). Results in out/<sid>/LIVE.
- l4j live fleet restarted 02:17Z: pid fleet_live.pid (1888259), q_live.txt 2 lanes.
- In flight on old pipe e6f40d99 (export started before 02:20Z swap): ff_8435 (2673766), d69 flatseal (2271303) -> verify_test only; their VERIFY pipe md5 will read 68b518aa: note exported_on=e6f40d99 when publishing.
## Next session: bump_0220/out DONE + kit LATEST; regate_0235/out POSTED; LIVE results of the 22 (063f1648 will hold: multiple staged fixes -> decide base);
  8435 -> publish_fixfilm (tag exported_on e6f40d99; tape-free? else rerun); d69; 019fea70 src; inbox; report ~04:30Z.
- inbox handled this session: 01:14Z (l1bug), 02:06Z (aac3cf2e). Session ended 02:27Z; bump_0220 (1799594) still reposting, regate_0235 waits on it.
## Session 63 (2026-11-15 02:27-02:29Z)
- inbox: nothing new after 02:06Z. All alive: bump_0220 1799594 (reposting), regate_0235 1886110 (waits bump), live fleet 1888259, ff_8435 2673766, d69 flatseal 2271303, collector 2862792. load 21/32.
  ff_8435.out / d69 .out are empty by design (per-sid logs in logs/<sid>/; results B/verify_test/<sid>/). No OUT entry.
## Next session: same as session 62 list.
## Session 64 (2026-11-15 02:42-02:44Z)
- inbox: nothing new after 02:06Z. All alive: bump_0220 1799594 (still reposting old ca0554 queue files), regate_0235 1886110 (waits bump), live fleet 1888259,
  ff_8435 2673766, d69 flatseal 2271303, collector 2862792. load 24/32. No OUT entry.
## Next session: same as session 62 list.
## Session 65 (2026-11-15 02:57-03:07Z)
- inbox: nothing new after 02:06Z. d69 flatseal run DONE: ACCEPTED in B/verify_test/<sid>/ (export 02:27-02:34Z, after the 02:20Z swap -> really on 68b518aa; seal_05 flat 2.2 mm,
  L1 6/30 = base, containment refill_12 false-pass correction). OUT 03:05Z REQUEST tri2 pack6 goal on it; out/ untouched (paired). If tri2 OK: tools/publish_fixfilm.sh with tri2 goal.
- ff_8435: new attempt started ~02:39Z (after swap -> on 68b518aa, no exported_on tag needed). bump_0220 (1799594) still reposting; regate_0235 (1886110) waits on it.
- 019fea70 src not on NAS bucket yet. Live fleet 1888259, collector 2862792 alive. load 17/32.
## Next session: same as session 62 list minus d69 (wait for tri2 answer).
## Session 66 (2026-11-15 03:14-03:18Z)
- inbox: nothing new after 02:06Z. bump_0220 (1799594) still reposting (353 files moved to pooljob/old_queue_0213, slow gsutil per file); regate_0235 (1886110) waits on it.
- Pool: 381 film jobs queued, 98 claimed. ff_8435 (2673766) at L1 base (log 03:05Z). 019fea70 src not on src_from_nas yet. live fleet 1888259, collector 2862792 alive. load 19/32. No OUT entry.
## Next session: same as session 62 list minus d69 (wait for tri2 answer); report ~04:30Z.
## Session 67 (2026-11-15 03:29-03:32Z)
- inbox: nothing new after 02:06Z. bump_0220 DONE (kit LATEST 67b29ec7 in B/kit/). regate_0235 (1886110) posting: 13/22 livefull band-5 jobs queued so far.
- ff_8435 (2673766): new fr_one_test attempt started 03:27Z (export running). 019fea70 src not in src_from_nas. No tri2 answer on d69 yet.
- Live fleet 1888259, collector 2862792 alive. load 16/32. No OUT entry.
## Next session: same as session 62 list minus d69 (wait for tri2); regate POSTED line; report ~04:30Z.
## Session 68 (2026-11-15 03:45-03:58Z)
- inbox: nothing new after 02:06Z. regate_0235 DONE (22 posted; final line has a harmless date bug). LIVE: GX011151, cb12f671, 019ff52d seg_4 ACC on 68b518aa; 063f1648 held (2 staged fixes, DECISION in OUT).
- REVOKED 019ff5d7 seg_2 stale-pipe ACCEPTED (03:42Z l4f old toolkit, e6f40d99) -> ACCEPTED.stale_pipe + STALE_PIPE (backup audit_stalepipe/). OUT 03:55Z.
  WATCH: claimed old-toolkit pool jobs can still write e6f40d99 ACCEPTED for the 7 tape scenes -> revoke the same way; non-tape e6f40d99 results stay valid (aac3 only changes tape).
- ff_8435 (2673766) attempt on 68b518aa exporting (started 03:27Z). Live fleet 1888259, collector 2862792. load 12/32.
## Next session: regate LIVE results (pooljob/regate_0235/sids.txt); 8435 -> publish_fixfilm; 063f1648 answer; tri2 d69; 019fea70 src; report ~05:30Z.
## Session 69 (2026-11-15 04:02-04:05Z)
- inbox: nothing new after 02:06Z. Regate 22: 7 ACC on 68b518aa (GX011151 cb12f671 GX011212 fb51a9f7 019ff52d 019feff3 + earlier), 063f1648 held (DECISION pending),
  GX011440/GX011526 still show older e6f40d99 LIVE (their regate jobs pending), 12 not done yet. Pool film: 459 queued / 86 claimed.
- ff_8435 (2673766) at L1 patched (03:59Z). No 019fea70 src in src_from_nas, no tri2 d69 answer. Live fleet 1888259, collector 2862792 alive. load 21/32. No OUT entry.
## Next session: same as session 68 list; report ~05:30Z.
## Session 70 (2026-11-15 04:02-04:09Z)
- inbox 04:02Z (re-band) handled: 72 queued live jobs 6_ -> 4_ (notvalid 6 + staged fix 66), 368 stay 6, 0 to 8 (no frozen-1000 list; used dedup_ec82/l1_verdicts.tsv). OUT 04:08Z.
  Files pooljob/reband_0410/ (plan.tsv, mv4.txt). New film_queue posts still use band 6 -> apply the same rule if posting more.
- ff_8435 (2673766) still running; live fleet 1888259, collector 2862792 alive. load ~19/32.
## Next session: same as session 68 list; answer on frozen-1000 list -> move non-frozen to 8; report ~05:30Z.
## Session 71 (2026-11-15 04:08-04:15Z)
- inbox 04:07Z handled -> OUT 04:14Z. 019fda41 t0135 __tri2: kit run on l4j (pid ~/rss/film_reexport/kit_test/<sid>/pid 3161603, out run.out; twin = src + tri2 scene.py,
  verified by DIFF.patch). PUBLISH_PAIRED_OK set (coordinator order). PASS -> out/ replaced (old -> out_prev) -> tell coordinator/release.
- 019fea70 t0156 __tri2: twin rebuilt (kit_test/<sid>/twin = fixer1b staged_twin minus DIFF.patch + tri2 task.json; scene.py 51d3581b) but kit REFUSED: no src/
  (shipped twin+isaac). REQUESTED NAS upload to src_from_nas/; md5 line added to nas_md5_requests.txt. When it lands: src swap (like z140), cmp scene.py with
  51d3581b, rerun: PUBLISH_PAIRED_OK=... bash kit_test/<sid>/publish_fix.sh <sid> <twin> <goal> <sid>__tri2.
- ff_8435 (2673766) new attempt 04:10Z. live fleet 1888259, collector 2862792. load 24/32.
## Next session: 019fda41 kit result; 019fea70 src; 8435; regate LIVE results; 063f1648 / tri2 d69 / frozen-1000 answers; report ~05:30Z.
## Session 72 (2026-11-15 04:25-04:29Z)
- inbox: nothing new after 04:07Z. 019fda41 t0135 __tri2 kit run PUBLISHED to out/ (ACC 04:14:31Z, scene.usda 4c803db4, L1 tri2 goal 9/9) -> OUT 04:28Z.
- ff_8435 (2673766) export done 04:25Z, roundtrip/L1 running. 019fea70 src not in src_from_nas. live fleet 1888259, collector 2862792 alive. load 16/32.
## Next session: 8435 -> publish_fixfilm; 019fea70 src; regate LIVE results; 063f1648 / tri2 d69 / frozen-1000 answers; report ~05:30Z.
## Session 73 (2026-11-15 04:41-04:45Z)
- inbox: nothing new after 04:07Z. ff_8435 (2673766) in L1 patched (04:38Z). 019fea70 src not in src_from_nas. No tri2/063f1648/frozen-1000 answers.
- Regate 22: 13 ACC on 68b518aa (GX011440 still old e6f40d99 01:08Z LIVE -> its regate job pending), 063f1648 held, 7 no result yet.
- 019ff92a seg_1 t0133: two regate runs (04:13Z + 04:31Z, both PASS on 68b518aa); the 2nd's LIVE said "FAIL (previous ACCEPTED restored)" although its own
  VERIFY was PASS (ACCEPTED stat race in live_one.sh). out/ = valid 04:13Z bundle (44e1d46a, no FileNotFound). Rewrote LIVE to ACCEPTED (old in /tmp/live_019ff92a.bak).
  DONE: live_one.sh re-stats ACCEPTED 3x/20s before restoring (bak_0446; local only, pool toolkit gets it at next rebuild). Only other "restored" LIVE (019fe035 seg_2) is a real FAIL.
- PIDs alive: ff_8435 2673766, live fleet 1888259, collector 2862792. load 17/32. No OUT entry (include 019ff92a note in ~05:30Z report).
## Next session: 8435 -> publish_fixfilm; regate rest; 019fea70 src; answers; live_one hardening; report ~05:30Z.
## Session 74 (2026-11-15 04:45-04:47Z)
- inbox 04:44Z handled: d69e0064 seal_05 flat-mouth re-export 92d1060b stays in B/verify_test/<sid>/ ONLY, never publish (tri2 released d69e on bundle 6383da10;
  seal_05 check moved to L2). d69 item CLOSED (no tri2 handoff, no publish_fixfilm).
- ff_8435 (2673766) still in L1; live fleet 1888259, collector 2862792 alive. 019fea70 src not in src_from_nas. load 19/32. No OUT entry.
## Next session: 8435 -> publish_fixfilm; regate rest; 019fea70 src; 063f1648 / frozen-1000 answers; report ~05:30Z (incl 019ff92a LIVE race fix, d69 kept in verify_test).
## Session 75 (2026-11-15 04:59-05:09Z)
- inbox 04:59Z (pkg6 will deploy; on 1zb announce: rebase_pipe.sh -> bump_tk.sh --build (+ copy to B/kit/), re-export f7c list EXCEPT bec580c8, NOT_VALID (scratch/triage/pass2_scenes.csv) prio 4) noted, waiting on announce.
- 8435 __tri1 PUBLISHED to out/ (ACC 05:00:21Z, usda 168ec809, L1 tri1 goal 62/62). ff_8435 done. OUT 05:08Z.
- Regate: 14 ACC, 063f1648 held, GX011141 SKIPPED (paired+staged fix -> REQUESTED fixer kit publish), 2 queued (45867f5c, GX011217), 4 claimed.
- Ledger 04:41-04:45Z isaac doab_eval/level1/level2 only (no pipe rebase). 019fea70 src still missing. Live fleet 1888259, collector 2862792. load ~9/32.
## Next session: pkg6 announce -> rebuild kit + f7c list; regate rest; GX011141/063f1648 answers; 019fea70 src; report ~07:00Z.
## Session 76 (2026-11-15 05:17-05:19Z)
- inbox: nothing new after 04:59Z. Ledger last 04:45Z (no pkg6 yet). Regate: 45867f5c, GX011217, raw_81aae0002258, 00be8c5b no LIVE yet; GX011141/063f1648 held (answers pending).
- 019fea70 src not in src_from_nas. Live fleet 1888259, collector 2862792 alive. load 20/32. No OUT entry.
## Next session: same as session 75 list; report ~07:00Z.
## Session 77 (2026-11-15 05:20-05:32Z)
- inbox 05:20Z (1zb pkg6 LIVE b91c4766; pipe faeb6dd5) handled -> OUT 05:31Z (status, REQUEST paired c03acad4/8c34603b, DECISION 6dd5c6df).
- Pipe swapped 05:20:58Z -> faeb6dd5 (old soft_contact.patch failed 1 hunk on b91c; new patch = diff live->faeb6dd5). pkg6 files in film_reexport/pkg6/.
- bump: pooljob/bump_0521/run.sh (pid file, out) -> toolkit LATEST a9086f32 + copies to B/kit/ at the end (check "KIT LATEST" line).
- l4j live fleet loop 1888259 KILLED (slots for pkg6). Its children GX011507 + b0d62d1d (exported on 68b518aa) finish; tagger tools/fix_inflight_0521.sh (logs/fix_inflight_0521.pid).
  Restart later: FR_RUNNER=live_one.sh FR_DONE=LIVE FR_CLAIMS=claims_live nohup bash tools/fr_fleet.sh tools/q_live.txt 2 0 > /dev/null 2>&1 & echo $! > fleet_live.pid
- pkg6 plain: pool livefull jobs a9086f posted (pooljob/pkg6_0530/{p4,p6}.txt, post.out): p4 b9f27076 77a9ce61 cb12f671 b0d62d1d GX011507 91ab9c25; p6 00be8c5b 6899141a d678405 raw_88898040.
  (removed stale claims_livefull for cb12f671 + 00be8c5b first.) Results: out/<sid>/LIVE.
- pkg6 seals on l4j: tools/pkg6_seal_lane.sh (FR_TWIN_URL=B/test_twins/<sid>/twin -> fr_scene_test -> publish_twinedit.sh on ACC).
  lane1 (logs/pkg6_lane1.pid): 39fc7ea2 63eb4b3d 0953fb97; lane2 (logs/pkg6_lane2.pid): 45867f5c 61ffc4dc. Per-sid logs/pkg6_<sid>.out. 61ffc4dc twin added (14.4 N/pt).
- 6dd5c6df twin fix packed_film=film (twinfix_6dd/, test_twins/<sid>/twin dc38f032): tools/pkg6_6dd_test.sh waits for live children then tests -> verify_test only (DECISION pending).
- Held: bec580c8, 019ff5d7 seg_2, 0ebed0ea (per 1zb/f7c); c03acad4 + 8c34603b paired (REQUEST).
## Next session: seal lanes results (out/<sid>/LIVE 'pkg6 twin_edit'); pool pkg6 LIVE results (10); bump_0521 KIT LATEST line; 6dd test; answers; restart l4j live fleet when lanes done; report ~07:30Z (ACC list sid+usda md5 for release).
## Session 78 (2026-11-15 05:30-05:40Z)
- inbox 05:21Z handled -> OUT 05:3xZ. fc14daef: hook tools/hooks/fr_pocketsets.py (b42385e2; per-pocket mailer_NN + /top/lip_tip_row + /top/fold_landing_row, entity top/...).
  Test run pid logs/fr_scene_test_fc14_pocket.pid (3746016) -> B/verify_test/<sid>/ (check manifest particle_sets + export notes 'fr_pocketsets'). Then wait for tri3's respelled goal
  -> L1 with that goal -> publish_fixfilm-style to out/ (replaces 00:28Z ACCEPTED bundle, its LIVE is ours, no paired goal known -> confirm before publish).
  If pool/kit runs need it: hook must go into toolkit (bump_tk.sh --build) - not yet.
- 0ebed0ea: told fg1 (via OUT) no better src; use fixes_staged staged_twin.
- Running: pkg6 lanes 3643712/3643713, 6dd test (logs/pkg6_6dd_test.pid), fix_inflight_0521 3577479, bump_0521 3580372, collector 2862792. load ~29/32.
## Next session: fc14 result; same as session 77 list; report ~07:30Z.
## Session 79 (2026-11-15 05:33-05:38Z)
- inbox 05:33Z (release format: unified DIFF.patch twin/->staged_twin/, base_fixes_staged_dir) handled -> OUT 05:37Z. publish_twinedit.sh now uploads out/<sid>/DIFF.patch
  (bak_0535); backfilled 45867f5c (published, usda 0314c3d6). Kit already sets base_fixes_staged_dir.
- Running: pkg6 lanes 3643712/3643713, 6dd test 3725252, fix_inflight_0521 3577479, bump_0521 3580372 (still reposting old queue files), fc14 test 3746016, collector 2862792. load ~28/32.
- Pool pkg6: 12 claimed / 4 queued (a9086f); 6899141a LIVE still old (e6f40d99 01:39Z) = pending.
## Next session: same as session 77/78 lists; report ~07:30Z.
## Session 80 (2026-11-15 05:36-05:43Z)
- inbox 05:34Z handled -> OUT 05:42Z. publish_twinedit.sh takes PUB_FSD env (-> VERIFY base_fixes_staged_dir + paired_goal_staging; bak_0540).
- tools/pkg6_goal_lane.sh (pid logs/pkg6_goal_lane.pid 3813242, out logs/pkg6_goal_lane.out): c03acad4 (goal __tri3) then 8c34603b (goal <sid>), FR_TWIN_URL test twin + FR_L1_GOAL + FR_FS_DIR -> publish on ACC.
- tools/pkg6_6dd_pub.sh (pid logs/pkg6_6dd_pub.pid 3813243) waits on 6dd test 3725252, then publishes if ACC (reason in test_twins REPORT.md).
- bump_0521 (3580372) still reposting; toolkit LATEST a9086f32, but B/kit/LATEST still says 67b29ec7 until bump writes its final "KIT LATEST" line. Check it.
## Next session: results from the seal lanes, the goal lane, the 6dd pub and the pool pkg6 LIVE (10); fc14 test; restart the l4j live fleet when the lanes are done; report around 07:30Z with ACC list sid+usda.
## Session 81 (2026-11-15 05:52-05:56Z)
- inbox: nothing new after 05:34Z. All alive: pkg6 lanes 3643712/3643713 (45867f5c published earlier; others running), goal lane 3813242 (c03acad4 started 05:37Z),
  6dd test 3725252 + pub 3813243, fc14 test 3746016, fix_inflight_0521 3577479, bump_0521 3580372 (still reposting; B/kit/LATEST still 67b29ec7), collector 2862792.
- Pool pkg6: 00be8c5b ACC on 68b518aa/b91c4766 (05:37Z); 12 a9086f claimed, 5 queued; several out/ dirs empty while their livefull jobs run (normal).
- load 33-37/32 (limit 38) -> started nothing new. No OUT entry.
## Next session: same as session 80 list; report ~07:30Z.
## Session 82 (2026-11-15 06:09-06:16Z)
- inbox: nothing new after 05:34Z. All alive: seal lanes 3643712 (39fc exporting 06:09Z) / 3643713 (61ffc4dc at isaac_check), goal lane 3813242 (c03acad4 at L1),
  6dd test 3725252 + pub 3813243, fc14 test 3746016 (at L1), fix_inflight_0521 3577479, bump_0521 3580372 (still reposting; B/kit/LATEST still 67b29ec7), collector 2862792.
- Pool pkg6 (a9086f = pipe faeb6dd5, checked MANIFEST): cb12f671 ACC on faeb6dd5 06:03Z. 00be8c5b ACC 05:37Z is the OLD regate job (toolkit 67b29ec7, pipe 68b518aa,
  no film material) -> its pkg6 job 6_film_livefull_61e74e00..._a9086f is still queued and will replace it (mention in report: don't release the 68b518aa one as pkg6).
  Queued band 6: 00be8c5b, 6899141a, d678405 (also a 6_film_live job), raw_88898040. Claimed: b9f27076 77a9ce61 b0d62d1d GX011507 91ab9c25.
- load 39/32 (limit 38; part is other agents' pool L1) -> started nothing. No OUT entry.
## Next session: same as session 80 list; report ~07:30Z (ACC list sid+usda; 00be8c5b note).
## Session 83 (2026-11-15 06:19-)
- inbox 06:19Z (fg1 kit: LATEST -> pkg6; start-film support) handling. (1) DONE 06:21Z: B/kit/LATEST = filmtk_a9086f32 (pipe faeb6dd5 / b91c4766) + MANIFEST copied
  (bump_0521 3580372 still reposting; it will copy the same LATEST at its end).
  (2) start change: tools/fr_apply_start.py (Isaac; writes isaac_pack --start output into the fresh export with level1.apply_deformable_points + set_world_pose,
  record isaac/start_change.json); fr_one_test.sh (bak_0630) FR_START_DIR hook after export + crit start_change_applied + isaac_check_strict + VERIFY.start_change;
  kit/publish_fix.sh (bak_0630) KIT_START=<dir>; README appended. Test: film_reexport/start_test/ (synthetic start on 45867f5c src bundle).
  TODO after test: build_tk.sh --upload, copy new tarball+MANIFEST+LATEST + publish_fix.sh + README to B/kit/, NOTE fg1 (OUT).
- DONE 06:50Z: toolkit 20b0ddf8 (jobpool LATEST + B/kit/LATEST), kit publish_fix.sh cd6264bf + README uploaded; OUT 06:50Z NOTE fg1. start_test/ = synthetic write test (OK).
  Not yet run: a full gated start-change publish (fg1 told to run KIT_DRY=1 first).
- 06:55Z: c03acad4 published 06:23Z (goal lane), 61ffc4dc published 06:32Z (seal lane2; lane2 3643713 exited). Lane1 3643712 still on 39fc7ea2 -> 63eb4b3d -> 0953fb97.
  Running: goal lane 3813242 (8c34603b next), 6dd test 3725252 + pub 3813243, fc14 test 3746016, fix_inflight_0521 3577479, bump_0521 3580372, collector 2862792. load ~38/32.
## Next session: seal lane1 results (39fc, 63eb, 0953); 8c34603b goal lane; 6dd pub; fc14 test; pool pkg6 LIVE (10; 00be8c5b replace note); fg1 KIT_DRY start-change result;
  restart l4j live fleet when lanes done; report ~07:30Z (ACC list sid+usda).
## Session 84 (2026-11-15 06:40-06:43Z; note: system clock 06:40Z although session 83 OUT/STATE lines are stamped 06:50/06:55Z)
- inbox: nothing new after 06:19Z (handled in session 83). All alive: seal lane1 3643712, goal lane 3813242 (8c34603b running since 06:23Z), 6dd test 3725252 + pub 3813243,
  fc14 test 3746016, fix_inflight_0521 3577479, bump_0521 3580372, collector 2862792. load 35-38/32 -> started nothing. No OUT entry.
- Pool pkg6 LIVE: still no faeb6dd5 results for b9f27076 77a9ce61 b0d62d1d 91ab9c25 d678405; 00be8c5b/6899141a/GX011507/raw_88898040 LIVE are pre-pkg6 (68b518aa/e6f40d99) = pending.
## Next session: same as session 83 list; report ~07:30Z (ACC list sid+usda).
## Session 85 (2026-11-15 06:56-07:00Z)
- inbox: nothing new after 06:19Z. bump_0521 finished (B/kit/LATEST = 20b0ddf8, correct). 39fc7ea2 published 06:51Z (usda f4cde0a1); lane1 now on 63eb4b3d -> 0953fb97.
- Pool pkg6: b0d62d1d LIVE ACC 06:47Z is the l4j in-flight 68b518aa run (tagged), its pkg6 pool job pending; raw_88898040 ACC 06:18Z pipe 68b518aa = old toolkit job, pkg6 job pending.
  Only cb12f671 is real pkg6 so far. Don't release the 68b518aa ones as pkg6.
- l4j live fleet RESTARTED 06:58Z (pid fleet_live.pid 409624, 2 lanes). Running: lane1 3643712, goal lane 3813242 (8c34603b), 6dd test 3725252 + pub 3813243, fc14 test 3746016,
  fix_inflight_0521 3577479, collector 2862792. load 22/32.
## Next session: report ~07:30Z (ACC list sid+usda: 45867f5c 0314c3d6, c03acad4 fc0149e1, 61ffc4dc 59883e35, 39fc7ea2 f4cde0a1, cb12f671 + more); lane1/goal lane/6dd/fc14 results; pool pkg6 rest.
## Session 86 (2026-11-15 07:12-07:24Z)
- inbox: nothing new after 06:19Z. fc14 pocket test ACCEPTED (verify_test; L1 0/30 both = checks need tri3 respell) -> NOTE tri3 in OUT 07:22Z; waiting for respelled goal.
- 63eb4b3d CONFLICT: seal lane1 published over fg1 kit bundle (06:41Z, paired goal) -> restored fg1's to out/, mine in B/parked_l4j/<sid>_0713/.
  publish_twinedit.sh guard (bak_0718): refuses if out/ ACCEPTED/LIVE has 'kit '/'FIX+FILM' unless PUB_FORCE=1. 61ffc4dc: fg1 kit replaced mine (fine).
- Running: lane1 3643712 (0953fb97 next), goal lane 3813242 (8c34603b), 6dd test 3725252 + pub 3813243, fix_inflight_0521 3577479, live fleet 409624, collector 2862792. load ~19/32.
## Next session: 0953/8c34/6dd results; pool pkg6 LIVE (9 pending); tri3 respelled goal for fc14; before ANY publish check kit_inputs/<sid> (fg1); report ~09:30Z.
## Session 87 (2026-11-15 07:30-07:40Z)
- inbox: nothing new after 06:19Z. Published: 0953fb97 c4e8658b (lane1 done), 8c34603b b7df19cf (goal lane done). OUT 07:38Z progress report.
- BUG: fix_inflight_0521 tagged the genuine pool pkg6 b0d62d1d LIVE (s11 07:17Z) -> tag stripped, tagger 3577479 killed. RULE: in-flight taggers must match the host (rss-fix-l4j) too.
- Killed the l4j in-flight GX011507 live_one (old 68b518aa; pids logs/kill_gx11507_0735.pids) because pool livefull s3 is running the same sid. out/+out_prev/ GX011507 empty until s3 publishes.
  Added GX011507 to local tools/wait_live.txt (stops the l4j fleet redoing it) -> remove once its pkg6 LIVE is in.
- 6dd test 3725252 now unblocked -> pub 3813243 publishes if ACC. Live fleet 409624, collector 2862792.
## Next session: 6dd result/publish; GX011507 pkg6 LIVE (s3) -> remove from wait_live; pool pkg6 rest (b9f2 77a9 91ab d678 + 00be 6899 raw_8889 pkg6 jobs); fc14 tri3 goal; report ~09:30Z.
## Session 88 (2026-11-15 07:36-07:44Z)
- inbox 07:35Z (kit hardening) handled: kit/publish_fix.sh v3 74a5553d (bak_0740; B/kit/publish_fix.sh.v2_cd6264bf), README appended, OUT 07:43Z NOTE fixers.
  v3 = mandatory BASE, staged-twin equality precheck (twin_info.json ignored), KIT_CHECK_ONLY=1, release_record in out VERIFY + merged into staging VERIFY
  (prev_kit_<UTC> backups), unified DIFF.patch -> staging + out/. Record code tested offline only -> CHECK the first real v3 publish's staging VERIFY.json/DIFF.patch.
- Prefix gotcha: egoinfinity__GX011507 matches 2 sids; the f7c one is GX011507_26a25e1d2475 (out/ empty, pool a9086f job claimed).
- Running: 6dd test 3725252 + pub 3813243, live fleet 409624, collector 2862792. Pool pkg6 b9f2/77a9/91ab/d678/GX011507_26a25 out/ empty (jobs running).
## Next session: first v3 kit publish check; 6dd result; pool pkg6 LIVE; fc14 tri3 goal; remove GX011507 from wait_live when its pkg6 LIVE lands; report ~09:30Z.
## Session 89 (2026-11-15 07:43-07:45Z)
- inbox: nothing new after 07:35Z. Alive: 6dd test 3725252 (started test 07:33Z) + pub 3813243, live fleet 409624, collector 2862792. load 13/32.
- Pool pkg6: no faeb6dd5 LIVE yet for b9f2/77a9/91ab/d678/GX011507_26a25 (out/ empty, jobs running); 00be8c5b/6899141a/raw_88898040 LIVE still pre-pkg6. No OUT entry.
## Next session: same as session 88 list.
## Session 90 (2026-11-15 07:59-08:09Z)
- inbox: nothing new after 07:35Z. fg1 kit claims: raw_88898040 (07:22Z), 61ffc4dc (07:41Z) -> pulled my queued pool jobs for both (pooljob/old_queue_kit_0800/).
  live_one.sh b08beb9b (bak_0805): skip if B/claims_kit/<sid> exists (no marker). NOT yet in pool toolkit (queued jobs pin a9086f) -> EACH SESSION: list claims_kit,
  grep its sid tails in jobpool queue/claimed film jobs, pull matches. Include the guard at the next toolkit rebuild.
- pkg6 pool: b9f2/77a9/91ab claimed 05:27Z (timeout 240 min -> ~09:27Z), GX011507_26a25 06:43Z; band-6 00be/6899/d678 still queued (VALID, band 6 correct). b0d62d1d ACC faeb6dd5.
- 6dd test 3725252 at L1 base; pub 3813243, live fleet 409624, collector 2862792 alive. load 19/32. OUT 08:08Z.
## Next session: kit-claim vs queue check; 6dd result; pkg6 pool LIVE; first v3 kit publish check (staging VERIFY/DIFF.patch); fc14 tri3 goal; GX011507 wait_live removal; report ~09:30Z.
## Session 91 (2026-11-15 08:16-08:20Z)
- inbox: nothing new after 07:35Z. claims_kit = 61ffc4dc + raw_88898040 only (already pulled from queue; no other matches in queue/claimed).
- No v3 kit publish yet: 63eb4b3d out/ 07:41Z is fg1's v2 kit (20b0ddf8, started 07:21Z, no release_record) -> fine. 3da8c7b7 07:49Z = normal pool live job.
- pkg6 pool: b9f2/77a9/91ab/GX011507_26a25 out/ still empty (claims time out ~09:27Z -> if still empty then, requeue via film_queue.sh livefull); d678405 out/ dir, no LIVE yet;
  00be8c5b/6899141a LIVE still pre-pkg6. 6dd test 3725252 at L1 (07:33Z start) + pub 3813243; live fleet 409624; collector 2862792. load 25/32. No OUT entry.
## Next session: same as session 88 list; ~09:30Z: report + stale pkg6 claim check.
## Session 92 (2026-11-15 08:33-08:37Z)
- inbox: nothing new after 07:35Z. claims_kit = raw_88898040 only (61ffc4dc claim gone; queue already pulled). No v3 kit publish yet.
- 6dd test 3725252: export done 08:33Z, isaac_check running; pub 3813243 waits. Live fleet 409624, collector 2862792 alive. load 14/32.
- pkg6 pool: 3 band-4 a9086f livefull jobs (b9f2/77a9/91ab hashed names 39bd46eb/6e6b4618/eed145f5) still claimed since 05:27Z; GX011507_26a25 claimed 06:43Z;
  band-6 queued: 60db4f82 (d678405), 61e74e00 (00be8c5b), afdd41e2 (6899141a). d678405 out/ = old 11-14 00:54Z bundle. No OUT entry.
## Next session: ~09:30Z report + stale claim check (if the 3 band-4 jobs still claimed w/o out/ after ~09:30Z -> requeue livefull); 6dd result; rest as session 88 list.
## Session 93 (2026-11-15 08:50-08:53Z)
- inbox: nothing new after 07:35Z. claims_kit = raw_88898040 only. No v3 kit publish yet (latest kit_inputs 07:41Z = v2).
- pkg6: 77a9ce61 ACC faeb6dd5 08:45Z (l4j live fleet). Pool: 39bd46eb/eed145f5 claimed 05:27Z (timeout ~09:27Z), 6e6b4618 re-claimed 08:29Z, GX011507_26a25 06:43Z.
  b9f2/91ab/GX011507_26a25/d678405 no pkg6 LIVE yet; 00be8c5b/6899141a still pre-pkg6.
- 6dd test 3725252 in L1 (logs 08:44Z) + pub 3813243; live fleet 409624; collector 2862792. load 22/32. No OUT entry.
## Next session: ~09:30Z report + stale claim check (39bd46eb/eed145f5 still claimed w/o out/ -> requeue livefull); 6dd result; rest as session 88 list.
## Session 94 (2026-11-15 09:06-09:09Z)
- inbox: nothing new after 07:35Z. claims_kit = raw_88898040 only (no queue match). No v3 kit publish yet.
- pkg6 pool: the pool re-claims timed-out jobs by itself: eed145f5 (91ab9c25?) re-claimed 09:05Z, 6e6b4618 08:29Z; GX011507_26a25 job is back in queue/; 39bd46eb claimed since 05:28Z
  (times out ~09:28Z). So no manual requeue needed; just watch for faeb6dd5 LIVE. GX011440 5_ livefull a9086f also claimed.
- 6dd test 3725252 in L1 (logs 09:01Z) + pub 3813243; live fleet 409624; collector 2862792. load 25/32. No OUT entry.
## Next session: ~09:30Z progress report (ACC list since 07:38Z, pkg6 pool status); 6dd result; rest as session 88 list.
## Session 95 (2026-11-15 09:22-09:30Z)
- inbox: nothing new after 07:35Z. 6dd5c6df PUBLISHED 09:11:44Z (usda cd27c344); 6dd test/pub procs exited. OUT 09:28Z progress report.
- 77a9ce61: 08:45Z ACC moved to out_prev by pool livefull re-claim (eed145f5 09:05Z) -> rerun on same pipe; restore happens on FAIL.
- pkg6 pool still running: b9f2 (6e6b4618 08:29Z), 91ab (39bd46eb), GX011507_26a25 (09:11Z); band 6 queued d678/00be/6899. claims_kit = raw_88898040 only. No v3 kit publish yet.
- Alive: live fleet 409624, collector 2862792. load 18/32.
## Next session: pkg6 pool LIVE (77a9 rerun, b9f2, 91ab, GX011507_26a25 -> then remove from tools/wait_live.txt); first v3 kit publish check; fc14 tri3 goal; 019fea70 src; report ~11:30Z.
## Session 96 (2026-11-15 09:39-09:45Z)
- inbox: nothing new after 07:35Z. claims_kit = raw_88898040 only. No v3 kit publish yet. Ledger: only isaac level2gap changes (08:57Z) -> no rebase.
- Pool job ids: 39bd46eb=91ab9c25, 6e6b4618=b9f27076, eed145f5=77a9ce61. 91ab9c25 livefull a9086f TIMED OUT (240 min, FAILED_ in done/, not requeued; bag scene, slow bag_base).
  -> running on l4j (no timeout): livefull_one.sh pid logs/lf91ab_0940.pid (1315012), out logs/lf91ab_0940.out, claim claims_livefull written by l4j.
- Still claimed in pool: b9f2 (6e6b4618, 08:29Z; times out ~12:29Z -> if FAILED again, run it on l4j the same way), 77a9 (eed145f5 09:05Z), GX011507_26a25 (09:11Z).
- Live fleet 409624, collector 2862792 alive. load 7/32.
## Next session: 91ab result; b9f2/77a9/GX011507_26a25 pkg6 LIVE (remove GX011507 from wait_live when in); v3 kit check; fc14 tri3 goal; 019fea70 src; report ~11:30Z.
## Session 97 (2026-11-15 09:56-09:59Z)
- inbox: nothing new after 07:35Z. claims_kit = raw_88898040 only; fg1 kit_inputs run 09:31Z for raw_88898040 (likely first v3 publish -> check out/ VERIFY release_record + staging DIFF.patch next session).
- pkg6: 91ab9c25 running on l4j (1315012, live_one via livefull); pool claimed b9f2 (6e6b4618 08:29Z), 77a9 (eed145f5 09:05Z), GX011507_26a25 (09:11Z); no faeb6dd5 LIVE yet for these 4.
- Live fleet 409624, collector 2862792 alive. load 14/32. No OUT entry.
## Next session: same as session 96 list; check raw_88898040 v3 kit publish; report ~11:30Z.
## Session 98 (2026-11-15 10:12-10:17Z)
- inbox: nothing new after 07:35Z. raw_88898040 out/ ACC 09:28Z = fg1 kit v2 run (inputs 07:22Z, no release_record); a 2nd fg1 kit run (inputs 09:31Z, probably v3) in progress -> check its out/ VERIFY release_record + staging DIFF.patch.
- pkg6: 91ab9c25 on l4j (1315012) at L1 base (10:13Z). Pool claimed: b9f2 (6e6b4618 08:29Z, s12), 77a9 (eed145f5 09:05Z, s1; 08:45Z bundle in out_prev), GX011507_26a25 (09:11Z, s13). out/ dirs for b9f2/91ab/GX011507_26a25/77a9 absent (normal while running).
  00be8c5b/6899141a still pre-pkg6 (band-6 jobs queued); d678405 out/ dir w/o LIVE.
- Ledger last 08:59Z (isaac level2gap) -> no rebase. No 019fea70 src, no tri3 fc14 goal. Live fleet 409624, collector 2862792 alive. load 6/32. No OUT entry.
## Next session: same as session 96 list; v3 kit check on raw_88898040 2nd run; report ~11:30Z.
## Session 99 (2026-11-15 10:29-10:32Z)
- inbox: nothing new after 07:35Z. pkg6: b9f27076 ACC faeb6dd5 10:23Z (pool s12) -> add to next report. 77a9ce61/91ab9c25/GX011507_26a25/d678405 no pkg6 LIVE yet
  (91ab on l4j 1315012; 77a9 + GX011507_26a25 pool reruns). 00be8c5b (68b518aa) / 6899141a (e6f40d99) still pre-pkg6, band-6 jobs queued.
- raw_88898040: 2nd fg1 kit run (inputs 09:31Z) not published yet; out/ still v2 (no release_record). claims_kit = raw_88898040 only. Ledger last 08:59Z -> no rebase.
- Alive: live fleet 409624, 91ab 1315012, collector 2862792. load 13/32. No OUT entry.
## Next session: same as session 96 list; report ~11:30Z (add b9f27076 to pkg6 published list).
## Session 100 (2026-11-15 10:45-10:52Z)
- inbox: nothing new after 07:35Z. load 51/32 (mostly other agents' pool L2/f7ctf jobs on l4j).
- RACE: l4j live fleet (409624) started a 2nd live_one for 91ab9c25 at 10:36Z while lf91ab (1315012, livefull) ran -> killed the duplicate tree (logs/kill_91ab_dup_1046.pids).
  lf91ab attempt 4 re-exported cleanly at 10:41-10:43Z (rm -rf out/ first) -> its bundle is its own. Added 91ab to tools/wait_live.txt; live_one.sh 4b7c8b62 (bak_1050)
  skips plain live runs while claims_livefull/<sid> exists (local only; add to the pool toolkit at the next rebuild).
- Live fleet loop 409624 STOPPED (load); its child 8b05e381 finishes. Restart when load < 30: FR_RUNNER=live_one.sh FR_DONE=LIVE FR_CLAIMS=claims_live nohup bash tools/fr_fleet.sh tools/q_live.txt 2 0 > /dev/null 2>&1 & echo $! > fleet_live.pid
- pkg6: 77a9/GX011507_26a25/d678405 no LIVE yet; 00be8c5b/6899141a pre-pkg6. claims_kit = raw_88898040 only. No 019fea70 src, no tri3 fc14 goal.
## Next session: 91ab result (remove from wait_live after); restart live fleet if load ok; pkg6 rest; v3 kit check; report ~11:30Z (mention 91ab race fix).
## Session 101 (2026-11-15 11:02-11:05Z)
- inbox: nothing new after 07:35Z. 91ab9c25 l4j livefull (1315012) at L1 patched. b9f27076 ACC faeb6dd5 10:23Z (already reported). 77a9/GX011507_26a25/d678405 no LIVE yet;
  00be8c5b (68b518aa) / 6899141a (e6f40d99) still pre-pkg6. claims_kit = raw_88898040 only.
- load 24/32 -> l4j live fleet RESTARTED 11:03Z (pid fleet_live.pid 1806803, 2 lanes; GX011507_26a25 + 91ab still held in tools/wait_live.txt). Old child 8b05e381 (1041678) still finishing. Collector 2862792.
## Next session: 91ab result (remove from wait_live); pkg6 rest; v3 kit check; report ~11:30Z (b9f27076 published, 91ab race fix, fleet restart).
## Session 102 (2026-11-15 11:17-11:19Z)
- inbox: nothing new after 07:35Z. load 102/32 (pool jobs of other agents) -> l4j live fleet loop 1806803 KILLED again; children (019ff200 seg_2/seg_5 exports, 8b05e381) finish.
- 91ab: restarted fleet wrote out/91ab LIVE "held: paired goal" at 11:03Z (wait_live); lf91ab 1315012 (at L1 base) overwrites it at the end. out/91ab currently only LIVE (bundle uploads at end).
  live_one.sh cb340e5d (bak_1120): livefull/kit guards now BEFORE the wait_live hold (no 'held' marker over a livefull run). Pool toolkit still old -> include at next rebuild.
- OUT 11:19Z progress report. claims_kit = raw_88898040 only.
## Next session: lf91ab result (then remove 91ab from tools/wait_live.txt); restart live fleet only if load < 30 (cmd in session 100); pkg6 pool rest; v3 kit check; fc14 tri3 goal; 019fea70 src; report ~13:30Z.
## Session 103 (2026-11-15 11:34-11:40Z)
- inbox: nothing new after 07:35Z. claims_kit = raw_88898040 only.
- lf91ab (1315012): first fr_scene attempt NOT accepted (rest_patched FAIL: charm_21 drift 113.6 mm, L1 16/18 = base); fr_scene fallback ladder re-exporting since 11:33Z. Leave it running.
  If the whole ladder fails -> real pkg6 regression on 91ab (charm_21) -> report to f7c/coordinator in OUT (out_prev bundle restored by live_one).
- Pool pkg6: 77a9 (eed145f5) + GX011507_26a25 still claimed; band-6 d678/00be/6899 queued; 00be8c5b/6899141a LIVE still pre-pkg6.
- load 19/32 -> l4j live fleet RESTARTED 11:36Z (pid fleet_live.pid 2079803). Collector 2862792. No OUT entry.
## Next session: lf91ab ladder result; pkg6 pool rest; v3 kit check; fc14 tri3 goal; 019fea70 src; report ~13:30Z (fleet restart, 91ab status).
## Session 104 (2026-11-15 11:50-11:53Z)
- inbox: nothing new after 07:35Z. lf91ab (1315012) fr_scene ladder at L1 (logs/<sid>/l1_*). 77a9ce61 ACC faeb6dd5 11:43Z (pkg6 done -> next report).
- claims_kit: raw_88898040 gone; new 0953fb97 (fg1 l4k 11:45Z) -> no matching queue/claimed pool jobs; l4j live_one guard skips it.
- GX011507_26a25/d678405/91ab no LIVE yet; 00be8c5b (68b518aa) / 6899141a (e6f40d99) still pre-pkg6. Live fleet 2079803, collector 2862792. load 19/32. No OUT entry.
## Next session: same as session 103 list; report ~13:30Z (77a9ce61 pkg6 ACC, 91ab status).
## Session 105 (2026-11-15 12:02-12:07Z)
- inbox 12:02Z (NOTEs for other VMs must be '## <UTC> REQUEST: relay to <agents>') handled: OUT 12:05Z relay for tri3 (fc14), fg1 (kit/start, 0ebed0ea), and f7c (test twins). RULE: always use the relay header for other agents.
- 91ab9c25 pkg6 ACCEPTED faeb6dd5 11:56Z (usda 0aa88db6, L1 16/18 = base). Removed from tools/wait_live.txt (bak_1205). lf91ab done.
- claims_kit = 0953fb97 only. Ledger last 10:36Z (isaac L2) -> no rebase. Live fleet 2079803, collector 2862792. load 25/32.
## Next session: GX011507_26a25 pkg6 LIVE -> remove from wait_live; band 6 d678/00be/6899; v3 kit check; fc14 tri3 goal; 019fea70 src; report ~13:30Z.
## Session 106 (2026-11-15 12:18-12:22Z)
- inbox: nothing new after 12:02Z. load 44/32 -> l4j live fleet loop 2079803 KILLED (children 8b05e381, 019ff200 seg_2/seg_5, EM1-1129 finish). Restart when load < 30 (cmd in session 100).
- claims_kit now 8 (pool runners s1/s8/s11/s14 + l4/l4j/l4k kit runs: EM1-0728, 04e8f42b, d69e0064, 019fd9b5 seg_2, GX011103, GX011137, GX011128, b9f27076) -> no matching film jobs in jobpool queue/claimed.
- GX011507_26a25 pkg6 job still claimed; band-6 d678/00be/6899 queued; 00be8c5b (68b518aa) / 6899141a (e6f40d99) LIVE still pre-pkg6. Ledger 12:14Z isaac level2gap only -> no rebase.
## Next session: restart live fleet if load < 30; GX011507_26a25 LIVE -> remove from wait_live; kit-claim vs queue check; v3 kit check; fc14 tri3 goal; 019fea70 src; report ~13:30Z.
## Session 107 (2026-11-15 12:34-12:37Z)
- inbox: nothing new after 12:02Z. load 34/32 -> live fleet stays stopped (children 8b05e381, 019ff200 seg_5, EM1-1129 still running). Collector 2862792 alive.
- claims_kit now: 04e8f42b b9f27076 d69e0064 019fd5b1 t0265, 019fe5b7 t0251, 019feb95 t0275, 019ffb05 t0000, 019ffdd5 seg_4 -> no matching film jobs in queue/claimed (406 film jobs).
- pkg6: GX011507_26a25 livefull still claimed (no out/); band-6 d678/00be/6899 livefull queued; 00be8c5b (68b518aa) / 6899141a (e6f40d99) LIVE still pre-pkg6. Ledger 12:14Z isaac only -> no rebase. No OUT entry.
## Next session: same as session 106 list; report ~13:30Z.
## Session 108 (2026-11-15 12:50-12:59Z)
- inbox: nothing new after 12:02Z. GAP FIXED: bec580c8 band-6 live job (a9086f) was still queued -> pulled (pooljob/old_queue_hold_1255/); bec580c8 + 019ff5d7 seg_2 + 0ebed0ea
  added to tools_dist/wait_live.txt + wait_livefull.txt (35 lines, backups /tmp only) + local tools/wait_live.txt (bak_1255). out/bec580c8 untouched (11-13). OUT 12:58Z.
- Live fleet restarted 1 lane (pid fleet_live.pid 2693255); older lane jobs 8b05e381 / 019ff200 seg_5 / EM1-1129 still running (progressing). Collector 2862792. load 27/32.
- claims_kit 7 (b9f2, d69e, raw_b1c4600e17c0, 019fe5b7 t0251, 019feb95 t0275, 019ffb05 t0000, 019ffdd5 seg_4): no film jobs match in queue/claimed.
## Next session: GX011507_26a25 LIVE -> remove from wait_live; band-6 d678/00be/6899; raise fleet to 2 lanes when the old lane jobs finish and load < 30; v3 kit check; fc14 tri3 goal; 019fea70 src; report ~13:30Z.
## Session 109 (2026-11-15 13:07-13:12Z)
- inbox: nothing new after 12:02Z. RACE again: 2 live_one for 8b05e381 (old 1041678 4 h + fleet's new 2707592 via >120 min claim takeover) -> killed both trees
  (logs/kill_8b05_dup_1310.pids), local out moved to out_killed_8b05_1310, claim gone; out_prev has the 11-14 23:51Z ACC bundle. Fleet redoes it.
  live_one.sh 1f29b893 (bak_1312): same-host process guard (busy if another live_one/livefull_one/fr_one/fr_scene for sid runs here). Add to pool toolkit at next rebuild.
- Live fleet: 2693255 (1 lane) + 2nd loop 2811576 (1 lane, pid fleet_live2.pid). Collector 2862792. OUT 13:10Z progress report.
- claims_kit 5 (b9f2, d69e, 019feb95 t0275, 019ffb05 t0000, 019ffdd5 seg_4). pkg6 pending: GX011507_26a25 (claimed), d678405, 00be8c5b, 6899141a (band-6 queued).
## Next session: GX011507_26a25 LIVE -> remove from wait_live; band-6 pkg6; kit-claim vs queue check; v3 kit check; fc14 tri3 goal; 019fea70 src; stop a fleet loop if load > 38; report ~15:30Z.
## Session 110 (2026-11-15 13:23-13:26Z)
- inbox: nothing new after 12:02Z. load 41/32 -> killed 2nd live fleet loop 2811576 (its child finishes); fleet 2693255 (1 lane) + collector 2862792 remain.
- claims_kit: b9f2, d69e, 019ffdd5 seg_4 -> no matching film jobs in queue/claimed. pkg6 pending: GX011507_26a25 (a9086f job queue/lock), d678405 (no LIVE), 00be8c5b (68b518aa) / 6899141a (e6f40d99) pre-pkg6. No OUT entry.
## Next session: restart fleet_live2 if load < 30 (FR_RUNNER=live_one.sh FR_DONE=LIVE FR_CLAIMS=claims_live nohup bash tools/fr_fleet.sh tools/q_live.txt 1 0 ... > fleet_live2.pid); rest as session 109 list; report ~15:30Z.
## Session 111 (2026-11-15 13:28-13:34Z)
- inbox 13:28Z (1zb tf2: fleet 629ca18c, film pipe 05fb206e) handled -> OUT 13:33Z. Rebased 13:28:56Z -> 05fb206e (exact match). Toolkit+kit LATEST 08f12c7a (no bulk repost: tf2 = identity w/o sticks).
- tf2 list: pool livefull band 4 (pooljob/tf2_1330/p4.txt): 019ff5d0 seg_2 t0000, 150570 seg_3 t0055, reka 76c672b0 t0370, GX011526 -> watch out/<sid>/LIVE pipe=05fb206e.
  Fixer-kit bundles 3696cdb0 + 019fd9b5 seg_2 (paired goals): KIT_DRY=1 on l4j (film_reexport/kit_tf2/run.sh, pid kit_tf2/pid, per-sid run.out, results B/verify_kit/<sid>/).
  When DRY_ACCEPTED -> '## REQUEST: relay to <owner fixer>' (owner = who ran kit_inputs 12:0xZ/12:18Z; check kit_inputs/claims): republish via kit 08f12c7a or OK me to publish with PUBLISH_PAIRED_OK.
- In-flight tagger tools/fix_inflight_1328.sh (logs/fix_inflight_1328.pid 2966012): 8b05e381, 019ff200 seg_5, EM1-1310 (host-matched).
- Live fleet loop 2693255 KILLED (load 37). Restart when load < 30 (cmd in session 100, 1 lane). Collector 2862792.
## Next session: kit_tf2 results -> REQUEST owner; tf2 pool LIVE x4; restart fleet if load < 30; pkg6 pending (GX011507_26a25, d678/00be/6899); report ~15:30Z.
## Session 112 (2026-11-15 13:33-13:35Z)
- inbox: nothing new after 13:28Z. kit_tf2 (2985165) running KIT_DRY on 3696cdb0 (export starting) then 019fd9b5 seg_2. fix_inflight_1328 2966012, collector 2862792 alive.
- load 30/32 -> live fleet stays stopped. No OUT entry.
## Next session: same as session 111 list; report ~15:30Z.
## Session 113 (2026-11-15 13:49-13:51Z)
- inbox: nothing new after 13:28Z. tf2: reka 76c672b0 t0370 ACC pipe=05fb206e 13:38Z (pool s10; marker says shared=b91c4766 = runner's live copy, pipe pinned OK).
  019ff5d0/150570/GX011526 no LIVE yet. kit_tf2 (2985165) KIT_DRY on 3696cdb0 still exporting. fix_inflight_1328 2966012, collector 2862792 alive.
- load 35/32 -> live fleet stays stopped. No OUT entry.
## Next session: same as session 111 list; report ~15:30Z.
## Session 114 (2026-11-15 14:04-14:18Z)
- inbox: nothing new after 13:28Z. kit_tf2 DONE: 3696cdb0 (usda d9ce6181, L1 16/16) + 019fd9b5 seg_2 (6ca921f4, 4/4) DRY_ACCEPTED in B/verify_kit/<sid>/.
  Owner = f7c (published both at 12:18Z/12:26Z via kit v3) -> OUT 14:15Z REQUEST relay to f7c (rec: f7c republishes via kit 08f12c7a; else OK me with PUBLISH_PAIRED_OK).
- tf2 pool: 150570 seg_3 ACC (ef0a2fed, 5/5), reka 76c672b0 ACC (ded06cf9, 5/8 vs shipped 4/8), GX011526 claimed (08f12c).
  019ff5d0 seg_2 t0000 got a FALSE "no src" SKIP (gsutil stat killed on s10) -> filmjob.sh 0619d29c (bak_1410) retries the src gate 3x, uploaded filmjob_0619d29c.sh;
  reposted 4_film_livefull_..._08f12c; pulled stale 6_film_live a9086f for that sid (pooljob/old_queue_tf2_1415/). Other skipped-no-src results may be false too -> grep RESULT 'no src' + check B/src when time allows.
- OUT 14:15Z: first written with placeholder usda/L1 numbers for 150570/reka; corrected in place within minutes. RULE: read values before writing OUT.
- Live fleet restarted 1 lane 14:17Z (pid fleet_live.pid 3239176). fix_inflight_1328 2966012, collector 2862792 alive. Ledger 14:03Z isaac L2 only -> no rebase. claims_kit b9f2, d69e (no queue matches).
## Next session: f7c answer on 3696/019fd9b5; GX011526 + 019ff5d0 LIVE (pipe 05fb206e); audit other pool 'no src' SKIPs; stop the fleet if load > 38; report ~15:30Z.
## Session 115 (2026-11-15 14:22-14:31Z)
- inbox: nothing new after 13:28Z. tf2 GX011526 FAILED on 05fb206e (pool s11 14:17Z): release_liner containment pass->fail (L1 3/4; the 04:16Z 68b518aa bundle got 4/4, restored in out/). OUT 14:29Z relay to f7c/1zb.
- No-src audit of 384 pool RESULTs: 3 false holds (019feff9 seg_3, 019fd6c0 seg_1 t0249, GX011319_8c567b0a34bc) -> LIVE moved to LIVE_held_falsenosrc_1430, stale claims_live removed,
  reposted band 4 live 08f12c (pooljob/nosrc_false_1430.txt). Video_08923159b4a5 no-src was old, now ACC. 019ff5d0 already reposted (s114).
  GOTCHA: film_queue skips if out/<sid>/<DONE> exists, even a 'held' LIVE -> move the marker aside first.
- claims_kit now: b9f2, d69e, raw_3696cdb0 (f7c republishing 3696 via kit?).
- load 50/32 -> live fleet loop 3239176 KILLED (child finishes). Restart when load < 30 (cmd in session 100, 1 lane). fix_inflight_1328 2966012, collector 2862792 alive.
## Next session: f7c answer on 3696/019fd9b5 + GX011526; 019ff5d0 tf2 LIVE; the 3 reposted live results; restart the fleet if load < 30; report ~15:30Z.
## Session 116 (2026-11-15 14:29-14:3xZ)
- inbox 14:25Z (kit POOL MODE) handling: film_reexport/kit/publish_fix.sh.new (md5 cca890cf; bak_1430) = KIT_POOL=1: caller runs all input checks + paired hold, holds claims_kit
  'kitpool:<job>', uploads inputs to kit_inputs/<sid>/<RUN>/, uploads itself as B/kit/publish_fix_<md5>.sh, posts queue/4_film_kitpool_<sidtail>_<RUN>.md (Runner: bash, Result: self,
  Timeout 360). Runner side = same script with KIT_POOL_JOB/KIT_RUN (work dir ~/rss/pool/<job>/kit, RESULT.md via EXIT trap, kit.log + run.out to jobpool/out/film/<job>/).
  TEST posted 14:31Z: KIT_DRY=1 GX011128 base __tri1, job kitpool_y__GX011128_c1649ebaf7a7_20261115T143147Z -> watch jobpool/out/film/<job>/RESULT.md + verify_kit/<sid>/.
  When DONE (DRY_ACCEPTED): mv kit/publish_fix.sh.new kit/publish_fix.sh; gsutil cp it to B/kit/publish_fix.sh; append README pool section; OUT '## REQUEST: relay to all fixers'.
- load 46/32 (others' pool work) -> live fleet stays stopped (cmd in session 100). Collector 2862792, fix_inflight_1328 2966012 alive.
## Next session: kitpool test result -> install + announce; f7c answer 3696/019fd9b5 + GX011526; 019ff5d0 + 3 reposted live results; restart fleet if load < 30; report ~15:30Z.
## Session 117 (2026-11-15 14:48-15:00Z)
- inbox: nothing new after 14:25Z. Kitpool test job 4_film_kitpool_y__GX011128_..._20261115T143147Z claimed 14:34Z, no RESULT yet -> next session: if DONE, install publish_fix.sh.new + README + relay to all fixers.
- 019ff5d0 tf2 ACC (3d9d900d, 5/5); GX011319 false-nosrc repost ACC; 019feff9/019fd6c0 pending. GX011507_26a25 pkg6 pool FAIL 14:29Z (rest_patched rigid 30 mm); fg1 kit claim (l4k 14:37Z) -> keep in wait_live, no rerun.
- claims_kit: 7ea35b0d, GX011128 (my test), GX011507_26a25, d69e -> no matching film jobs in queue (only 3 livefull band-6 left: d678/00be queued, 6899 claimed).
- load 48/32 -> live fleet stopped. OUT 14:58Z. TIP: scanning job contents: list film_livefull only + xargs -P8 (serial loop over all queue files times out).
## Next session: kitpool result -> install+relay; f7c answer 3696/019fd9b5 + GX011526; restart fleet if load < 30; report ~15:30Z+ only if new results.
## Session 118 (2026-11-15 15:02-15:06Z)
- inbox: nothing new after 14:25Z. Kitpool test DRY_ACCEPTED (s3, 14:59Z) -> INSTALLED kit v4 publish_fix.sh cca890cf (local + B/kit/, .md5, README pool section;
  v3 kept as B/kit/publish_fix.sh.v3_74a5553d, local bak_1430). OUT 15:05Z relay to all fixers. Pool-mode item DONE.
- 019feff9 seg_3 false-nosrc repost ACC pipe 05fb206e; 019fd6c0 seg_1 t0249 pending. claims_kit: GX011507_26a25 (fg1 l4k), d69e (l4). load 30/32 -> fleet stays stopped.
## Next session: first real (non-dry) kitpool publish by a fixer -> check out/ VERIFY + staging; f7c answer 3696/019fd9b5 + GX011526; 019fd6c0 LIVE;
  restart fleet if load < 30 (cmd in session 100); pkg6 band-6 d678/00be/6899; report ~17:00Z.
## Session 119 (2026-11-15 15:07-15:25Z)
- inbox 15:07Z (kit v3 gap: staging needs results/after/level1/level1_result.json) handled: kit v5 publish_fix.sh c12678de (bak_1510; B/kit/publish_fix.sh.v4_cca890cf,
  B/kit/publish_fix_c12678de.sh, .md5, README v5 section). Backfill tools/backfill_l1staging.sh SID FSD -> 24 kit publishes (kit/backfill_1515_pairs.txt, out kit/backfill_1515.out):
  21 written, 3 same. OUT relay to all fixers.
- RULE: do not pkill -f with a pattern that matches your own shell (killed my own waiter once); kill by PID only.
## Next session: release agent re-scan result; first v5 real publish check (staging results/after/level1/); f7c answer 3696/019fd9b5 + GX011526; 019fd6c0 LIVE;
  restart fleet if load < 30 (cmd in session 100); pkg6 band-6 d678/00be/6899; report ~17:00Z.
## Session 120 (2026-11-15 15:19-15:24Z)
- inbox: nothing new after 15:07Z. 00be8c5b pkg6 ACC faeb6dd5 15:15Z (pool s7) -> next report. 019fd6c0 seg_1 t0249 repost claimed (no out/ yet). Ledger 15:13Z isaac L2 only -> no rebase.
- Pulled duplicate queued 6_film_live a9086f for d678405 (its livefull a9086f is claimed) -> pooljob/old_queue_dup_1520/. 6899141a livefull claimed.
- claims_kit: 6dd5c6df, 77a9ce61, GX011507_26a25, d69e -> no matching film jobs in queue/claimed. load 37/32 -> live fleet stays stopped. No OUT entry.
## Next session: same as session 119 list; report ~17:00Z (00be8c5b pkg6 ACC, d678/6899 results).
## Session 121 (2026-11-15 15:31-15:42Z)
- inbox 15:31Z (film-resolution batch 39fc7ea2 + b0d62d1d + raw_81aae000; owner me, f7c on contact) HANDLING. Hook tools/hooks/fr_filmres.py (ea9cd61f): FR_FILMRES_EDGE/MATCH
  -> per-entity cloth_sim_edge split. fr_one_test.sh records FR_FILMRES_* in exporter_env (bak_1540).
  39fc test: FR_TWIN_URL=B/test_twins/<sid>/twin FR_EXPORT_MOD=fr_filmres FR_FILMRES_EDGE=0.0045 FR_FILMRES_MATCH=pouch fr_one_test.sh <sid> 1
  (pid logs/filmres_39fc.pid 4133725, -> B/verify_test/<sid>/). Export OK 15:37Z (pouches 4.5/4.07 mm). OUT 15:40Z.
  NEXT: result -> if ACC: add hook to toolkit (check build_tk.sh includes tools/hooks + kit passes FR_EXPORT_MOD/FR_FILMRES_*), build_tk --upload, copy to B/kit/,
  '## REQUEST: relay to fg1, f7c' NOTE with toolkit id + verify_test path + exact env. Then b0d6 (needs f7c soft contact) and 81aae (r 1.1 mm -> ~3.6 mm < 4 mm calib floor: decide).
- NOTE: raw_81aae0002258 out/ ACC 14:45Z pipe=68b518aa (pool s6, old toolkit) -> stale-pipe? check vs tf2/pkg6 relevance.
- Live fleet restarted 1 lane 15:33Z (pid fleet_live.pid 4138153). Collector 2862792, fix_inflight_1328 2966012.
## Session 122 (2026-11-15 15:39-15:45Z)
- inbox: nothing new after 15:31Z. 39fc filmres test (4133725) running gates (export ok 15:37Z). Live fleet 4138153 (1 lane), collector 2862792, fix_inflight_1328 2966012. load 24/32.
- PREP kit v6: kit/publish_fix.sh.new = v5 + FR_EXPORT_MOD/FR_FILMRES_* passthrough into KIT_POOL jobs (local runs inherit env already; toolkit tar already includes tools/hooks).
  On 39fc ACC: mv publish_fix.sh.new publish_fix.sh; build_tk.sh --upload; copy tarball+MANIFEST+LATEST + publish_fix.sh (+publish_fix_<md5>.sh, .md5, README v6 line) to B/kit/;
  OUT '## REQUEST: relay to fg1, f7c' (toolkit id, verify_test path, env FR_EXPORT_MOD=fr_filmres FR_FILMRES_EDGE=0.0045 FR_FILMRES_MATCH=pouch). Then b0d6 / 81aae.
## Next session: 39fc result -> above; rest as session 119 list; report ~17:00Z.
## Session 123 (2026-11-15 15:43-15:47Z)
- inbox 15:43Z (f7c fed-pin FYI) noted, no action. 39fc filmres test (4133725) at roundtrip (export ok). Live fleet 4138153, collector 2862792, fix_inflight_1328 2966012. load 22/32.
- Started b0d62d1d filmres-only test (no f7c contact yet; resolution part only): FR_EXPORT_MOD=fr_filmres FR_FILMRES_EDGE=0.0045 FR_FILMRES_MATCH=bag fr_one_test.sh <sid> 1
  (pid logs/filmres_b0d6.pid 40781, out logs/filmres_b0d6.out) -> B/verify_test/<sid>/ only. Bags bag_1..3 cells 16x14 on 115 mm (~7 mm edges before).
## Next session: 39fc result -> kit v6 steps (session 122); b0d6 filmres result (data for f7c contact); 81aae floor decision; report ~17:00Z.
## Session 124 (2026-11-15 16:00-16:03Z)
- inbox: nothing new after 15:43Z. 39fc filmres test (4133725) passed roundtrip + isaac_check strict, now at bag_base. b0d6 filmres test (40781) at isaac_check.
- load 46/32 -> live fleet loop 4138153 KILLED (child finishes). Restart when load < 30 (cmd in session 100, 1 lane). Collector 2862792, fix_inflight_1328 2966012 alive. No OUT entry.
## Next session: 39fc result -> kit v6 steps (session 122); b0d6 filmres result (data for f7c contact); 81aae floor decision; report ~17:00Z.
## Session 125 (2026-11-15 16:01-16:09Z)
- inbox 16:01Z (tri1 asks 8b05e381 status) handled -> OUT 16:08Z relay to tri1 (ETA ~16:45-17:15Z). 8b05 runs on l4j: orphan lane 2896053 -> live_one 2896055 -> fr_scene 2935849 -> fr_one 4181256
  (export 15:38-15:43Z on 05fb206e, now bag tests). When LIVE lands: OUT '## REQUEST: relay to tri1' with usda md5 + L1 (or the fail reason).
- KILLED tagger fix_inflight_1328 (2966012): 8b05 + 019ff200 seg_5 current attempts re-exported AFTER the swap (real 05fb206e); EM1-1310 already tagged 14:20Z. No tags needed now.
- Orphan lane subshells (single job each, end after it): 4941 (EM1-1343), 1864918 (019ff200 seg_5, at L1), 2896053 (8b05). No fleet loop running. load 42/32 -> started nothing.
- 39fc (4133725) + b0d6 (40781) filmres tests at bag_base. Collector 2862792.
## Next session: 8b05 result -> relay tri1; 39fc filmres result -> kit v6 steps (session 122); b0d6 result; 81aae floor decision; restart live fleet if load < 30; report ~17:00Z.
## Session 126 (2026-11-15 16:17-16:20Z)
- inbox: nothing new after 16:01Z. 8b05 (fr_one 4181256) at L1 base (bag tests done 16:12Z), no LIVE yet -> relay tri1 when it lands. 39fc filmres (4133725) at L1 base; b0d6 filmres (40781) at bag_patched.
- claims_kit: 6dd5c6df, 77a9ce61, GX011507_26a25, 019fd5ca seg_2 (new) -> only an old 4_film_fr019fd5ca_c90c lock in claimed/ (session 41 job, harmless). Ledger 15:47Z isaac L2 only -> no rebase.
- load 31/32 -> live fleet stays stopped. Orphan lanes 1864918, 2896053 still alive; collector 2862792. No OUT entry.
## Next session: 8b05 LIVE -> relay tri1 (usda md5 + L1); 39fc result -> kit v6 steps (session 122); b0d6 result; 81aae floor decision; restart fleet if load < 30; report ~17:00Z.
## Session 127 (2026-11-15 16:26-)
- inbox 16:25Z (fg1 kit bug: fr_apply_start leaves manifest body_poses_xyz_xyzw stale -> isaac_check strict t0 fail) HANDLING.
  Fix draft tools/fr_apply_start.py.new (bak_1630): world poses of all manifest bodies before/after the write (UsdGeom.XformCache); changed ones get the new
  world pose in manifest.json, old values in start_change.json (manifest_poses_old, _updated, _max_move_m, manifest md5 before/after). isaac_check untouched.
  tools/fr_one_test.sh.new (bak_1640) adds those keys to VERIFY.start_change. Unit test start_test2/run.sh (pid start_test2/pid 355777, summary start_test2/summary.txt):
  export kit_inputs twin of GX011507_26a (14:42Z run) + 6dd5c6df (15:14Z run) on 05fb206e, apply start, isaac_check strict.
  When OK: mv .new into place (new inode), build_tk.sh --upload, copy to B/kit/, OUT '## REQUEST: relay to all fixers' + answer fg1 14:50Z (05fb206e vs faeb6dd5 GX poses:
  compare start_test2/<GX>/isaac_noapply/manifest.json with B/out/<GX>/isaac/manifest.json (faeb6dd5); export settle is RSS mujoco_warp, tf2 changes only PhysX stick-film iterations).
- FINDING: export settle (RSS mujoco_warp, --settle 100) nondeterministic for GX loose metal: same twin+pipe twice -> 67/104 bodies >7.5 mm (max 0.25 m). OUT 17:00Z answered fg1.
- 39fc filmres ACCEPTED verify_test (usda 9476132c, L1 64->73/115). b0d6 filmres-only FAIL (L1 17->3, containment) -> needs f7c contact. 8b05 on later fr_scene rung (fr_scene 2935849).
- Test infra: start_test2/apply_check2.sh <sid> (export->isaac_noapply if missing, apply .new (timeout 1800), isaac_check), summary2.txt. ac_gx.pid / ac_6dd.pid.
  fr_one_test.sh.new also has apply timeout 900->1800 (GX apply took >900 s under load).
- After PASS: install fr_apply_start.py + fr_one_test.sh (.new -> mv), kit publish_fix.sh.new (v6 filmres passthrough) -> mv, build_tk.sh --upload, copy kit, README v6, relay all fixers.
- 17:16Z KIT v6 INSTALLED: fr_apply_start.py d87e65f4, fr_one_test.sh 7dae1cd8 (apply timeout 2700), kit publish_fix.sh 709f94ff (bak_1730; B/kit/publish_fix.sh.v5_c12678de),
  toolkit filmtk_6355aa7e (jobpool + B/kit LATEST), README v6. OUT 17:17Z relay all fixers. Test: 6dd strict ok; GX pose fixed but strict false (destination_metal_15 rest drift 24.6 mm = fg1 start) -> told fg1.
- inbox 16:25Z handled (done). 8b05: fr_scene 2935849 rung at L1 (17:16Z), no LIVE yet -> relay tri1 when it lands.
## Next session: 8b05 LIVE -> relay tri1; fg1 GX/6dd real publishes (check out/ VERIFY.start_change has manifest_poses_updated); b0d6 waits f7c contact;
  81aae floor decision (r 1.1 mm); restart live fleet if load < 30 (cmd session 100); report ~19:00Z.
- 17:17Z live fleet restarted 1 lane (pid fleet_live.pid 651075); load 19/32.
## Session 128 (2026-11-15 17:16-)
- inbox 16:31Z (fg1: fc14 pockets coincident start) HANDLING: points z .7408-.7421 vs restShapePoints .7412-.7664 (11 x 2.4 mm) in verify_test (dc981a16), out/ (ab942192, 00:28Z)
  AND shipped NAS src/isaac -> pre-existing, not the pocket hook. Twin authors 0.7418+layer*0.0024 (StackedMailersFlat.surface). export.log: bag_self_contact_not_exported=1.
  Test: FR_SETTLE=0 export_only (pid /tmp/fc14q/eo.pid, -> cosm/<sid>/isaac) to see if --settle 100 collapses it. Script /tmp/fc14q/q2.py <dirs> prints z layers.
- RESULT: --settle 0 export keeps the fc14 stack -> RSS settle (sim.run(100)) collapses it; the exporter copies the state and does not export bag self-contact.
  Detector diag_stackcollapse/scan.py (B/diag/stackcollapse/). Local scan (219 NAS + 183 l4j): fc14 55/55, 8b05e381 loose_half_a/b 66/66 (also in the current 17:22Z re-export),
  borderline 04e8f42b tag pile, GX011116 stock_blanks. OUT 17:24Z relay fg1/tri3/tri1 + DECISION (a) twin fix rec / (b) FR_SETTLE=0.
- Bucket-wide scan running: diag_stackcollapse/run_bucket.sh pid diag_stackcollapse/pid_bucket (749120), out result_bucket.tsv, run_bucket.done when finished
  -> upload to B/diag/stackcollapse/ and add hits to OUT (relay).
- inbox 16:31Z handled.
## Next session: bucket scan result -> upload + OUT; 8b05 LIVE -> relay tri1 (mention the collapse); fg1 GX/6dd real publishes (VERIFY.start_change manifest_poses_updated);
  b0d6 waits f7c contact; 81aae floor decision; live fleet 651075 (1 lane); report ~19:00Z.
## Session 129 (2026-11-15 17:25-17:27Z)
- inbox: nothing new after 16:31Z. Bucket stack-collapse scan 749120 started 17:24Z (72 result lines after 2 min of 619 bundles; done marker diag_stackcollapse/run_bucket.done).
- 8b05: fr_scene 2935849 re-export in progress (roundtrip 17:2xZ), no out/ yet. Live fleet 651075 (1 lane), collector 2862792. load 24/32. No OUT entry.
## Next session: same as session 128 list; report ~19:00Z.
## Session 130 (2026-11-15 17:31-17:36Z)
- inbox 17:31Z (stack-collapse: (a) chosen; Q1 per-twin param?; Q2 split list) handled Q1 -> OUT 17:34Z relay: per-twin (particle_radius R, cells, self_contact);
  fc14 R 0.6 mm / 14.5 mm cells, 8b05 cards R 0.6 mm / 17 mm cells = under-covered. kit README section 'Stacked films collapse' (md5 49d81a03, bak_1740).
- Q2 PENDING: bucket scan 749120 at 419/619 -> when diag_stackcollapse/run_bucket.done: upload result_bucket.tsv to B/diag/stackcollapse/, OUT relay with
  clear (pts_dz < 0.1*rest_dz on most pairs: fc14 mailers, 8b05 loose_half_a/b) vs borderline (piles: 04e8 unsorted_tag_pile, GX011116 stock_blanks) + any new hits.
- 8b05 fr_scene 2935849 still running (no out/ yet) -> relay tri1 when LIVE lands (mention collapse). Live fleet 651075, collector 2862792. load 26/32.
## Next session: scan split list -> OUT; 8b05 LIVE; fg1 GX/6dd publishes; b0d6 waits f7c contact; 81aae floor decision; report ~19:00Z.
## Session 131 (2026-11-15 17:47-17:52Z)
- inbox 17:47Z (kit claim ownership) handled: v6 rel() deleted the claim unconditionally + verify_kit/<sid>/ was shared across runs -> KIT v7 publish_fix.sh 58feefcb
  (bak_1750; B/kit/publish_fix.sh.v6_709f94ff; README v7): owner-checked rel (generation-safe), owns() check before out/ publish, per-run evidence verify_kit/<sid>/run_<RUN>/.
  Old s4 job (6dd5, v5 pinned) can still drop fg1's claim -> recommended stopping it (user). OUT 17:50Z relay.
- Stack-collapse Q2 DONE: bucket scan uploaded to B/diag/stackcollapse/; clear fc14 + 8b05, borderline 04e8 tag pile, GX011116 stock_blanks, 019ff122 (1 pair). OUT 17:50Z relay.
- Running: 8b05 fr_scene 2935849, live fleet 651075 (1 lane), collector 2862792. load 32/32.
## Next session: 8b05 LIVE -> relay tri1; fg1 6dd/GX v7 publishes (VERIFY.start_change manifest_poses_updated; claim ok); b0d6 waits f7c contact; 81aae floor decision; report ~19:00Z.
## Session 132 (2026-11-15 18:05-18:08Z)
- inbox: nothing new after 17:47Z. 8b05 fr_scene 2935849 on a further rung (re-export started ~18:00Z), out/ empty. fg1: 6dd5 kit claim still s4 old job (kit:20261115T151409Z),
  GX011507_26a claim s3 v-run 173445Z; no new publishes yet (6dd out/ = my 09:11Z, GX = 14:29Z pool FAIL record). claims_kit also 39fc7ea2.
- load 16/32 -> 2nd live fleet loop started (pid fleet_live2.pid). Fleet 651075, collector 2862792. No OUT entry.
## Next session: 8b05 LIVE -> relay tri1; fg1 6dd/GX v7 publishes (VERIFY.start_change manifest_poses_updated); b0d6 waits f7c contact; 81aae floor decision; stop fleet_live2 if load > 38; report ~19:00Z.
## Session 133 (2026-11-15 18:21-18:24Z)
- inbox: nothing new after 17:47Z. load 45/32 -> killed fleet_live2 loop 1176437 (child finishes); fleet 651075 (1 lane), collector 2862792 alive.
- 8b05 fr_scene 2935849 at bag_base (18:16Z), no out/ yet. fg1: no new 6dd/GX publishes (6dd out/ = my 09:11Z; GX = 14:29Z pool FAIL). claims_kit: 39fc, 6dd5, GX011507_26a, 019fd5ca seg_2. No OUT entry.
## Next session: 8b05 LIVE -> relay tri1; fg1 6dd/GX v7 publishes (VERIFY.start_change manifest_poses_updated); b0d6 waits f7c contact; 81aae floor decision; report ~19:00Z.
## Session 134 (2026-11-15 18:36-18:38Z)
- inbox: nothing new after 17:47Z. 8b05 fr_scene 2935849 at L1 base (18:31Z, bag tests done), out/ empty -> relay tri1 when LIVE lands.
- claims_kit: 39fc, GX011507_26a (17:37Z), 019fd5ca seg_2; 6dd5 claim gone, no new 6dd/GX publishes (6dd out/ = my 09:11Z; GX = 14:29Z FAIL record).
- Live fleet 651075 (1 lane), collector 2862792. load 25/32. No OUT entry.
## Next session: same as session 133 list; report ~19:00Z.
## Session 135 (2026-11-15 18:45-18:52Z)
- inbox 18:45Z (84d6a129 status) handled -> OUT 18:50Z relay: not ours, plain live ACC 10:36Z faeb6dd5 (L1 2/3, outer_case_1 containment), claim is a leftover.
- 8b05e381 fr_scene ladder FAILED 18:45Z (rest 59 rigid, L1 1/8 vs 2/8; stack collapse) -> relayed to tri1 in the same OUT. Item closed on my side (waits tri1 twin fix -> kit).
- claims_kit: GX011112 (l4f kitpool), GX011507_26a (l4k kitpool), 2 pool kit runs. Live fleet 651075 (1 lane), collector 2862792. load 18/32.
## Next session: fg1 6dd/GX v7 publishes (VERIFY.start_change manifest_poses_updated); b0d6 waits f7c contact; 81aae floor decision; report ~19:00Z+ only if new results.
- 18:52Z fleet_live2 restarted (pid fleet_live2.pid 1499491); kill it if load > 38.
## Session 136 (2026-11-15 19:02-19:04Z)
- inbox: nothing new after 18:45Z. claims_kit: GX011507_26a, 019fd5ca seg_2. No new fg1 6dd/GX publishes (6dd out/ = my 09:11Z; GX = 14:29Z FAIL record).
- Ledger last 17:30Z isaac L2 only -> no rebase. Live fleets 651075 + 1499491 (1 lane each), collector 2862792. load 8/32. No OUT entry.
## Next session: fg1 6dd/GX v7 publishes (VERIFY.start_change manifest_poses_updated); b0d6 waits f7c contact; 81aae floor decision; kill fleet_live2 if load > 38; report ~21:00Z.
## Session 137 (2026-11-15 19:14-)
- inbox 19:14Z (exporter fixes: (1) 84d6a129 snap filter, (2) coiled spring cord 019ff5d7) HANDLING. OUT 19:16Z ETAs (~23:00Z / ~02:00Z).
  Killed fleet_live2 1499491 (load 52). Fleet 651075 (1 lane), collector 2862792.
- Candidate file film_reexport/exfix/usd_export.pipe_05fb206e.py (= pipe 05fb206e + both fixes; pre-coil copy /tmp/ue_before_coil.py):
  (1) _attachment_filter(): OmniPhysicsElementCollisionFilter <scope>/patch_filter, src0 = deformable collider (TetMesh -> SURFACE triangles per schema doc,
      Mesh -> triangles) holding attached nodes, src1 = host body, counts1=[0] (whole), filterEnabled = attachment's initial state; descriptor params.soft.filter.
      ISSUE: level1.py (isaac_doab:596) toggles only attachmentEnabled -> evaluator must toggle the filter too (REQUEST). For the test: flip filterEnabled in a bundle copy.
  (2) _rod_coil() (axis from curvature SVD, Kasa circle fit, >=1 turn, pitch >= 1.8 r) -> per-capsule helical B/C/K, collider radius D/2+r, mass by wire length,
      helical inertia, axial spring drive (stretch=(K_series, zeta K, 0)). Unit test /tmp/coiltest.py OK (D 6.6 mm, p 4.27 mm on 019ff5d7 helix).
- Test trees (tools sed'ed, src symlinked, NO publish scripts): ~/rss/film_reexport_x (filter only, -> B/verify_exfix/<sid>/), ~/rss/film_reexport_x2 (both, -> B/verify_exfix2/).
  84d6: x/logs/x84d6.pid (FR_L1_GOAL=B/exfix/84d6/goal/goal_snap.json + case/foam npy, md5s = tri5's). 019ff5d7: x2/logs/xd5d7.pid (shipped goal).
  tri6 pack kit: film_reexport/tri6_d5d7/t6pk_d5d7a (packjob.sh: isaac_pack + level1; swap bundle/ for the new export, run pack lines only, no upload).
  tri5 evidence: film_reexport/tri5_84d6/; doability dirs gs://.../from_gcp/doability_level1/<sid>/doability/.
## Session 138 (2026-11-15 20:44-)
- inbox 20:13Z (tri5: element filter does not stop 84d6 ejection; HOLD the 84d6 filter fix until tri5's 4_tri5_t84c results) noted: matches my 20:44Z OUT. Filter fix held.
  Raised-goal diagnostics (goal_up3 = unit +3 mm) running: film_reexport_x/ab84/D (no filter) + E (with filter), l1.log/l1/ per dir. Report result as relay to tri5 (diagnostic only).
- Spring cord (019ff5d7) continues: next = straight-rod regression USD diff + coil change on the shipped bundle for tri6 pack test (verify only; scene held).
- Rod regression (coil candidate vs live 05fb206e, --settle 0 exports, usd_physdiff): film_reexport_x2/rodreg/ (run.sh pid file, <sid>/diff.json, run.done). 4 rod scenes.
  Expect: no coil capsules -> only diffs = mass redistribution on curved rods (wire_len vs chord) at most.
- 019ff5d7 coil GRAFT (diagnostic): tools_graft_coil.py copies candidate spring_cord physics onto tri6 bundle 9f710fff -> graft_d5d7/bundle (fe075c9a; diff vs shipped =
  only transZ drive/limit + collider radius + 1 mass + drive stiffness). run.sh (pid graft_d5d7/pid): isaac_check, then tri6 pack (pk/packjob_local.sh, NO upload) + 2x L1.
  Results: graft_d5d7/rc.txt, isaac_check.log, bundle/isaac_check.json, pk/summary.txt. Compare with tri6 baseline (jobpool/out/tri6/t6pk_d5d7a? check).
- 20:52Z ab84 D/E done: raised 3 mm still ejects (D 120 m no filter, E 5.5 m with filter) -> OUT relay tri5. 84d6 HELD until tri5 t84c / f7c2 light-body coupling fix; then retest with filter.
- 20:55Z graft_d5d7 isaac_check STRICT OK (rigid 0.03 mm = shipped; rope drift 32.6 mm vs shipped 17.6 mm = softer coil sags). Pack + 2x L1 running (run.sh pid 2811684;
  pk/summary.txt + pk/rc.txt). Baseline for comparison: tri6's own t6pk_d5d7a result (jobpool/out/tri6/t6pk_d5d7a/ or ask tri6) -> report release at 1.85 m/s / L1 vs that.
- rodreg: 1873b5fd done: NO stiffness/mass/drive diffs (no coil detected); only rod pose diffs up to 3 cm even at --settle 0 -> control live-vs-live run
  (ctrl.sh pid rodreg/ctrl.pid, rodreg/<1873>/diff_ctrl.json, ctrl.done) to show it is RSS node nondeterminism, not the candidate (code diff touches no frames).
## Next session: graft pack/L1 result -> OUT relay tri6 + coordinator; rodreg 4 diffs + control -> state "straight rods unchanged"; then send coil diff
  (candidate vs 05fb206e and vs fleet 629ca18c) as REQUEST to 1zb (deploy) with the evidence. 84d6 held. Live fleet 651075, collector 2862792.
- 20:53Z live fleet 651075 had exited; restarted 1 lane pid 2843138.
## Session 139 (2026-11-15 20:52-20:54Z)
- inbox: nothing new after 20:13Z. Running: graft_d5d7 pack+L1 (2811684, pk/pack.log), rodreg run (pid rodreg/pid, 2nd/3rd scenes) + ctrl (2834692),
  live fleet 2843138 (1 lane), collector 2862792. load 28/32. No OUT entry.
## Next session: same as session 138 list (graft result -> relay tri6; rodreg + ctrl -> coil REQUEST to 1zb; 84d6 held).
## Session 140 (2026-11-15 20:57-20:59Z)
- inbox 20:57Z (84d6: no filter-only re-export, it's with f7c; 019ff5d7 control rest failure went to f7c; continue spring cord) noted -> matches plan, nothing to change. 84d6 item CLOSED on my side.
- Running: graft_d5d7 pack+L1 (2811684; pack.log shows "joint between static bodies" for spring_cord joints during pack = check if tri6 baseline pack log has the same before blaming the graft),
  rodreg (3/4 diffs done, GX011518 running) + ctrl 2834692, live fleet 2843138 (1 lane), collector 2862792. load 30/32. No OUT entry.
## Next session: same as session 138 list (graft result -> relay tri6; rodreg + ctrl -> coil REQUEST to 1zb).
## Session 141 (2026-11-15 21:13-21:18Z)
- inbox: nothing new after 20:57Z. graft_d5d7 pack done: gate FAIL same as tri6 baseline t6pk_d5d7a (red_device containment; graft red_device height 20.9 vs 16 mm,
  inside_bag_interior false vs true = coil envelope collider) -> pack-only is not a discriminator; L1 never ran (no goal). rodreg 4 + ctrl done: no coil hits, no stiffness/mass/drive diffs, noise only.
- COIL-ONLY candidate (no 84d6 filter): film_reexport/exfix/fleet_coilonly.py 1b3999cc (=629ca18c+coil), pipe_coilonly.py a49e46a7 (=05fb206e+coil), diffs + README,
  uploaded to gs://rss-frozen1000-sync/scratch/film/coil_d5d7/ (+ graft/bundle fe075c9a, rodreg/). Unit test /tmp/coiltest.py passes on it (run with robosimstudio .venv python).
- OUT 21:15Z REQUEST relay tri6 (run release test 1.85 m/s on graft bundle vs 9f710fff), 1zb (deploy fleet_coilonly only after tri6 OK), offered coil-hit scene list (local src: 60/223 twins have rss.rod).
- Running: live fleet 2843138 (1 lane), collector 2862792. load 23/32.
## Next session: tri6 release-test answer -> if OK REQUEST 1zb deploy (+ coil-hit list if asked); on deploy: rebase_pipe.sh -> bump_tk.sh --build + B/kit copy; 84d6 held (f7c);
  b0d6 waits f7c contact; 81aae floor decision; kill extra fleet if load > 38.
## Session 142 (2026-11-15 21:31-21:35Z)
- inbox: nothing new after 20:57Z. WAITING header already posted 21:18Z (tri6 release test on coil graft). Live fleet 2843138 (1 lane), collector 2862792. load 31/32.
- Prep for a coil-hit list (only if 1zb/coordinator asks): keyword pre-screen of the 60 rss.rod twins -> exfix/coil_list/keyword_candidates.txt (13, text match only,
  NOT detection). Real list = settle-0 export_only with pipe_coilonly on those (or all 60) + grep coil notes; run as pool jobs, not on l4j at this load.
## Next session: tri6 answer -> REQUEST 1zb deploy fleet_coilonly 1b3999cc; on deploy: rebase_pipe.sh -> bump_tk.sh --build + B/kit copy; 84d6/b0d6 wait f7c; 81aae floor decision.
## Session 143 (2026-11-15 21:46-21:48Z)
- inbox: nothing new after 20:57Z. No tri6 graft release-test job in jobpool (queue/claimed/out). Ledger 21:30Z isaac L2 only -> no rebase.
- Live fleet 2843138 (1 lane), collector 2862792 alive. load 22/32. WAITING header (21:18Z) still valid -> no OUT entry.
## Next session: same as session 142 list.
## Session 144 (2026-11-15 22:02-22:04Z)
- inbox: nothing new after 20:57Z. load 38.8/32 -> live fleet loop 2843138 KILLED (child finishes). Restart when load < 30 (cmd in session 100, 1 lane). Collector 2862792 alive.
- No tri6 graft release-test job in jobpool (queue/claimed/out). Ledger 21:30Z isaac L2 only -> no rebase. WAITING header (21:18Z) still valid -> no OUT entry.
## Next session: same as session 142 list; restart live fleet if load < 30.
## Session 145 (2026-11-15 22:15-22:21Z)
- inbox 22:15Z (tri6: raw_7543ceeac700 film src for kit v7 L2 publish) handled: no src anywhere on bucket -> OUT 22:20Z REQUEST laptop NAS upload to src_from_nas/<sid>/.
  Poller src7543/poll.sh (pid src7543/pid 3401469, out src7543/poll.out, 12 h) copies src_from_nas -> src/<sid>/ + UPLOADED and appends the relay-to-tri6 NOTE to OUT itself.
- load 32/32 -> live fleet stays stopped. Collector 2862792.
## Next session: poll.out (done?); tri6 coil graft answer -> REQUEST 1zb deploy; 84d6/b0d6 wait f7c; 81aae floor decision; restart live fleet if load < 30.
## Session 146 (2026-11-15 22:28-) OUT 22:32Z interim
- inbox 22:28Z: (1) 7543 src on src_from_nas -> poller 3401469 copies + relays tri6 itself. (2) coil gate FAILED (tri6 t6pk_d5d7S/G) -> analysis in film_reexport/coilgate/
  (S/, G/ = tri6 outputs; an/goalE.py joint energy+chain gaps, an/devpen.py cord-vs-device cube penetration, an/cmp2.py bundle diff).
  Findings: graft = only coil segs: collider r 0.8->4.1 mm (envelope D/2+r), kb x0.17, transZ spring 36 N/m, mass redistributed (total same 1.893 g).
  Goal stored drive energy (per-degree units) shipped ~100 mJ vs graft ~25 mJ -> stiffness is NOT the thrower. Envelope: 6 segs 1.3-2.9 mm inside device
  adhesive_contact + 3 self overlaps <=0.85 mm; pack shift 6.7 vs 1.7 mm, tent 25.5 vs 20.6 mm. Goal far from rest (rest axis turns ~88 deg/joint, goal 20-30)
  and violates the chain by ~2.5 mm per joint (both bundles).
  Discriminator packs running (runV.sh pid coilgate/runV.pid, done lines in coilgate/runV.done): V1 = graft with r 0.8 (coil stiffness only), V2 = shipped + 4.1 mm envelope only.
  Compare release trace peak speed / housing drift / height_m with S (2.13 m/s, 0.22 m, 16 mm) and G (4.40, 2.54 m, 20.9 mm) -> OUT relay tri6 + coordinator.
- 2026-11-15T22:45Z discriminator done -> OUT relay tri6: envelope alone = height/outside (V2), stiffness alone softer release (V1 1.14 m/s); throw needs both + goal built for thin wire
  (gaps ~2.5 mm/joint). Rec: tri6 rebuilds goal with the coil model; offered a settled hairpin start. Coil fix held.
- raw_7543ceeac700 src copied by the poller (scene.py 2764cf7a), relay to tri6 22:36Z. Poller exited. 7543 item DONE.
## Next session: tri6 answer (settled hairpin start?); 84d6/b0d6 wait f7c; 81aae floor decision; restart live fleet if load < 30 (cmd session 100).
## Session 147 (2026-11-15 22:45-22:47Z)
- inbox 22:45Z (tri4 fcf71dbd film E 2.22e8 vs 8e7) handled -> OUT relay tri4: 8e7 = twin's own shell_young (scene.py 27a60aa8 l.37), kit/pkg6 mapping intended;
  2.22e8 = old VBD tri_ke-derived mapping in the 11-13 pre-pkg6 out/ bundle (pipe 32d233d1). Also 64 vs default 16 iterations (bending), f7d hinge friction. Needs film-contact look (tri4/f7c). Files /tmp/fcf71/.
## Next session: tri6 answer (settled hairpin start?); tri4/f7c on fcf71; 84d6/b0d6 wait f7c; 81aae floor decision; restart live fleet if load < 30 (cmd session 100).
## Session 148 (2026-11-15 23:02-23:04Z)
- inbox: nothing new after 22:45Z. Ledger 22:51Z isaac L2 only -> no rebase. load 42/32 (others) -> live fleet stays stopped (cmd session 100). Collector 2862792.
- No OUT entry: the 22:45Z WAITING header still covers it (a duplicate 23:03Z header was removed).
## Next session: same as session 147 list.
## Session 149 (2026-11-15 23:18-23:19Z)
- inbox: nothing new after 22:45Z. Ledger 22:51Z isaac L2 only -> no rebase. load 37/32 -> live fleet stays stopped. Collector 2862792 alive.
- No OUT entry (22:45Z WAITING header still valid).
## Next session: same as session 147 list.
## Session 150 (2026-11-15 23:29-23:34Z)
- inbox 23:29Z (tri4 fcf71 film through closed case: export-side offsets?) HANDLING. OUT relay to tri4 sent: offsets are the same in live/kit (film contact 2 mm, rest 0.5 mm, case Cubes
  have no physxCollision offsets, walls/lid 2 mm thick); the t0 goal is clean (0 inside, lid shut). Files /tmp/rpf/ (in = tri4 tarball, an/t0.py).
- Pool job 4_film_rpdump_fcf71_2333 (band 4; pkg film_reexport/rpdump_fcf71/pkg, jobpool/inputs/film/rpdump_fcf71/rpdump_pkg.tgz 49fb62ca): arm R x {A unchanged, B E 2.22e8,
  C default iters, D explicit case offsets} + dump of the inside film points. When jobpool/out/film/rpdump_fcf71_2333/RESULT.md is DONE: gsutil cp res.tgz, untar into rpdump_fcf71/,
  run ~/rss/robosimstudio/.venv/bin/python -I ~/rss/film_reexport/rpdump_fcf71/analyze.py <res> -> OUT relay tri4 (+f7c on contact): entry route + which arm clears it.
- load 46/32 (others) -> live fleet stays stopped. Collector 2862792.
## Next session: rpdump result -> relay tri4; tri6 coil answer; 84d6/b0d6 wait f7c; 81aae floor decision; restart live fleet if load < 30 (cmd session 100).
## Session 151 (2026-11-15 23:49-23:55Z)
- inbox: nothing new after 23:29Z. rpdump_fcf71_2333 DONE (res in film_reexport/rpdump_fcf71/res/res; scripts /tmp/rp_seam*.py). All arms fail (A6 B6 C11 D6):
  cause = box_0 lid (3.4 g) overruns its hinge lower limit by ~2.9 deg into the -x wall under bag load (snap catch + limit don't hold; lid-base collision filtered),
  dragging a film row over the clasp edge into the cavity. Not film offsets/E/iterations. OUT relay tri4+f7c (~23:50Z, corrected in place 23:52Z). Open: why live 476967a4 passes.
- load 52/32 (others) -> live fleet stays stopped. Collector 2862792.
## Next session: tri4/f7c answer on fcf71; tri6 coil answer; 84d6/b0d6 wait f7c; 81aae floor decision; restart live fleet if load < 30 (cmd session 100).
## Session 152 (2026-11-16T00:07Z)
- inbox: nothing new after 23:29Z. Ledger 00:06Z isaac level2gap only -> no rebase. load 45/32 -> live fleet stays stopped. Collector 2862792 alive.
- OUT: one WAITING header (fcf71 lid droop with tri4/f7c, coil goal with tri6, 84d6/b0d6 with f7c).
## Next session: same as session 151 list.
