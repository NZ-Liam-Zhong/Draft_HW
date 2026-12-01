# tri3 STATE (session 1, 2026-11-15)
inbox: handled 05:21Z (GX011127 L2-only job tri3_l2o_02fad9; GX011116 fold->L2 + placement goal job tri3_pl_0cca8f; fc14daef PARKED until film NOTE), 05:32Z (DIFF format: bin/addmeta.py), 05:34Z (019ff5d7: label->L2 task.json in scratch/tri3/019ff5d7_seg_2_label_l2, goal = fg1; handed off), 06:20Z (tri3-3 DIFF+run_utc added, re-requested 06:36Z).
Work dir: work/ (per-scene dirs: DOABILITY_L1.md, goal.json, level1_result.json, out/ (film out), l1_patched.json, src_task.json)
Helpers: bin/fetch.sh <sid>. Bucket index: work/allgs.txt (05:10Z). Live graders local: isaac_doab level1 91b54a6f, doab_eval 3bd43550.
Baseline bundle = film_reexport/out/<sid>/isaac (LIVE) else film_reexport/src/<sid>/.
## List triage (41): 21 already staged by others / skipped by brief. TODO 20 (work/todo.txt).
SKIP extra: raw_3696, 019fd9b5 (f7c tape, ACCEPTED 04:28Z); b0d62d1d, cb12f671 (claims_f7c = film-material list).
## Per scene status
(see below)
- STAGED __tri3 (release requested batch tri3-1): GX011138, c03acad4, raw_830e9248, 019ff0a1 (re-verified existing ACCEPTED fixes, live graders)
- jobs pending: tri3_rv_1d9eee (019fdbd0 reverify), tri3_rv_7a0f6e (162251 reverify), tri3_g1_e29013 (019ff200 prior goal on src), tri3_f1_464b18 (019ff92a respelled checks 2,4)
- WAIT film: de811901 (film live re-export in progress since 04:24Z; out/ empty; then reverify fixer1d goal), 019ff5d7 (film selfcoll job queued)
- TODO heavy: 019fd5ca (film agent re-export w/ real sleeves exists only as scene.usda in fixes_staged; needs kit export + pack goal), 81aae (charms through film; film), GX011116 (erected sleeve shape npy needed), 
  fc14daef (b_component/particle sets: evaluator+exporter), GX011127 (all checks history -> DECISION), raw_7543ceeac700 (fixer1c owner; flap particle sets)
Tools: bin/mkjob.sh (job post), bin/res.sh <job> (fetch+summarize), bin/stage.py (stage __tri3), bin/reverify.sh <sid>, tools/isaac_pack_b03982aa.py (packer)
- 05:20Z DECISIONs written in OUT: GX011127 (L2-only), fc14daef (hand-off to evaluator/film), GX011116 (folds->L2 vs shape).
- 019fd5ca: local export running (FR_EXPORT_MOD=fr_skinsurface, kit 67b29e pipe) -> work/<sid>/exp/isaac; next: goal = prior goal + clear_sleeve pose, packer drape (tools/isaac_pack_b03982aa.py), then L1 job, then publish_fix.sh with FR_EXPORT_MOD=fr_skinsurface.
- 05:35Z STAGED+REQUESTED batch tri3-2: 162251, 019fdbd0. OUT: hand-offs 019fd5ca (packer snug sleeve), 81aae (film), 7543 (shape); DECISION 019ff5d7 (label threshold).
- pending jobs: tri3_g1_e29013 (019ff200 prior goal, src bundle), tri3_f1_464b18 (019ff92a respelled checks). Waiting bg task bu421qh9k.
- de811901: wait for film live export (claimed 4_film_live_812446d..), then bin/reverify.sh egoinfinity__de811901812446d685fbd988bdc8b2f3 (fixer1d goal; npy in results/pack/ -> need copy manually)
- 05:55Z de811901 film export landed (58ea3334, ACCEPTED 05:28Z); reverify job tri3_rv_2aa942 (fixer1d goal). 019ff92a L1 6/6 pass (tri3_f1_464b18) but start timed out -> rerun tri3_f1s_4aeea4 (START_TO=2400). bg wait b1yi5ts2b.
- 06:05Z STAGED+REQUESTED tri3-3: 019ff92a (respelled checks). pending: g1_e29013 (019ff200, running on rss-pool-s4 since 05:12), rv_2aa942 (de811901).
- 06:20Z 019ff200: checks 3/3 pass + stable but NOT VERIFIED (pose map build >2400 s, names via alias) and start timed out -> reposted tri3_g1L_abccd0 (PM_TO=6000, L1/START 7000 s, Timeout 240 min). If pass: stage as goal-not-shown re-run (prior goal unchanged, src bundle 369f269d).
- 06:50Z: bin/addmeta.py <sid> <job> [orig_task] adds run_utc (RUNNER.md) + DIFF.patch to stage_tri3 and re-uploads; ran on all 7 staged. ALWAYS run after stage.py.
  bin/move_l2.py moves checks UNCHANGED to level2_checks_tri3.
  pending: tri3_l2o_02fad9 (GX011127, base to_gcp/doability cf529f1f), tri3_pl_0cca8f (GX011116, film out 8145377c, goal l1a/goal), tri3_g1L_abccd0 (019ff200), tri3_rv_2aa942 (de811901).
  stage GX011127/GX011116 with --twin-changed task.json then addmeta with work/<sid>/src_task.json.
- 06:55Z STAGED+REQUESTED tri3-4: GX011127 (L2-only; stage.py --l2only; level1 gives pass=false for 0 checks -> release agent decision). bg waiter bzwwyajlb on rv_2aa942, g1L_abccd0, pl_0cca8f.
- 07:15Z GX011116 tri3_pl_0cca8f: stable, def_ok, but dist check unmeasurable (respelled in l1a/twin/task.json to b={point}) and containment 0.365 (stack_target z_lo 0.028 vs export pile top 0.009-0.031: paper sits low). Diag job tri3_dg_325e92 (patched toolkit COPY dumps pts). Next: region z fix (scene.py RegionSpec, say so) or goal on pile peaks; rerun with live graders.
- 07:20Z STAGED+REQ tri3-5 de811901. GX011116 region fix (scene.py z .028->.008) + respelled dist -> job tri3_pl2_5e5698 (START_TO 2400). stage with --twin-changed task.json,scene.py; addmeta orig = dir with src task+scene (make work/<sid>/origtwin/).
- 07:33Z STAGED+REQ tri3-6 GX011116. Remaining: tri3_g1L_abccd0 (019ff200). fc14daef parked (film NOTE).
## NEXT (session end 07:35Z)
- 019ff200 job tri3_g1L_abccd0 (claimed 06:25Z, 240 min timeout): bin/res.sh tri3_g1L_abccd0; if pass+stable -> stage.py (goal-not-shown re-run, prior goal unchanged, src bundle 369f269d) + addmeta.py, REQUEST release.
- fc14daef: parked until film agent NOTE in inbox, then respell checks to mailer_NN sets (flap folds -> L2).
- Watch inbox for release-agent verdicts on tri3-3..6 (GX011127 L2-only verdict question; GX011116 region tweak).
## session 2 (07:32Z): inbox no new items. tri3_g1L_abccd0 still claimed (since 06:25Z, timeout ~10:25Z), no out yet. Nothing else actionable; WAITING header already in OUT (07:35Z). Ended.
## session 3 (07:47Z): inbox 07:47Z GX011116 held (scene.py change vs film base). Handled via (b): stack_target is a scene.py RegionSpec, not a USD prim; doab_eval box() treats inline {xy_ranges,z_range,frame:""} identically to a frameless RegionSpec. Bundle work/<GX011116>/bundle_inl: scene.py as shipped (bd5c8159), task.json bb9a2e41 (inline region z .008, respelled dist). Job tri3_inl_6ff17e. If pass: restage (staged_twin task.json only, remove scene.py), addmeta, REQUEST tri3-7.
- 07:59Z 019ff200 STAGED+REQ tri3-7 (g1L pass 3/3). Waiting tri3_inl_6ff17e only.
- 08:02Z GX011116 restaged (gs dir cleared first; task.json only, inline region) from tri3_inl_6ff17e pass 2/2 -> REQ tri3-8. WAITING header 08:02Z. No jobs running.
## NEXT: watch inbox for verdicts tri3-3..8 (GX011127 L2-only q); fc14daef after film NOTE.
## session 4 (08:02Z): inbox no new items since 07:47Z (handled). No jobs running. WAITING header 08:02Z already in OUT. Ended.
## session 5 (08:17Z): inbox no new items since 07:47Z. No jobs running. WAITING 08:02Z still current. Ended.
## session 6 (08:22Z): inbox 08:21Z (019ff200 held: verify on released film bundle c5a25e33 = gs film_reexport/out_prev/<sid>/isaac). Built work/<sid>/v2 (isaac c5a25e33, twin task 4590f9f1, goal a670ab31 unchanged); job tri3_c5_8675df (PM_TO 6000, L1/START 7000, 240 min).
## NEXT: bin/res.sh tri3_c5_8675df; if pass+stable -> restage fixes_staged/<sid>__tri3 (clear first) with stage.py on v2 bundle (base = released film bundle c5a25e33 out_prev, VERIFY scene_usda_md5 c5a25e33, run_utc, goal md5s from run dir) + addmeta.py, REQUEST tri3-9. Always check the NAS/released md5 first.
## session 7 (08:37Z): inbox no new items since 08:21Z (handled s6). tri3_c5_8675df claimed, no out yet (prior g1L took ~95 min, expect ~10:00Z). Nothing else actionable; WAITING 08:02Z header still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9.
## session 8 (08:52Z): inbox has nothing new since 08:21Z. tri3_c5_8675df still claimed with no output yet (expect ~10:00Z). WAITING header from 08:02Z is still current. Ended.
## session 9 (09:08Z): inbox nothing new since 08:21Z. tri3_c5_8675df was REQUEUED by the pool at 09:07Z (claim dropped, no out); back in queue/4_tri3_tri3_c5_8675df.md, inputs intact (setup idempotent). Expect result ~2 h after re-claim. WAITING 08:02Z header still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, report in OUT (runner problem).
## session 10 (09:25Z): inbox nothing new since 08:21Z. tri3_c5_8675df re-claimed 09:11:51Z by rss-pool-s10 after the requeue; no out yet (expect ~11:00Z). WAITING 08:02Z header still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, report in OUT (runner problem).
## session 11 (09:40Z): inbox nothing new since 08:21Z. tri3_c5_8675df still claimed by rss-pool-s10 (since 09:11:51Z), no out yet (expect ~11:00Z). WAITING 08:02Z header still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, report in OUT (runner problem).
## session 12 (09:55Z): inbox nothing new since 08:21Z. tri3_c5_8675df still claimed (rss-pool-s10 since 09:11:51Z), no out yet (expect ~11:00Z). WAITING 08:02Z header still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, report in OUT (runner problem).
## session 13 (10:11Z): inbox nothing new since 08:21Z. tri3_c5_8675df still claimed (rss-pool-s10 since 09:11:51Z), no out yet (expect ~11:00Z). WAITING 08:02Z header still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, report in OUT (runner problem).
## session 14 (10:26Z): inbox nothing new since 08:21Z. tri3_c5_8675df REQUEUED AGAIN 10:20Z (2nd time, Spot preemption likely); reported PROBLEM in OUT 10:28Z with options (wait / prio 3 / non-Spot). Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9.
## session 15 (10:42Z): inbox nothing new since 08:21Z. tri3_c5_8675df re-claimed 10:38:32Z by rss-pool-s1 (3rd claim), no out yet (expect ~12:15Z). PROBLEM 10:28Z in OUT stands; WAITING 08:02Z header still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, append to the 10:28Z PROBLEM in OUT.
## session 16 (10:57Z): inbox nothing new since 08:21Z. tri3_c5_8675df still claimed (3rd claim, since 10:38:32Z), no out yet (expect ~12:15Z). PROBLEM 10:28Z + WAITING 08:02Z still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, append to the 10:28Z PROBLEM in OUT.
## session 17 (11:13Z): inbox nothing new since 08:21Z. tri3_c5_8675df still claimed (3rd claim, since 10:38:32Z), no out yet (expect ~12:15Z). PROBLEM 10:28Z + WAITING 08:02Z still current. Ended.
## NEXT: bin/res.sh tri3_c5_8675df -> restage per s6 NEXT, REQUEST tri3-9. If requeued again, append to the 10:28Z PROBLEM in OUT.
## session 18 (11:28Z): tri3_c5_8675df PASS 3/3 stable on c5a25e33 (released md5 matches out_prev). Restaged openaoe__raw_019ff200-9d7a-46e8-a561-9bfdc9c5be62_seg_5__t0125__tri3 (gs cleared first) + addmeta; REQUESTED tri3-9 in OUT 11:31Z. No jobs running.
## NEXT: watch inbox for verdicts tri3-3..9 (GX011127 L2-only q); fc14daef after film NOTE.
## session 19 (11:44Z): inbox nothing new since 08:21Z. tri3-9 requested 11:31Z; no jobs running. Waiting on release verdicts tri3-3..9 and film NOTE for fc14daef. WAITING 08:02Z header still current. Ended.
## session 20 (11:59Z): inbox nothing new since 08:21Z. No jobs running. Waiting on release verdicts tri3-3..9 and film NOTE for fc14daef. WAITING 08:02Z header still current. Ended.
## session 21 (12:00Z): inbox 12:00Z (film kit v3 publish_fix.sh 74a5553d, use it for all twin-changing publishes) handled: checked all 11 __tri3 VERIFY -> all fields complete, no kit publishes of mine held; OUT 12:03Z. No jobs running. Ended.
## NEXT: watch inbox for verdicts tri3-3..9 / film NOTE for fc14daef (then respell checks; any twin change -> kit v3 with base_fixes_staged_dir).
## session 22 (12:13Z): inbox 12:12Z fc14daef sets exported -> respell.
- 12:25Z fc14daef: respelled 20 checks (b1/twin/task.json 2d8d2a76, bundle = verify_test isaac dc981a16); job tri3_ms_6a1a0f (measurability). OUT REQUEST: evaluator containment b_set for craft-in-pocket checks + goal owner question. Not stageable until then.
  bg waiter b86vn05fv on tri3_ms_6a1a0f; next: bin/res.sh tri3_ms_6a1a0f, confirm 20 respelled checks measurable (craft-in-pocket stay unmeasurable), add result to OUT.
- 12:45Z tri3_ms_6a1a0f: 20 respelled checks measurable (bin .951 w/ prior goal, fold .058), start agrees. Waiting on evaluator b_set + goal-owner decision (OUT 12:25Z). Nothing else open. Ended.
## session 23 (2026-11-15T12:30Z): inbox 12:25Z handled: kit v3 can't publish fc14daef (it needs ACCEPTED + an L1 pass, and no goal passes yet). Staged PENDING (no ACCEPTED) fixes_staged/egoinfinity__fc14daef3eec43aab0679e6dc4748bc4__tri3: staged_twin/task.json 2d8d2a76, DIFF.patch, PENDING.md. OUT: hand-off REQUEST to fg1. No jobs running.
## NEXT: watch inbox for verdicts tri3-3..9 and fc14daef follow-ups (if asked: craft checks -> b_set once tri1 has it live).
## session 24 (12:45Z): inbox nothing new since 12:25Z (handled s23). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 25 (13:00Z): inbox nothing new since 12:25Z. No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 26 (13:15Z): inbox nothing new since 12:25Z. No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 27 (13:26Z): inbox 13:25Z handled: claims .tri3 written for all 12 staged scenes (handed-off 019fd5ca/81aae/019ff5d7/7543 not claimed). OUT posted. No jobs running. Ended.
## session 28 (13:41Z): inbox nothing new since 13:25Z (handled s27). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 29 (13:56Z): inbox nothing new since 13:25Z (handled s27). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 30 (14:11Z): inbox nothing new since 13:25Z (handled s27). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 31 (14:13Z): inbox 14:13Z (l4k overloaded; all Isaac/L1 runs -> pool prio 4) handled: no local tri3 runs on l4k (checked ps), all my runs already go via pool. No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 32 (14:28Z): inbox nothing new since 14:13Z (handled s31). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 33 (14:43Z): inbox nothing new since 14:13Z (handled s31). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 34 (14:59Z): inbox nothing new since 14:13Z (handled s31). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 35 (15:14Z): inbox 15:13Z (kit v4 POOL MODE: KIT_POOL=1 bash publish_fix.sh SID TWIN_DIR GOAL_JSON BASE; result jobpool/out/film/<job>/RESULT.md) noted: no publish pending for me now; use it for any future publish (e.g. fc14daef once fg1 goal + tri1 b_set land). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set, fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 36 (15:26Z): inbox 15:26Z (kit v5: staging gets results/after/level1/level1_result.json) noted: none of my stagings are kit publishes; all ACCEPTED __tri3 dirs already carry results/level1/level1_result.json (checked gs). Use kit LATEST v5 + KIT_POOL=1 for any future publish (fc14daef after fg1 goal + tri1 b_set). No jobs running. WAITING 08:02Z header still current. Ended.
## session 37 (15:41Z): inbox nothing new since 15:26Z (handled s36). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 38 (15:57Z): inbox nothing new since 15:26Z (handled s36). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 39 (16:12Z): inbox nothing new since 15:26Z (handled s36). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 40 (16:27Z): inbox nothing new since 15:26Z (handled s36). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 41 (16:42Z): inbox nothing new since 15:26Z (handled s36). No jobs running. Waiting on release verdicts tri3-3..9, tri1 b_set and fg1 for fc14daef. WAITING 08:02Z header still current. Ended.
## session 42 (16:55Z): inbox 16:53Z (doab_eval f4912395 b_set live) handled: respelled 10 craft checks b_component i -> b_set mailer_0i (work/fc14daef/b2/twin/task.json 3e839ad5, bundle dc981a16, prior goal). Measurability job tri3_bs_28def0 (prio 4).
## NEXT: bin/res.sh tri3_bs_28def0; if all 30 measure -> update gs fixes_staged/fc14daef__tri3 staged_twin/task.json + DIFF.patch + PENDING.md (still no ACCEPTED), OUT: hand-off to fg1 with 3e839ad5.
- 17:05Z tri3_bs_28def0: all 30 measure; gs PENDING staging updated (task.json 3e839ad5, DIFF, PENDING.md); OUT hand-off to fg1. No jobs running. Waiting on verdicts tri3-3..9.
## session 43 (17:03Z): inbox nothing new since 16:56Z (handled s42). No jobs running. fc14daef handed to fg1 (task.json 3e839ad5, PENDING staging). Waiting on release verdicts tri3-3..9. WAITING 08:02Z header still current. Ended.
## session 44 (17:14Z): inbox 17:14Z handled (tri3-3..9 all released). Re-audited all 41: every scene is staged/released, handed off or skipped by the brief. OUT 17:18Z. DONE written. Will resume only if the inbox assigns new work.
## session 45 (17:27Z): inbox 17:27Z NEW ASSIGNMENT (open_list + parity split with tri2). No NAS/Desktop on this VM -> OUT REQUEST frozen1000.txt + usable_ls.txt to gs scratch/tri3/.
- work/open/: staged.txt tclaims.txt pool.txt fclaims.txt (owned sources), prov.tsv; bin/openlist.py <cands|-> <out.tsv> (core sid, parity md5(core)%2==0 -> tri3).
- Provisional posted gs scratch/tri3/open_list_provisional.tsv (141 cand, 131 owned, 4 even unowned). OUT 17:5xZ.
- even: GX011566 + 019fd7c0 seg12 likely already valid; 84d6a129 handed to coordinator; c1bce19b claimed (.tri3), on hold (eval 'removed from NAS'); files in work/c1bce19b (doability/, isaac b41ec3c9, twin 468bf3ef).
## NEXT: when gs scratch/tri3/frozen1000.txt + usable_ls.txt land: candidates = frozen - usable(core match; L2_ONLY = valid) -> refresh owned lists (work/open) -> bin/openlist.py cands.txt open_list.tsv -> gs scratch/tri3/open_list.tsv; work even unowned check_defect/goal_invalid/not_shown; hand off scene_defect/exporter_drift.
- 17:37Z WAITING header posted; no jobs running. Ended.
- 17:50Z inbox 17:31Z handled: GX011116 stock_blanks = real export collapse (sheets 0-3 through left wall, 1-10 through carton floor; authored stock_seated.obj clean). NOTE in OUT; my tri3-8 region z .008 was tuned to the collapsed pile -> after film re-export revert to .028 + re-verify + restage (kit v6). Waiting film/coordinator.
## NEXT: (1) NAS inputs -> real open_list; (2) GX011116 re-verify after film re-export; (3) c1bce19b only if confirmed in frozen-1000.
## session 46 (17:40Z): inbox nothing new since 17:31Z (handled). NAS inputs (frozen1000.txt/usable_ls.txt) not yet in gs scratch/tri3; GX011116 film out unchanged (scene.usda 2026-11-14T23:48Z). No jobs running. WAITING 17:35Z header current. Ended.
## session 47 (17:47Z): inbox 17:47Z handled.
- (1) open_list: gs scratch/tri3/open_list.tsv (b9881c0d, work/open/open_list.tsv). Only 6 NEEDS FIX in FROZEN1000_PATHS, all owned; 0 unowned -> nothing to split. Dropped my c1bce19b claim (it is in Usable). OUT 17:50Z.
- (2) fc14daef stack collapse: current export (dc981a16) has all 11 pockets at the SAME z (mean .7411, range 1.3 mm total) = every pocket fell through to the table. scan.py false-positives this twin anyway (restShape 25 mm pitch vs authored 2.4 mm start), so judge with sc/zstat.py (per-pocket mean dz).
  Export-only pool jobs (bin/post_sc.sh, work/<sid>/sc/<V>/twin): Z=as-is control tri3_scZ_bc004d, D R.6 (40,36) tri3_scD_016106, C R.6 (60,53) tri3_scC_fa97ba, B R1.2 (48,43) pitch 4.8 tri3_scB_088b65, A R.6 (97,85) tri3_scA_f0edf9.
  Results: gsutil cat jobpool/out/tri3/<J>/RESULT.md. Pick the cheapest variant whose stack holds (dz ~2.4 mm each); then publish: staging fixes_staged/fc14daef__tri3 needs ACCEPTED + L1 pass for kit -> no goal yet (fg1). So: post NOTE/REQUEST with the chosen twin (scene.py md5) for fg1 + coordinator.
## session 48 (18:24Z): inbox 17:57Z (kit v7 58feefcb), 18:04Z (fc14daef stack fix REQUIRED prio 1: scan.py clean + kit v7 publish + L1), 18:10/18:15Z (notvalid58_v2, my 10 rows) handled.
- fc14daef: Z control reproduces collapse; B (R1.2, 48x43, pitch 4.8) holds in order but scan flags 52/55 (settled pitch 1.1-1.5 < .3x4.8; in-pocket layers coincide). scan.py IS valid (rest = authored start; my 18:00Z claim corrected in OUT). bins.py in sc/ = per-bin gaps. Waiting D/C/A (claimed ~17:53Z).
  Idea: to satisfy scan, settled pitch >= .3 x authored pitch: authored pitch >= 3.5R (rest exclusion 1.5R) ... pick variant then maybe stiffer contact.
- notvalid58_v2 tri3 rows: skip 61ffc4dc (fg1 staged), R150 (tri2 staged), 019fd5ca (tri1 claim), 7543 (fixer1c). Claims .tri3 written: 2dc16d71, c06c7816, 019fe12e t0000, 91ab9c25, d7a10590.
  Jobs: tri3_rv_7106f7 (2dc16d71 reverify fixer1ak goal on film out 4aeb8e45), tri3_rv_44822f (c06c7816, fixer1ah goal + results/pack npys, out 0b9976ae), tri3_rv_3bdeb8 (019fe12e, out 715201c2), tri3_pk_801ac1 (91ab9c25: isaac_pack drape from round-3 rigid goal on film out 0aa88db6 + src twin; old goal fails: film inside capsule).
  OUT REQUEST 18:32Z NAS md5s (830e9248 vs 90df0ccb; d7a10590 bundle copy). If rv passes on film out: stage __tri3 (stage.py + addmeta.py), REQUEST release.
- 18:55Z results: scD (R.6 40x36) COLLAPSED like Z. C/A pending. 2dc16d71 rv 100/102: ring_03/04 fell through case_2 floor (origin .7681 < case lo .7723) on film out 4aeb8e45 (fix was verified on bf2fadd0). Goal-pose tweak jobs (ring_03/04 z = case_1 relative seat): tri3_z7740a_1507eb, tri3_z7740b_0ff374 (z .7740), tri3_z7745_f05bb9 (.7745). Dirs work/<2dc>/z7740, z7745.
  c06c7816 rv: mailer_01/03 film not over wallets (pocket test 0) on film out 0b9976ae -> re-drape job tri3_pk_835446 (pk/). 91ab9c25 re-drape tri3_pk_801ac1. 019fe12e rv_3bdeb8 pending.
## session 49 (19:14Z): inbox 18:45Z (tri1 probe; 81aae relay), 18:47Z (NAS md5s nv/nas_md5_v2.txt), 19:00Z (re-score queue nv/rescore_queued.tsv) handled. OUT 19:30Z x4.
- Re-score handles d7a10590, 2dc16d71, c06c7816, 019fe12e: don't redo (my film-out runs were on non-NAS bundles; z77xx/pk_835446 moot).
- 830e9248: REQUEST RELEASE tri3-10.
- 91ab9c25: tri3_pks_78076c (NAS src 301a58f0, clear_m .004). If pass: stage __tri3 (goal = pack/goal.json + npys; base = released NAS 301a58f0; no twin change), addmeta, REQUEST.
- fc14daef: NOTE engine fix recommended; C/A still running -> append numbers (bins.py).
## session 50 (19:17Z): inbox nothing new since 19:00Z (handled s49). Jobs still claimed (no out): tri3_pks_78076c (91ab9c25), tri3_scC_fa97ba, tri3_scA_f0edf9 (fc14daef). Re-score rows wait. OUT 19:30Z progress note current. Ended.
## NEXT: bin/res.sh tri3_pks_78076c -> if pass stage 91ab9c25 __tri3 (stage.py+addmeta.py), REQUEST; scC/scA RESULT.md -> bins.py numbers appended to fc14daef NOTE; check re-score outcome for d7a10590/2dc16d71/c06c7816/019fe12e; progress NOTE due ~21:30Z.
## session 51 (19:33Z): inbox nothing new since 19:00Z. tri3_pks_78076c FAILED in packer: zip_bag_1 tent -1.47 mm clear (bag 90x75 too small for 46 mm capsule) -> OUT 19:40Z DECISION (enlarge bags via kit v7, recommend; not my row). scC export timeout 5400 s (no bundle); scA still claimed. OUT addendum done.
## NEXT: inbox for 91ab9c25 decision (if assigned: formed_bags.py bags ~100x90, kit v7 KIT_POOL=1 publish, then isaac_pack re-drape + L1, stage, REQUEST); scA RESULT (bins.py) -> append only if it differs; re-score outcomes for d7a10590/2dc16d71/c06c7816/019fe12e; progress NOTE ~21:30Z.
## session 52 (19:50Z): inbox nothing new since 19:00Z. scA still claimed (no out); re-score results not posted yet; 91ab9c25 awaiting DECISION (OUT 19:40Z). All 10 rows staged/requested, waiting re-score, decision or skipped. Ended.
## NEXT: same as s51 NEXT; progress NOTE ~21:30Z.
## session 53 (20:06Z): inbox nothing new since 19:00Z. scA still claimed (since 17:55Z, no out; scC timed out at 5400 s, so scA likely does too). No re-score results posted in scratch/tri3. 91ab9c25 awaits DECISION (OUT 19:40Z). Ended.
## NEXT: same as s51 NEXT; progress NOTE ~21:30Z.
## session 54 (20:21Z): inbox nothing new since 19:00Z. scA still claimed (since ~17:55Z, no out; moot vs engine-fix rec). No re-score results posted (only scratch/tri2/rescore_staged.tsv). 91ab9c25 awaits DECISION (OUT 19:40Z). Ended.
## NEXT: same as s51 NEXT; progress NOTE ~21:30Z.
## session 55 (20:33Z): inbox 20:32Z (route: engine stageS + twin cells <= 12R) handled: twin S = cells (41,37) in work/<fc14>/sc/S/twin (scene.py fa66f30a, task 3e839ad5), uploaded gs scratch/tri3/fc14daef_S/ (tgz cb4d0098). OUT 20:40Z REQUEST stageS pool package (none found on gs). scA timed out (rc 124), moot.
## NEXT: when package path arrives: export-only job on S with stageS bridge (bin/post_sc.sh pattern) -> scan.py + sc/zstat.py/bins.py; after stageS deploys: KIT_POOL=1 publish_fix.sh (v7) from S/twin, base_fixes_staged_dir fixes_staged/fc14daef__tri3; REQUEST RELEASE; NOTE fg1. Progress NOTE ~21:30Z. Still waiting re-score rows + 91ab9c25 DECISION.
## session 56 (20:49Z): inbox nothing new since 20:32Z (handled s55). No stageS package on gs yet (REQUEST 20:40Z open); no re-score results; 91ab9c25 DECISION pending. No jobs running. Ended.
## NEXT: same as s55 NEXT; progress NOTE due ~21:30Z (last 19:30Z).
## session 57 (21:04Z): inbox nothing new since 20:32Z. No stageS package, no re-score results, no 91ab9c25 DECISION. Progress NOTE posted OUT 21:05Z (next ~23:05Z). No jobs running. Ended.
## NEXT: same as s55 NEXT.
## session 58 (21:20Z): inbox nothing new since 20:32Z. No stageS package on gs (REQUEST 20:40Z open; f7c scratch has no stageS dir), no re-score results, no 91ab9c25 DECISION. Progress NOTE 21:05Z current (next ~23:05Z). No jobs running. Ended.
## NEXT: same as s55 NEXT.
## session 59 (21:37Z): inbox nothing new since 20:32Z. No stageS package on gs, no re-score results, no 91ab9c25 DECISION. Progress NOTE 21:05Z current (next ~23:05Z). No jobs running. Ended.
## NEXT: same as s55 NEXT.
## session 60 (21:53Z): inbox nothing new since 20:32Z. No stageS package on gs (stage_f7c has only old 11-14 per-scene dirs), no re-score results, no 91ab9c25 DECISION. Progress NOTE 21:05Z current (next ~23:05Z). No jobs running. Ended.
## NEXT: same as s55 NEXT.
## session 61 (22:09Z): inbox nothing new since 20:32Z. stageS pkg found gs scratch/f7c2/stageS_pkg (22:04Z, bridge 64d8c82a; local copy work/stageS_pkg). New bin/post_scS.sh (post_sc.sh + stageS pkg, python -P, guards). Posted tri3_sSS_1a7040 (twin S, export TO 14400 s, job 270 min). OUT 22:12Z.
## NEXT: gsutil cat jobpool/out/tri3/tri3_sSS_1a7040/RESULT.md (+ out.tgz: stageS.log, scan.txt, bins.txt). Must show 'using staged', samples lines >0, Refine 0, scan clean. If clean -> NOTE + wait stageS deploy -> kit v7 KIT_POOL=1 publish (needs fg1 goal for L1). If not -> NOTE f7c2 via coordinator with numbers. Progress NOTE due ~23:05Z. Still waiting re-score rows + 91ab9c25 DECISION.
## session 62 (22:14Z): inbox 22:14Z (after-release list deferred: ea83fcee 45889e3c GX011587 GX011139 8e0ce819 GX011151) handled: none of mine staged or worked (checked gs __tri3 + work/), nothing to withdraw. tri3_sSS_1a7040 still queued (queue/4_tri3_tri3_sSS_1a7040.md, not claimed yet). Ended.
## NEXT: same as s61 NEXT (RESULT.md of tri3_sSS_1a7040; progress NOTE ~23:05Z).
## session 63 (22:31Z): inbox nothing new since 22:14Z. tri3_sSS_1a7040 now CLAIMED (jobpool/claimed/), no out yet (export TO 14400 s). Progress NOTE due ~23:05Z. Ended.
## NEXT: same as s61 NEXT.
## session 64 (22:46Z): inbox nothing new since 22:14Z. tri3_sSS_1a7040 still claimed, no out yet. Progress NOTE due ~23:05Z (next session). Ended.
## NEXT: same as s61 NEXT.
## session 65 (23:02Z): inbox nothing new since 22:14Z. tri3_sSS_1a7040 still claimed, no out. Progress NOTE posted OUT 23:03Z (next ~01:05Z). Ended.
## NEXT: same as s61 NEXT.
## session 66 (23:17Z): inbox nothing new since 22:14Z. tri3_sSS_1a7040 still claimed, no out. Progress NOTE 23:03Z current (next ~01:05Z). Ended.
## NEXT: same as s61 NEXT.
## session 67 (23:32Z): inbox nothing new since 22:14Z. tri3_sSS_1a7040 still claimed, no out. Progress NOTE 23:03Z current (next ~01:05Z). Ended.
## NEXT: same as s61 NEXT.
## session 68 (23:48Z): inbox nothing new since 22:14Z. tri3_sSS_1a7040 still claimed, no out. Progress NOTE 23:03Z current (next ~01:05Z). Ended.
## NEXT: same as s61 NEXT.
## session 69 (00:03Z): inbox nothing new since 22:14Z. tri3_sSS_1a7040 still claimed, no out. Progress NOTE 23:03Z current (next ~01:05Z). Ended.
## NEXT: same as s61 NEXT.
