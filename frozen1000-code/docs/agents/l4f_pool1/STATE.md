# pool1 STATE
- Session 2026-11-14T19:35Z: inbox empty (nothing to handle). Lost claim races to pool2 for stickyB and crease_pool_a. Queue now empty.

## Job 1: 2_l2op_stickyA (DONE 20:27Z, uploaded, spec in done/, OUT DONE written)
- Lock holds pool1; in claimed/. Inputs verified: pkg 79b24b25 (ok), code/mech_prims.py 2852c47f, live mech_runtime.py 10991b7b.
- Started 19:36:37Z (file started_at) in ~/rss/pool/l2op_stickyA. Wrapper bash PID 4000942 (setsid), xargs PID 4000944 (-P 2). xargs exit code -> xargs_rc.
- Est ~2-2.5 h. Done when xargs_rc exists and 5 jobs/*/run.out end with JOBDONE.
- Finish: tar czf l2op_stickyA_out.tgz --exclude='*.mp4' --exclude='*.usd*' jobs pool_run.log; upload to gs://rss-frozen1000-sync/jobpool/out/l2op/stickyA/
  + each jobs/<sid>__g<k>/run.out as out/l2op/stickyA/<sid>__g<k>.run.out; RESULT.md (rc, runtime, md5s pkg/mech_prims/mech_runtime, last line per run.out);
  gsutil mv claimed/2_l2op_stickyA.md done/; OUT.md DONE line.

## Job 2: 5_film_crease_pool_b (CLAIMED, RUNNING)
- Lock holds pool1; in claimed/. Spec copy: fetch with gsutil cat gs://rss-frozen1000-sync/jobpool/claimed/5_film_crease_pool_b.md
- Setup verified: crease_pool.tgz 7c3da93f (ok), live usd_export c3dacc18, isaac_check a81883ce. sed path -> crease_pool_b applied.
- Started 19:38Z; fr_fleet.sh PID 4006408 (in ~/rss/pool/crease_pool_b/fleet.pid), cwd ~/rss/pool/crease_pool_b/film_reexport. Long-running (until queue drained/STOP).
- Done when PID exits and summary.jsonl ends fleet_done/fleet_stopped. Never kill in-flight scenes; early stop = touch ~/rss/pool/crease_pool_b/STOP.
- Finish: RESULT.md (rc, runtime, host, md5s) + summary.jsonl + logs/crease_*.line -> gs://rss-frozen1000-sync/jobpool/out/film/crease_pool_b/; mv claimed -> done/; OUT.md DONE.

## Next session
- Check both jobs; finish any that are done; re-check queue for new jobs (load/GPU permitting; Isaac ~1.4 GB GPU each).

## Session 2026-11-14T19:56:10Z
- stickyA: 4/5 run.out JOBDONE, egoinfinity g0 running; PIDs 4000942/4000944 alive. crease_pool_b fleet PID 4006408 alive.
- Queue: 5_f7e_fric_b NOT claimed (needs ~/rss/fixes/ dir, forbidden by brief) -> BLOCKED in OUT.md, waiting on coordinator via inbox.

## Session 2026-11-14T20:11Z
- Inbox empty. stickyA: 4/5 JOBDONE, egoinfinity g0 still running (since 19:46Z); PIDs 4000942/4000944 alive, no xargs_rc yet.
- crease_pool_b fleet PID 4006408 alive (33 min), summary.jsonl still accepting scenes.
- Queue: only 5_f7e_fric_b (still BLOCKED, no coordinator reply). Load 15/32. Nothing to do -> ended session.

## Session 2026-11-14T20:26Z
- Inbox empty. stickyA finished rc0 5/5 -> finished/uploaded/done/. crease_pool_b fleet PID 4006408 alive (~48 min).
- Queue: 9+ new 5_f7e_fric_<scene> jobs, all need ~/rss/fixes/ -> BLOCKED in OUT.md, not claimed. Waiting on coordinator.

## Session 2026-11-14T20:42:42Z
- Inbox empty. crease_pool_b fleet PID 4006408 alive (~64 min), scenes still ACCEPTED in summary.jsonl.
- Queue: 5x 4_f7e_band_* + 14x 5_f7e_fric_* all need ~/rss/fixes/ -> BLOCKED in OUT.md, not claimed. 9_ops_dummy2 gone (taken). Waiting on coordinator.

## Session 2026-11-14T20:57Z
- Inbox empty. crease_pool_b fleet PID 4006408 alive (~80 min).
- Claimed (lock=pool1, mv to claimed/) 4 new jobs; all started ~20:58-20:59Z. Still BLOCKED/unclaimed: f7e_band/fric (need ~/rss/fixes).

## Job 3: 3_l2op_l2_egoinfinity__Video_0def6b123f6c_g5_1405ed (RUNNING)
- l2job.sh md5 c1d1bdd6 (~/rss/pool/l2/l2job.sh). PID 4179039 (setsid). Work dir ~/rss/pool/l2/<job>/ (job.log). stdout ~/rss/pool/l2/runs/<job>.out
- Script uploads itself to out/l2op/<job>/ (RESULT.md first line DONE/FAILED). Finish: check gsutil cat out/l2op/<job>/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ prefix if FAILED); OUT DONE.
- NOTE: both l2 jobs share ~/rss/pool/l2tk/<md5> (rm -rf if OK missing) -> never start an l2 job while another is extracting.
## Job 4: 3_l2op_l2_egoinfinity__Video_1ddaa6de304d_g2_1405ed (RUNNING) PID 4183413; same layout/finish as Job 3.
## Job 5: 5_f7d_l1dev3_a (RUNNING) PID 4178949 (run_l1.sh) in ~/rss/pool/l1dev3_a; tgz md5 2b473498 ok; level1.py 38e81019 ok.
## Job 6: 5_f7d_l1dev3_b (RUNNING) PID 4179034 in ~/rss/pool/l1dev3_b; tgz md5 25548379 ok.
- l1dev3 done when run.out ends L1DONE (or STOP: -> FAILED_). Finish: tar czf out.tgz run.out out; gsutil cp -> out/f7d/l1dev3_<x>/out.tgz; RESULT.md (run.out lines, runtime from started_at, host, md5) same dir; mv claimed -> done/; OUT DONE.

## Session 2026-11-14T21:15Z
- Inbox empty. l1dev3_a (rt 112s) + l1dev3_b (rt 166s) L1DONE -> out.tgz+RESULT.md uploaded to out/f7d/l1dev3_<x>/, moved to done/, OUT DONE written. Jobs 5/6 DONE.
- l2 jobs 3/4 still running (PIDs 4179039/4183413, ~17 min). crease_pool_b fleet 4006408 alive (~98 min).
- Claimed 2 volbind jobs (lock pool1, in claimed/). filmjob.sh md5 b6abefc8 (~/rss/pool/film/filmjob.sh); toolkit cached ~/rss/pool/filmtk/9f070a.../ok.
## Job 7: 4_film_volbind_f4b543dd83b519b8462f6d53_9f070a (RUNNING) PID 37503 (setsid), stdout ~/rss/pool/film/runs/volbind_f4b543dd83b519b8462f6d53_9f070a.out
## Job 8: 4_film_volbind_y__GX011127_cac55dfd2113_9f070a (RUNNING) PID 42092, stdout ~/rss/pool/film/runs/volbind_y__GX011127_cac55dfd2113_9f070a.out
- Film finish: script uploads to out/film/<id>/ itself; done when PID gone and runs/<id>.out has 'RESULT X'. DONE/SKIPPED -> mv claimed/<job>.md done/; FAILED -> done/FAILED_<job>.md. OUT DONE.
- Queue (21:16Z): 1x 4_film_volbind left, ~95x 5_film_crease_*, 14x 5_f7e_fric_* (still BLOCKED, need ~/rss/fixes). GPU ~19/23 GB with 2 volbind+crease fleet -> no more Isaac jobs until a slot frees.

## Session 2026-11-14T21:33Z
- Inbox empty. Job 3 (l2 g5) DONE (RESULT DONE, g5 rc=0) -> done/, OUT DONE. Jobs 7/8 volbind: RESULT DONE (volbind FAIL line = result) -> done/, OUT DONE.
- Job 4 (l2 g2 1405ed) still running PID 4183413 (since 20:59Z). crease_pool_b fleet 4006408 alive (~1h56m).
- filmjob.sh re-fetched per spec: md5 now c208084c (was b6abefc8).
- Claimed + started 2 crease jobs (lock pool1, in claimed/). Same film finish rule as Jobs 7/8 (runs/<id>.out 'RESULT X'; out/film/<id>/).
## Job 9: 5_film_crease_-81e6-c162f4455224_seg_2_9f070a (RUNNING) PID 126577 (bash -c via setsid), stdout ~/rss/pool/film/runs/crease_-81e6-c162f4455224_seg_2_9f070a.out, start 21:34:27Z
## Job 10: 5_film_crease_-85d3-6c34d2ccd4ef_seg_1_9f070a (RUNNING) PID 134099, stdout runs/crease_-85d3-6c34d2ccd4ef_seg_1_9f070a.out, start 21:34:49Z
- Queue: ~115 crease left, 14 f7e_fric still BLOCKED (need ~/rss/fixes). GPU limit: each crease needs >=6 GB free -> max ~2 extra beside fleet+l2.
- NOTE: setsid in a bg job forks; real PID = pgrep -f "filmjob.sh <id>" (lowest).

## Session 2026-11-14T21:50Z
- Inbox empty. Jobs 9/10 crease RESULT DONE -> done/ (OUT DONE). Job 4 (l2 g2) still running PID 4183413; fleet 4006408 alive.
- f7e jobs UNBLOCKED: f7ejob.sh (md5 014e9579) writes only ~/rss/pool/<job>/; tgz band 9d64ecb8 / fric ec9aeb4e reference ~/rss/fixes only in comments. Claimed (locks both <job>.lock and <job>.md.lock = pool1).
## Job 11-13: 4_f7e_band3_{1873b5fd,347354e9,8752272d} (RUNNING) PIDs 164761/166756/169000; dir ~/rss/pool/band3_<x>/ (job.log). Script uploads RESULT.md itself (out/f7e/band3_<x>/, first line DONE|FAILED).
  Finish: PID gone -> gsutil cat out/f7e/band3_<x>/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ prefix if FAILED); OUT DONE.
## Job 14: 4_tri1_rodplug2_cmp01 (RUNNING) PID 171557 (run_cmp.sh), dir ~/rss/pool/rodplug2_cmp01 (started_at), tgz af578ef1 ok. Up to 4 Isaac slots, ~1-1.5h.
  Finish: run_cmp.out ends CMPDONE (script uploads out.tgz+summary.txt) -> RESULT.md (rc, runtime, host, tgz md5, last 5 lines run_cmp.out) + run_cmp.out -> out/tri1/rodplug2_cmp01/; mv claimed -> done/; OUT DONE.
- OUT written 2026-11-14T21:54:11Z. Next: finish Job 4/11-14 when done; then claim fric/crease as load (<38) and GPU (<~17 GB) allow.

## Session 2026-11-14T22:09Z
- Inbox empty. All prior jobs ended: Job 4 (l2 g2) RESULT DONE; band3 x3 RESULT DONE; rodplug2_cmp01 CMPDONE (rt 110s, all PASS); crease_pool_b fleet exited, summary ends fleet_stopped (12 scenes ACCEPTED, fleet.log empty).
  -> RESULT.md uploaded for crease_pool_b (+summary.jsonl, logs/*.line) and rodplug2_cmp01 (+run_cmp.out); all 6 moved claimed->done/. OUT DONE lines written.
## Job 15: 4_tri1_rodplug2_cmp04 (RUNNING) PID 192623, dir ~/rss/pool/rodplug2_cmp04, tgz 59508f0c ok, started 22:10Z
## Job 16: 4_tri1_rodplug2_cmp05 (RUNNING) PID 192863, dir ~/rss/pool/rodplug2_cmp05, tgz e4beab48 ok
  Finish same as Job 14: CMPDONE -> RESULT.md (rc, runtime, host, input tgz md5, last 5 lines) + run_cmp.out -> out/tri1/rodplug2_cmp0X/; mv claimed/<job>.md done/; OUT DONE.
- Jobs 15/16 rodplug2_cmp04 (rt 77s, 12/12 PASS) + cmp05 (5 sids, 10/10 PASS) CMPDONE -> RESULT.md+run_cmp.out uploaded, done/, OUT DONE.
## Job 17/18: 5_film_crease_9204b7884c5_seg_1__t0065_1aa097 / 5_film_crease_94272a03591_seg_3__t0088_1aa097 (RUNNING, start 22:13Z)
  filmjob.sh md5 2d300bfd, dir ~/rss/pool/<id>/ (script WIPES its dir at start; log = <id>/job.log, last line 'RESULT X'). PIDs 203954 / 204902.
  Finish: PID gone + job.log RESULT X (script uploads out/film/<id>/ itself). DONE/SKIPPED -> mv claimed/<job>.md done/; FAILED -> done/FAILED_<job>.md; OUT DONE.
## Job 19/20: 6_l2op_l2_caryx__EM1-0697_all_1405ed / ..._EM1-0699_all_1405ed (RUNNING, start 22:14/22:15Z)
  l2job.sh md5 3741853a (new). PIDs 221044 / 226819. stdout ~/rss/pool/l2/runs/<id>.out. Finish as Job 3 (gsutil cat out/l2op/<id>/RESULT.md | head -1; mv to done/, FAILED_ prefix if FAILED).
- Queue left (22:16Z): ~19 crease, 4 l2op (prio 6). GPU 7 GB and ramping with 4 Isaac jobs -> not claiming more this session.

## Session 2026-11-14T22:17Z
- Inbox empty. Jobs 17-20 all running (PIDs 203954/204902/221044/226819, 2-4 min old). Load 15/32, GPU 7/23 GB ramping. Nothing to finish; not claiming more until these settle. Ended session.

## Session 2026-11-14T22:33Z
- Inbox empty. Jobs 17/18 crease RESULT DONE -> done/, OUT DONE. Jobs 19/20 (caryx l2) still running PIDs 221044/226819.
- NOTE: other runners lock with <job>.md.lock (lost holoassist to rss-pool-s5; removed my stray .lock). Always write BOTH <job>.lock and <job>.md.lock and check both.
- l2job.sh from spec now md5 f73c1d4e, copied per spec to ~/rss/pool/<id>/l2job.sh; stdout still ~/rss/pool/l2/runs/<id>.out; work dir ~/rss/pool/l2/<id>/.
## Job 21: 6_l2op_l2_egoinfinity__Video_91d7dab0ff26_all_1405ed (RUNNING) PID 256039, start 22:33:36Z
## Job 22: 6_l2op_l2_openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201_all_1405ed (RUNNING) PID 263157
  Finish as Job 3: gsutil cat out/l2op/<id>/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ prefix if FAILED); OUT DONE.
- Queue left: 3x 6_l2op openaoe. 4 jobs running; next session claim more if load/GPU OK.
## Job 23: 6_l2op_l2_openaoe__raw_019fd53e-b2d7-4ccf-8b9e-db8548486bac_seg_1_all_1405ed (RUNNING) PID 267418, start 22:35Z. Same finish as Job 21.
- Lost 019febd1 (rss-pool-s2) and 019ff049 (rss-pool-s6); removed my stray .lock files. Queue now empty. Running: 19,20,21,22,23. Load 25/32 at 22:35Z.

## Session 2026-11-14T22:50Z
- Inbox empty. Jobs 19-23 (l2) all still running (PIDs 221044/226819/256039/263157/267418). Load 29/32, GPU 12/23 GB.
- Lost 3_tri1_gateU_cmp00 .md.lock to rss-pool-s1 (removed my stray .lock).
## Job 24: 3_tri1_gateU_cmp01 (RUNNING) PID 297696 (run_gU.sh; parent bash 297493), dir ~/rss/pool/gateU_cmp01 (started_at, run_gU.out), tgz 48c2f20b ok. Up to 3 Isaac slots, ~40-90 min.
  Finish: PID gone -> gsutil cat out/tri1/gateU_cmp01/RESULT.md | head -1 (script uploads RESULT/summary/out.tgz itself); mv claimed/3_tri1_gateU_cmp01.md done/ (FAILED_ prefix if FAILED); OUT DONE.
- Queue (22:50Z): gateU cmp02-05, 4 selfcoll, 7 crease, many 6_l2op. Not claiming more: 6 jobs running, load near limit.

## Session 2026-11-14T23:06Z
- Inbox empty. Job 24 gateU_cmp01 RESULT DONE (5/5 PASS, 57s) -> done/, OUT DONE. Jobs 19-23 (l2) still running.
## Job 25: 4_l2d_l2d_base_5d700e_g0_340c8a (RUNNING) PID 341490, start 23:07Z. l2djob.sh md5 ebc50bf7; stdout ~/rss/pool/l2d/runs/l2d_base_5d700e_g0_340c8a.out
  Finish: PID gone -> gsutil cat out/l2d/l2d_base_5d700e_g0_340c8a/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ prefix if FAILED); OUT DONE. Timeout 105 min.
- Queue (23:07Z): ~100 jobs (2 more l2d, evaluator2, f7e_fric4, selfcoll, ...). Load 31/32 (limit 38), GPU 12/23 GB, 6 jobs running -> not claiming more this session.

## Session 2026-11-14T23:22Z
- Inbox empty. Job 20 (caryx 0699) RESULT DONE -> done/, OUT DONE. Still running: 19 (221044), 21-23 (256039/263157/267418), 25 l2d (341490).
## Job 26: 5_f7d_l1g68c (RUNNING) PID 381185 (bash -c wrapper; run_l1.sh 381186), dir ~/rss/pool/l1g68c (t0, run.out, finish.out), tgz 91d9c636 ok, start 23:23Z.
  finish.sh runs automatically after run_l1.sh and uploads out/f7d/l1g68c/ (RESULT.md first line DONE|FAILED).
  Finish: PID gone -> gsutil cat out/f7d/l1g68c/RESULT.md | head -1; mv claimed/5_f7d_l1g68c.md done/ (FAILED_ prefix if FAILED); OUT DONE.
- Queue (23:23Z): ~50 prio-5 (evaluator2, f7e_fric5, l2b, l2c) + ~77 prio-6 l2op. Load 28/32, GPU 12/23 GB, 7 jobs running -> not claiming more this session.

## Session 2026-11-14T23:38Z
- Inbox empty. Job 22 (openaoe 019fd53a) + Job 25 (l2d base g0) RESULT DONE -> done/, OUT DONE. Still running: 19 (221044), 21 (256039), 23 (267418), 26 l1g68c (381185).
## Job 27: 4_l2d_l2d_pin2_5d700e_g0_db26e8 (RUNNING) PID 413994, start 23:39:51Z. l2djob.sh md5 ebc50bf7, dir ~/rss/pool/l2d_pin2_5d700e_g0_db26e8, stdout ~/rss/pool/l2d/runs/l2d_pin2_5d700e_g0_db26e8.out
  Finish: PID gone -> gsutil cat out/l2d/l2d_pin2_5d700e_g0_db26e8/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
## Job 28: 4_film_live_y__GX011151_98f66b98c340_a0472f (RUNNING) PID 414192, start 23:39:53Z. filmjob.sh md5 9c435f52, dir ~/rss/pool/live_y__GX011151_98f66b98c340_a0472f (job.log), stdout ~/rss/pool/film/runs/<id>.out
  Finish: PID gone -> gsutil cat out/film/<id>/RESULT.md | head -1; DONE/SKIPPED -> done/; FAILED -> done/FAILED_; OUT DONE.
- Queue (23:39Z): 53 4_film_live, 3 4_l2d pin2, ~130 prio5, ~76 prio6. 6 jobs running, load 21/32, GPU 12/23 GB -> no more this session.

## Session 2026-11-14T23:55Z
- Inbox empty. Job 28 (film live GX011151) RESULT DONE -> done/, OUT DONE. Still running: 19 (221044), 21 (256039), 23 (267418), 26 l1g68c (381185), 27 l2d pin2 (413994).
## Job 29: 5_film_live_-81e6-c162f4455224_seg_2_a0472f (RUNNING) PID 442578, start 23:56Z. filmjob.sh 9c435f52, dir ~/rss/pool/live_-81e6-c162f4455224_seg_2_a0472f, stdout ~/rss/pool/film/runs/<id>.out
  Finish as Job 28: gsutil cat out/film/<id>/RESULT.md | head -1; DONE/SKIPPED -> done/; FAILED -> done/FAILED_; OUT DONE.
- Queue (23:56Z): no prio<=4; 430 5_film_live, ~45 other prio5, ~80 prio6. 6 jobs running, load 23/32, GPU ~14/23 GB -> no more this session.

## Session 2026-11-15T00:11Z
- Inbox empty. All 6 running (19 221044, 21 256039, 23 267418, 26 l1g68c 381185, 27 l2d pin2 413994, 29 film live 442578). Load 22.5/32, GPU 12/23 GB.
- Tried 4_l2a_l2a_diag1_9c300e_g1_2db980: my .lock/.md.lock created OK, but rss-pool-s6 mv'd it to claimed/ first (00:12:00). Killed my started run by PID (471526 tree), removed my queue locks + local dir; nothing uploaded.
  LESSON: do gsutil mv to claimed/ and confirm success BEFORE starting the script (use && chain, not ;).
- Not claiming more this session (6 running).

## Session 2026-11-15T00:27Z
- Inbox empty. Job 27 (l2d pin2) RESULT DONE + Job 29 (film live -81e6 seg2) RESULT DONE -> done/, OUT DONE. Still running: 19 (221044), 21 (256039), 23 (267418), 26 l1g68c (381185).
## Job 30: 4_film_live_2f8c117662d_83c657f7aed5_a0472f (RUNNING) PID 512347, start 00:28:43Z. filmjob.sh 9c435f52, dir ~/rss/pool/live_2f8c117662d_83c657f7aed5_a0472f, stdout ~/rss/pool/film/runs/<id>.out
  Finish as Job 28: gsutil cat out/film/<id>/RESULT.md | head -1; DONE/SKIPPED -> done/; FAILED -> done/FAILED_; OUT DONE.
- Queue (00:28Z): 1 more 4_film_live (eed145...), 22 prio5, 235 prio6, 47 prio7. GPU 10.7/23 GB before Job 30 -> not claiming another Isaac job this session.

## Session 2026-11-15T00:44Z
- Inbox empty. Still running: 19 (221044), 21 (256039), 23 (267418), 26 l1g68c (381185), 30 film live (512347). Load 18/32, GPU 12.3/23 GB.
## Job 31: 5_evaluator2_l2s_1c1af7d5_p3 (RUNNING) wrapper PID 568971 (setsid), xargs 568972 (-P 2), start 00:45Z (started_at epoch). Dir ~/rss/pool/l2s_1c1af7d5_p3; tgz 348c63f5 ok. Locks claimed/<job>.lock + .md.lock = pool1.
  Spec header says "Job 7_evaluator2..." but file is 5_ (anomaly, note in RESULT). ~105 min.
  Done when xargs_rc exists. Finish: tar czf l2s_1c1af7d5_p3_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt;
  gsutil cp -> out/evaluator2/l2s_1c1af7d5_p3/; RESULT.md (rc, runtime, tgz md5 348c63f5..., count jobs/*/*/run.out ending JOBDONE, success=21) same dir; mv claimed -> done/; OUT DONE.
- Not claiming more this session (6 running).

## Session 2026-11-15T01:00Z
- Inbox empty. Job 26 l1g68c RESULT DONE (5509s) -> done/, OUT DONE. Still running: 19 (221044), 21 (256039), 23 (267418), 30 film live (512347), 31 evaluator2 (568971).
- Load 42.8/32 (over 38 limit) -> not claiming more this session.

## Session 2026-11-15T01:15:38Z
- Inbox empty. Job 23 (openaoe 019fd53e) RESULT DONE -> done/, OUT DONE. Still running: 19 (221044), 21 (256039), 30 film live (512347), 31 evaluator2 (568971).
- Load 28/32, GPU 7.5/23 GB.
- Removed my stale queue/5_f7d_l1g68c.{lock,md.lock}.
## Job 32: 4_l2a_l2a_base2_477d2a_g0_340c8a (RUNNING) PID 650126 (bash -c wrapper; real = lowest pgrep -f "l2job.sh l2a_base2_477d2a"), start 01:16:20Z. l2a_job.sh md5 04affc94, dir ~/rss/pool/l2a_base2_477d2a_g0_340c8a, stdout ~/rss/pool/l2a/runs/l2a_base2_477d2a_g0_340c8a.out. Timeout 150 min.
  Finish: PID gone -> gsutil cat out/l2a/l2a_base2_477d2a_g0_340c8a/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
- 5 running now (19, 21, 30, 31, 32). Not claiming more this session. Queue: 1 4_l2a oh2, 15 prio5, 151 prio6, 47 prio7.
- Lost 4_l2a oh2 (already in claimed/ by another runner); removed my stray locks. Session ended 01:17Z.

## Session 2026-11-15T01:32Z
- Inbox empty. Job 31 evaluator2 l2s_1c1af7d5_p3 (rc0, 21/21 JOBDONE, 2388s) -> out.tgz+RESULT.md uploaded, done/, OUT DONE. Job 32 l2a base2 RESULT DONE -> done/, OUT DONE.
- Still running: 19 (221044), 21 (256039), 30 film live (512347).
- Lost 4_l2d v4s2 (already claimed); removed my stray locks. v4as gone too.
- New helper ~/rss/agents/pool1/bin/claim_film.sh <job> : checks claimed/locks, writes both locks, mv to claimed/, runs Setup, starts Run via setsid; stdout ~/rss/pool/film/runs/<id>.out.
## Job 33: 6_film_live_0221485c8bc43f6dcdff2ad4_8cb673 (RUNNING) PID 709989, start 01:33:52Z. filmjob 93c2f136.
## Job 34: 6_film_live_04e64a178c4f947fe62b805f_8cb673 (RUNNING) PID 716338, start 01:34:15Z.
  Finish (33/34): PID gone -> gsutil cat out/film/<id>/RESULT.md | head -1; DONE/SKIPPED -> mv claimed/<job>.md done/; FAILED -> done/FAILED_<job>.md; OUT DONE.
- Queue (01:34Z): ~225 prio6 (film_live etc), 47 prio7. 5 running -> no more this session.

## Session 2026-11-15T01:49Z
- Inbox empty. All running: 19 (221044), 21 (256039), 30 film live (512347, active python at 01:49), 33 (709989), 34 (716338). Load 28.5/32, GPU 7.5/23 GB.
- Removed my stale queue/4_l2a_l2a_base2_477d2a_g0_340c8a.{lock,md.lock} (content pool1). 4_f7c_f7crt06 gone (taken).
## Job 35: 6_film_live_-830a-799ed571099d_seg_2_8cb673 (RUNNING) PID 743504, start 01:50:22Z, via claim_film.sh. Finish as Job 33/34.
- Queue (01:50Z): ~260 prio6, 47 prio7. 6 running -> no more this session.

## Session 2026-11-15T02:05Z
- Inbox empty. Jobs 19 (caryx 0697), 30 (film live 2f8c), 34 (film live 04e64), 35 (film live -830a seg2) RESULT DONE -> done/, OUT DONE. Removed my claimed/ locks for 30 and 19.
- Still running: 21 (256039), 33 (709989).
## Job 36: 4_l2d_l2d_v4sd_eca70b_g0_f7c616 (RUNNING) PID 783952, start 02:06:56Z. l2djob.sh ebc50bf7, dir ~/rss/pool/l2d_v4sd_eca70b_g0_f7c616 (NOTE dir = job name minus "4_l2d_"), stdout ~/rss/pool/l2d/runs/l2d_v4sd_eca70b_g0_f7c616.out. My queue/<job>.lock+.md.lock -> rm after finish.
  Finish: PID gone -> gsutil cat out/l2d/l2d_v4sd_eca70b_g0_f7c616/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
- Lost 4_l2d v4sd_5d700e (taken); 4_l2a bic1 has other runner's md.lock. Queue: 347 prio6, 47 prio7. 3 running, load 8 -> could claim more next session.
## Job 37: 6_film_live_-8401-5878b5e226b9_seg_2_8cb673 (RUNNING) PID 791324, start 02:07:36Z, via claim_film.sh.
## Job 38: 6_film_live_-84d7-66d93bf6d379_seg_4_8cb673 (RUNNING) PID 796972, start 02:08:10Z.
  Finish (37/38) as Job 33/34: gsutil cat out/film/<id>/RESULT.md | head -1; DONE/SKIPPED -> done/; FAILED -> done/FAILED_; OUT DONE.
- 5 running (21, 33, 36, 37, 38). Session ended 02:08Z.

## Session 2026-11-15T02:23Z
- Inbox empty. Job 36 (l2d v4sd eca70b) + Job 38 (film live -84d7 seg4) RESULT DONE -> done/, OUT DONE; removed my queue locks for 36.
- Still running: 21 (256039), 33 (709989), 37 (791324).
## Job 39: 4_l2a_l2a_bic1_5a2f35_g4_d7fcfa (RUNNING) PID 829111, start 02:24:45Z, via claim_film.sh (stdout ~/rss/pool/film/runs/l2a_bic1_5a2f35_g4_d7fcfa.out). l2job.sh 04affc94, dir ~/rss/pool/l2a_bic1_5a2f35_g4_d7fcfa. Timeout 150.
  Finish: PID gone -> gsutil cat out/l2a/l2a_bic1_5a2f35_g4_d7fcfa/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
## Job 40: 6_film_live_-85ba-1cefebc29c6e_seg_6_67b29e (RUNNING) PID 837113, start 02:25:18Z.
## Job 41: 6_film_live_-8889-36e4b3a95cfd_seg_4_67b29e (RUNNING) PID 842936, start 02:25:37Z.
  Finish (40/41) as Job 33/34: gsutil cat out/film/<id>/RESULT.md | head -1; DONE/SKIPPED -> done/; FAILED -> done/FAILED_; OUT DONE.
- 6 running (21, 33, 37, 39, 40, 41). Session ended 02:26Z.

## Session 2026-11-15T02:40Z
- Inbox empty. All 6 still running: 21 (256039), 33 (709989), 37 (791324), 39 l2a bic1 (wrapper 829111 exited; real l2job.sh PID 831268, running g4), 40 (837113), 41 (842936).
- Load 33.5/32, GPU 12.5/23 GB -> not claiming more. Session ended.

## Session 2026-11-15T02:56Z
- Inbox empty. Job 39 (l2a bic1 5a2f35 g4) RESULT DONE (rc0, fail path = result) -> done/, OUT DONE; removed my queue locks. NOTE: claimed/<job>.md.lock said rss-pool-s12 (not pool1) - I removed it before noticing; reported in OUT.
- Still running: 21 (256039), 33 (709989), 37 (791324), 40 (837113), 41 (842936).
## Job 42: 6_film_live_3818f6659e0_seg_1__t0000_67b29e (RUNNING) PID 936727, start 02:57:11Z via claim_film.sh. Finish as Job 33/34.
- 6 running, load 17.6, GPU 7.7/23 GB. Queue: 285 prio6, 47 prio7. Session ended.

## Session 2026-11-15T03:12Z
- Inbox empty. Job 42 (film live 3818f seg1) RESULT DONE -> done/, OUT DONE. Still running: 21 (256039), 33 (709989), 37 (791324), 40 (837113), 41 (842936).
## Job 43: 4_l2d_l2d_base_5d700e_g18_340c8a (RUNNING) PID 991521 (lowest pgrep -f "l2djob.sh l2d_base_5d700e_g18"), start 03:13:12Z via claim_film.sh. Dir ~/rss/pool/l2d_base_5d700e_g18_340c8a, stdout ~/rss/pool/film/runs/l2d_base_5d700e_g18_340c8a.out. My queue/<job>.lock+.md.lock -> rm after finish. Timeout 105.
  Finish: PID gone -> gsutil cat out/l2d/l2d_base_5d700e_g18_340c8a/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
- 6 running, load 22.5, GPU 8.7/23 GB. Queue: 7 prio4 l2d, 10 prio5 l2d v3r, 365 prio6, 47 prio7. Session ended.

## Session 2026-11-15T03:28Z
- Inbox empty. Job 21 (egoinfinity 91d7dab0ff26) RESULT DONE -> done/, OUT DONE; removed my claimed/ .lock.
- Still running: 33 (709989), 37 (791324), 40 (837113), 41 (842936), 43 l2d g18 (real PID 993789).
## Job 44: 5_film_livefull_cc7a4be5b1c1e3b33fde2d6d_67b29e (RUNNING) PID 1045533, start 03:29:24Z via claim_film.sh (filmjob 93c2f136). Finish as Job 33/34 (out/film/<id>/RESULT.md).
- 6 running, load 17, GPU 12/23 GB before Job 44. Queue: 8 prio5 livefull, 451 prio6, 47 prio7. Session ended.

## Session 2026-11-15T03:44Z
- Inbox empty. Jobs 37 (film live -8401 seg2), 40 (-85ba seg6), 43 (l2d g18), 44 (livefull cc7a4) RESULT DONE -> done/, OUT DONE; removed my queue locks for 43.
- Still running: 33 (709989), 41 (842936).
## Job 45: 4_l2a_l2a_v4c_4486ab_g1_987cdf (RUNNING) PID 1105517, start 03:45:51Z via claim_film.sh (stdout ~/rss/pool/film/runs/l2a_v4c_4486ab_g1_987cdf.out). My queue/<job>.lock+.md.lock -> rm after finish.
  Finish: PID gone -> gsutil cat out/l2a/l2a_v4c_4486ab_g1_987cdf/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
## Job 46: 4_l2c_l2c_arc_595c1f_g0_3409ab (RUNNING) PID 1110115, start 03:46:11Z (l2cjob dfda9f8f). stdout ~/rss/pool/film/runs/l2c_arc_595c1f_g0_3409ab.out. Queue locks -> rm after finish.
  Finish: PID gone -> gsutil cat out/l2c/l2c_arc_595c1f_g0_3409ab/RESULT.md | head -1 (if missing check spec Output); mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
- Lost 4_l2b g5 (taken). 4 running, load ~5, GPU 4/23 GB at start. Queue: ~24 prio4 (l2a v4c/v4h, l2c). NOTE: avoid starting two jobs with same toolkit md5 at once (shared extraction). Session ended.

## Session 2026-11-15T04:01Z
- Inbox empty. Jobs 33, 41, 45, 46 RESULT DONE -> done/, OUT DONE; removed my queue locks for 45/46 and stale cc7a4 (Job 44) queue locks.
## Job 47: 5_f7c_f7cfc13s (RUNNING) PID 1161639, start 04:03:03Z via claim_film.sh (fcjob dcb6f5ed), stdout ~/rss/pool/film/runs/f7cfc13s.out. Queue locks -> rm after finish. Timeout 105.
  Finish: PID gone -> gsutil cat out/f7c/f7cfc13s/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
## Job 48: 5_f7e_fric6_84d6a129 (RUNNING) PID 1167440, start 04:03:42Z (f7ejob e70d3f96), stdout ~/rss/pool/film/runs/fric6_84d6a129.out. Timeout 720 (1-6 h). Queue locks -> rm after finish.
  Finish: PID gone -> gsutil cat out/f7e/fric6_84d6a129/RESULT.md | head -1; mv to done/ (FAILED_ if FAILED); OUT DONE.
## Job 49: 5_l2b_l2b_all5_02cc60_g0_c8225a (RUNNING) PID 1171915, start 04:04:57Z, stdout ~/rss/pool/film/runs/l2b_all5_02cc60_g0_c8225a.out. Queue locks -> rm after finish.
  Finish: PID gone -> gsutil cat out/l2b/l2b_all5_02cc60_g0_c8225a/RESULT.md | head -1; mv to done/ (FAILED_ if FAILED); OUT DONE.
- tri2 + 3 livefull taken by others. Queue: ~137 5_l2b (shared toolkit c8225a: start one at a time after extraction), 440 6_film, 73 l2op. Next session: claim more l2b if load/GPU OK.

## Session 2026-11-15T04:20Z
- Inbox empty. Job 49 (l2b all5 g0) RESULT DONE -> done/, OUT DONE; removed queue locks. Still running: 47 f7cfc13s (1161639), 48 fric6 (1167440).
## Job 50: 4_l2c_l2c_arc_595c1f_g1_3409ab (RUNNING) PID 1208824 (l2cjob.sh), start 04:20:59Z via claim_film.sh, stdout ~/rss/pool/film/runs/l2c_arc_595c1f_g1_3409ab.out. Queue locks -> rm after finish.
  Finish: PID gone -> gsutil cat out/l2c/l2c_arc_595c1f_g1_3409ab/RESULT.md | head -1; mv claimed/<job>.md done/ (FAILED_ if FAILED); OUT DONE.
## Job 51: 4_film_live_y__GX011422_31cbe13196e7_8cb673 (RUNNING) PID 1214487, start 04:21:32Z. Finish as Job 33/34 (out/film/<id>/RESULT.md); rm queue locks after.
- Lost 4_film_live_5da26ff3aaf (already claimed). 4 running, load 18, GPU 2.5 GB at start. NOTE: claim_film.sh pid= only works for filmjob; use pgrep -f "<id>" otherwise. Session ended.

## Session 2026-11-15T04:36Z
- Inbox empty. Jobs 47 (f7cfc13s), 50 (l2c arc g1), 51 (film live GX011422) RESULT DONE -> done/, OUT DONE; removed queue locks.
- Still running: 48 fric6 (1167440).
## Job 52/53: 2_evaluator2_l2s_296e5ec8_p0 / _p1 (RUNNING) wrapper PIDs 1262783 / 1267443 (setsid, xargs -P 2), start 04:38Z (started_at epoch). Dirs ~/rss/pool/l2s_296e5ec8_p{0,1}; tgz fed82022 ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Done when xargs_rc exists. Finish: tar czf l2s_296e5ec8_pX_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt;
  gsutil cp -> out/evaluator2/l2s_296e5ec8_pX/; RESULT.md (rc, runtime, tgz md5, count jobs/*/*/run.out ending JOBDONE, success=21) same dir; mv claimed -> done/; OUT DONE.
- 5 Isaac-ish slots in use (2+2+fric6). Queue: 2 evaluator2 (p2,p3), 6 4_l2c jd, ~136 l2b, 377 6_film. Next session: claim more if load/GPU OK. Session ended.

## Session 2026-11-15T04:54Z
- Inbox empty. All running: 48 fric6 (1167440, 50 min), 52/53 evaluator2 p0/p1 (1262783/1267443, 16 min, no xargs_rc yet).
- Load 41.7/32 (over 38 limit), GPU 7.7/23 GB -> not claiming. Session ended.

## Session 2026-11-15T05:09Z
- Inbox empty. All running: 48 fric6 (1167440, 66 min), 52/53 evaluator2 p0/p1 (1262783/1267443, 31 min, no xargs_rc yet).
- Load 49.5/32 (over 38 limit), GPU 9/23 GB -> not claiming. Session ended.

## Session 2026-11-15T05:24Z
- Inbox empty. All running: 48 fric6 (1167440, 81 min), 52/53 evaluator2 p0/p1 (1262783/1267443, 46 min, no xargs_rc yet).
- Load 53.9/32 (over 38 limit), GPU 8.6/23 GB -> not claiming. Session ended.

## Session 2026-11-15T05:35Z
- Inbox item handled: coordinator 05:34Z -> claim nothing until 15-min load < 32 (1.0x cores); max 4 own jobs from now; don't kill running jobs.
- All running: 48 fric6 (1167440, 91 min), 52/53 evaluator2 p0/p1 (1262783/1267443, 57 min, no xargs_rc yet). Load 63.7 (15-min 54.5) -> not claiming. Session ended.

## Session 2026-11-15T05:50Z
- Inbox: no new items (05:34Z item already handled). All running: 48 fric6 (1167440, 106 min), 52/53 evaluator2 p0/p1 (1262783/1267443, 72 min, no xargs_rc yet).
- Load 51 (15-min 69) > 32 -> not claiming. Session ended.

## Session 2026-11-15T06:06:24Z
- Inbox: no new items. Job 48 fric6 RESULT DONE (114 min) -> done/, OUT DONE. Job 52 evaluator2 p0 (rc0, 21/21, 5037s) -> out.tgz+RESULT.md uploaded, done/, OUT DONE. Queue locks removed for both.
- Still running: 53 evaluator2 p1 (1267443, ~87 min, no xargs_rc yet).
- Load 1/5/15 = 13.9/28.5/46.3; 15-min > 32 -> not claiming (coordinator 05:34Z rule, max 4 own jobs). Session ended.

## Session 2026-11-15T06:21Z
- Inbox: no new items. Job 53 evaluator2 p1 (rc0, 21/21, 5228s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- 15-min load 15.8 < 32, GPU 0 -> claimed 2 (max 4 own per coordinator).
## Job 54/55: 2_evaluator2_l2s_cd7ea05e_p0 / _p1 (RUNNING) wrappers 1585382 / 1586230 (setsid bash -c, xargs -P 2), start 06:23Z (started_at epoch). Dirs ~/rss/pool/l2s_cd7ea05e_p{0,1}; tgz aaad5fd8 ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Done when xargs_rc exists. Finish as Job 52/53 (tar ... jobs pool_run.log MD5S.txt -> l2s_cd7ea05e_pX_out.tgz; out/evaluator2/l2s_cd7ea05e_pX/; RESULT.md; mv claimed->done/; OUT DONE).
- Not claiming more this session (watch load from 2 evaluator2). Queue: 6 more 2_evaluator2 (27f40517 p0-3, cd7ea05e p2/p3). Session ended.

## Session 2026-11-15T06:38Z
- Inbox: no new items. Jobs 54/55 (evaluator2 cd7ea05e p0/p1) running 15 min (p0 6/8, p1 9/11 run.out JOBDONE so far), no xargs_rc yet.
- Load 23.5 (15-min 20.4) < 32, GPU 4.9/23 GB -> claimed 1 more (3 own jobs, max 4).
## Job 56: 2_evaluator2_l2s_cd7ea05e_p2 (RUNNING) wrapper PID 1643164 (setsid bash -c, xargs -P 2), start 06:39Z (started_at epoch). Dir ~/rss/pool/l2s_cd7ea05e_p2; tgz aaad5fd8 ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_cd7ea05e_p2_out.tgz; out/evaluator2/l2s_cd7ea05e_p2/; RESULT.md; mv claimed->done/; OUT DONE).
- Not claiming more this session. Session ended.

## Session 2026-11-15T06:54Z
- Inbox: no new items. Jobs 54/55/56 evaluator2 cd7ea05e p0/p1/p2 running (p0 8/10, p1 15/17, p2 7/9 JOBDONE so far; no xargs_rc). p2 real xargs wrapper PID 1643175 (1643164 gone).
- Load 59.3 (15-min 37.7) > 32 -> not claiming. Session ended.

## Session 2026-11-15T07:05Z
- Inbox item handled: coordinator 07:04Z -> claim ONLY jobs WITHOUT a 'Runner: bash' line, max 2 at a time, only while 15-min load < 32.
- Jobs 54/55/56 evaluator2 cd7ea05e p0/p1/p2 running (p0 9/11, p1 15/17, p2 11/13 JOBDONE; no xargs_rc). PIDs 1585382/1586230/1643175 alive.
- Load 52.6 (15-min 46) > 32 -> not claiming. Session ended.

## Session 2026-11-15T07:20Z
- Inbox: no new items. Jobs 54/55/56 evaluator2 cd7ea05e p0/p1/p2 running (p0 11/13, p1 17/19, p2 15/17 JOBDONE; no xargs_rc). PIDs 1585382/1586230/1643175 alive.
- Load 99.9 (15-min 62.4) > 32 -> not claiming. Session ended.

## Session 2026-11-15T07:35Z
- Inbox: no new items. Jobs 54/55/56 evaluator2 cd7ea05e p0/p1/p2 running (p0 13/15, p1 17/19, p2 16/18 JOBDONE; no xargs_rc). PIDs 1585382/1586230/1643175 alive.
- Load 62.8 (15-min 67.6) > 32 -> not claiming. Session ended.

## Session 2026-11-15T07:50Z
- Inbox: no new items. Jobs 54/55/56 evaluator2 cd7ea05e p0/p1/p2 running (p0 19/21, p1 20/21, p2 18/20 JOBDONE; no xargs_rc). PIDs 1585382/1586230/1643175 alive.
- Load 52.3 (15-min 58) > 32 -> not claiming. Session ended.

## Session 2026-11-15T08:05Z
- Inbox: no new items. Jobs 54 (p0, 5384s) + 56 (p2, 4509s) evaluator2 cd7ea05e rc0 21/21 -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 55 evaluator2 cd7ea05e p1 (1586230, 20/21 JOBDONE).
- 15-min load 23 < 32; evaluator2 jobs have no 'Runner: bash' line -> claimed 1 (2 own max).
## Job 57: 2_evaluator2_l2s_09ff6d75_p0 (RUNNING) wrapper PID 1876709 (setsid bash -c, xargs -P 2), start 08:08Z (started_at epoch). Dir ~/rss/pool/l2s_09ff6d75_p0; tgz 84c29aca ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_09ff6d75_p0_out.tgz; out/evaluator2/l2s_09ff6d75_p0/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- Queue (08:07Z): non-bash = 2_evaluator2 09ff6d75 p1-3, fe9961e8 p0-3, 4_l2a p9_8a3fd8 g0 (prio 6/7 not checked). Next session: claim if own<2 and 15-min load<32. Session ended.

## Session 2026-11-15T08:23Z
- Inbox: no new items. Job 55 evaluator2 cd7ea05e p1 (rc0, 21/21, 6949s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 57 evaluator2 09ff6d75 p0 (1876709, 6/8 JOBDONE so far).
- 15-min load 17.3 < 32; p3 spec has no 'Runner: bash' -> claimed (2 own = max).
## Job 58: 2_evaluator2_l2s_09ff6d75_p3 (RUNNING) wrapper PID 1923401 (setsid bash -c), xargs 1923402 (-P 2), start 08:25Z (started_at epoch). Dir ~/rss/pool/l2s_09ff6d75_p3; tgz 84c29aca ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_09ff6d75_p3_out.tgz; out/evaluator2/l2s_09ff6d75_p3/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- 2 own jobs running (57, 58) = max. Session ended.

## Session 2026-11-15T08:40Z
- Inbox: no new items. Jobs 57 (p0, 9/11 JOBDONE) + 58 (p3, 13/15) evaluator2 09ff6d75 running, PIDs 1876709/1923401 alive, no xargs_rc yet.
- 2 own jobs = max -> not claiming. Load 15-min 20. Session ended.

## Session 2026-11-15T08:55Z
- Inbox: no new items. Job 58 evaluator2 09ff6d75 p3 (rc0, 21/21, 1488s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 57 evaluator2 09ff6d75 p0 (1876709, 12/14 JOBDONE).
- 15-min load 16.4 < 32; fe9961e8_p2 has no 'Runner: bash' -> claimed (2 own = max).
## Job 59: 2_evaluator2_l2s_fe9961e8_p2 (RUNNING) wrapper PID 2011931 (setsid bash -c), xargs 2011932, start 08:56Z (started_at epoch). Dir ~/rss/pool/l2s_fe9961e8_p2; tgz bd161b89 ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_fe9961e8_p2_out.tgz; out/evaluator2/l2s_fe9961e8_p2/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- Queue: fe9961e8_p3 non-bash still open. Session ended.

## Session 2026-11-15T09:11Z
- Inbox: no new items. Job 57 evaluator2 09ff6d75 p0 (rc0, 21/21, 3773s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 59 evaluator2 fe9961e8 p2 (real wrapper 2011932, 8/10 JOBDONE).
- 15-min load 20.4 < 32; fe9961e8_p3 no 'Runner: bash' -> claimed (2 own = max).
## Job 60: 2_evaluator2_l2s_fe9961e8_p3 (RUNNING) wrapper (setsid bash -c) PID 2072894, start 09:13Z (started_at epoch). Dir ~/rss/pool/l2s_fe9961e8_p3; tgz bd161b89 ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_fe9961e8_p3_out.tgz; out/evaluator2/l2s_fe9961e8_p3/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- Session ended.

## Session 2026-11-15T09:28Z
- Inbox: no new items. Jobs 59 (fe9961e8 p2, 15/17 JOBDONE, PID 2011932) + 60 (fe9961e8 p3, 11/13, PID 2072894) running, no xargs_rc yet.
- 2 own jobs = max -> not claiming. 15-min load 23.5. Session ended.

## Session 2026-11-15T09:43Z
- Inbox: no new items. Job 60 evaluator2 fe9961e8 p3 (rc0, 21/21, 1670s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 59 evaluator2 fe9961e8 p2 (2011932/xargs 2012132, 17/19 JOBDONE).
- 15-min load 21 < 32; 482c953e_p0 no 'Runner: bash' -> claimed (2 own = max).
## Job 61: 2_evaluator2_l2s_482c953e_p0 (RUNNING) wrapper PID 2167400 (setsid bash -c), xargs 2167401, start 09:45Z (started_at epoch). Dir ~/rss/pool/l2s_482c953e_p0; tgz 1ef60d4a ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_482c953e_p0_out.tgz; out/evaluator2/l2s_482c953e_p0/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- Queue: 482c953e p1-p3 non-bash still open. Session ended.

## Session 2026-11-15T10:00Z
- Inbox: no new items. Job 59 evaluator2 fe9961e8 p2 (rc0, 21/21, 3456s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 61 evaluator2 482c953e p0 (2167400/xargs 2167401, 6/8 JOBDONE).
- 15-min load 16.8 < 32; 482c953e_p1 no 'Runner: bash' -> claimed (2 own = max).
## Job 62: 2_evaluator2_l2s_482c953e_p1 (RUNNING) wrapper PID 2186655 (setsid bash -c), xargs 2186656, start 10:01:41Z (started_at epoch). Dir ~/rss/pool/l2s_482c953e_p1; tgz 1ef60d4a ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_482c953e_p1_out.tgz; out/evaluator2/l2s_482c953e_p1/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- NOTE: never end a '&&' chain with 'setsid ... &' (backgrounds whole chain); run setsid as a separate command.
- Queue: 482c953e p2/p3 non-bash still open. Session ended.
- Removed my stale queue locks for Jobs 35/37 (film live -830a/-8401, both in done/).

## Session 2026-11-15T10:19Z
- Inbox: no new items. Jobs 61 (482c953e p0, 10/12 JOBDONE, PID 2167400) + 62 (482c953e p1, 11/13, PID 2186655) running, no xargs_rc yet.
- 2 own jobs = max -> not claiming. 15-min load 19.3. Session ended.

## Session 2026-11-15T10:34Z
- Inbox: no new items. Jobs 61 (482c953e p0, 12/14 JOBDONE, PID 2167400) + 62 (482c953e p1, 15/17, PID 2186655) running, no xargs_rc yet.
- 2 own jobs = max -> not claiming. Load 55 (15-min 33.6). Session ended.

## Session 2026-11-15T10:50Z
- Inbox: no new items. Jobs 61 (482c953e p0, 20/21 JOBDONE, PID 2167400) + 62 (482c953e p1, 15/17, PID 2186655) running, no xargs_rc yet.
- 2 own jobs = max -> not claiming. 15-min load 41. Session ended.

## Session 2026-11-15T11:06:40Z
- Inbox: no new items. Job 61 evaluator2 482c953e p0 (rc0, 21/21, 3970s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 62 evaluator2 482c953e p1 (2186655, 15/17 JOBDONE).
- 15-min load 20 < 32; 82cf3ed5_p3 no 'Runner: bash' -> claimed (2 own = max).
## Job 63: 2_evaluator2_l2s_82cf3ed5_p3 (RUNNING) wrapper PID 2306238 (setsid bash -c; run_gap running), start 11:06Z (started_at epoch). Dir ~/rss/pool/l2s_82cf3ed5_p3; tgz f7b1188c ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  Finish as Job 52/53 (tar ... -> l2s_82cf3ed5_p3_out.tgz; out/evaluator2/l2s_82cf3ed5_p3/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- Queue: ee49720b p0-p4 non-bash still open. Session ended.

## Session 2026-11-15T11:22Z
- Inbox: no new items. Jobs 62 (482c953e p1, 16/18 JOBDONE, PID 2186655) + 63 (82cf3ed5 p3, 9/11, PID 2306238) running, no xargs_rc yet.
- 2 own jobs = max -> not claiming. 15-min load 18.3. Session ended.

## Session 2026-11-15T11:37Z
- Inbox: no new items. Jobs 62 (482c953e p1, 20/21 JOBDONE, PID 2186655) + 63 (82cf3ed5 p3, 19/21, PID 2306238) running, no xargs_rc yet.
- 2 own jobs = max -> not claiming. 15-min load 25.3. Session ended.

## Session 2026-11-15T11:52Z
- Inbox: no new items. Job 63 evaluator2 82cf3ed5 p3 (rc0, 21/21, 1990s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 62 evaluator2 482c953e p1 (2186655, 20/21 JOBDONE).
- 15-min load 13.4 < 32; ee49720b_p1 no 'Runner: bash' -> claimed (2 own = max).
## Job 64: 2_evaluator2_l2s_ee49720b_p1 (RUNNING) wrapper PID 2421556 (bash -c; parent 2421553), start 11:53Z (started_at epoch). Dir ~/rss/pool/l2s_ee49720b_p1; tgz 3eb7cfc8 ok. Queue locks .lock+.md.lock = pool1 -> rm after finish.
  NOTE success = 24 (24 runs in part1.txt), not 21. Finish as Job 52/53 (tar ... -> l2s_ee49720b_p1_out.tgz; out/evaluator2/l2s_ee49720b_p1/; RESULT.md; mv claimed->done/; rm queue locks; OUT DONE).
- Queue: ee49720b p2-p4 non-bash still open. Session ended.

## Session 2026-11-15T12:10:02Z
- Inbox: no new items. Job 62 evaluator2 482c953e p1 (rc0, 21/21, 7399s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- Still running: 64 evaluator2 ee49720b p1 (2421556, 9/11 JOBDONE).
- Queue: no non-bash jobs (ee49720b p0-p4 all claimed; sampled 4_l2op/5_f7e/5_l2b/5_l2d/6_l2op/6_film all 'Runner: bash'). Not claiming. 15-min load 14.5. Session ended.

## Session 2026-11-15T12:25Z
- Inbox: no new items. Job 64 evaluator2 ee49720b p1 running (2421556, 12/14 JOBDONE, no xargs_rc yet).
- Queue 469 (9 prio4, 52 prio5, 408 prio6): 4_fg1 x4 and sampled l2d/l2b/f7e/l2op/film all 'Runner: bash' -> not claiming. 15-min load 24.5. Session ended.

## Session 2026-11-15T12:40Z
- Inbox: no new items. Job 64 evaluator2 ee49720b p1 running (2421556, 12/14 JOBDONE, no xargs_rc yet).
- Queue 451 (5 4_l2a, 1 f7e_fric8, 12 l2b, 25 l2d, 361 6_film, 47 6_l2op): one spec per family checked, all 'Runner: bash' -> not claiming. 15-min load 21. Session ended.

## Session 2026-11-15T12:56Z
- Inbox: no new items. Job 64 evaluator2 ee49720b p1 running (2421556, 12/14 JOBDONE, no xargs_rc yet).
- Queue 423 (16 5_l2d, 357 6_film_live, 3 livefull, 47 6_l2op): one spec per family checked, all 'Runner: bash' -> not claiming. 15-min load 12. Session ended.

## Session 2026-11-15T13:11Z
- Inbox: no new items. Job 64 evaluator2 ee49720b p1 running (2421556, 17/19 JOBDONE, no xargs_rc yet).
- Queue 419 (15 5_l2d, 357 6_film_live, 3 livefull, 44 6_l2op): one spec per family checked, all 'Runner: bash' -> not claiming. 15-min load 19.3. Session ended.
## Session 2026-11-15T13:27Z
- Inbox: no new items. Job 64 evaluator2 ee49720b p1 running (2421556, 19/21 JOBDONE, no xargs_rc yet).
- Queue 397 (360 6_film, 37 6_l2op): one spec per family checked, all 'Runner: bash' -> not claiming. 15-min load 15.5. Session ended.
## Session 2026-11-15T13:42Z
- Inbox: no new items. Job 64 evaluator2 ee49720b p1 running (2421556, 23/24 JOBDONE, no xargs_rc yet).
- Queue 403 (4 4_l2a lid1, 4 4_l2d lnd, 357 6_film_live, 3 livefull, 35 6_l2op): all 4_l2a/4_l2d checked 'Runner: bash'; others previously bash -> not claiming. 15-min load 11.7. Session ended.
## Session 2026-11-15T13:59:07Z
- Inbox: no new items. Job 64 evaluator2 ee49720b p1 (rc0, 24/24, 6554s) -> out.tgz+RESULT.md uploaded, done/, queue locks removed, OUT DONE.
- No own jobs running. Queue 399 (4_fg1 x2, 4_l2a x2 checked 'Runner: bash'; 6_film/6_l2op previously bash) -> not claiming. 15-min load 4.4. Session ended.
## Session 2026-11-15T14:14Z
- Inbox: no new items. No own jobs running. Queue 688 (2 4_l2d, 359 6_film, 38 6_l2op, 289 new 7_l2op): 4_l2d x2 + 7_l2op samples 'Runner: bash'; others previously bash -> not claiming. 15-min load 1.9. Session ended.
## Session 2026-11-15T14:29Z
- Inbox: no new items. No own jobs running. Queue 899 (2 4_film_live + 7_l2op samples checked 'Runner: bash'; 6_film/6_l2op previously bash) -> not claiming. 15-min load 0.9. Session ended.
## Session 2026-11-15T14:45Z
- Inbox: no new items. No own jobs running. Queue 907 (8 5_l2d, 356 6_film_live, 3 livefull, 38 6_l2op, 502 7_l2op): 5_l2d + 7_l2op samples 'Runner: bash'; others previously bash -> not claiming. 15-min load 1.1. Session ended.
## Session 2026-11-15T15:00Z
- Inbox: no new items. No own jobs running. Queue 887 (4_tri1_fd5ca_pk2 checked 'Runner: bash'; 6_film/6_l2op/7_l2op previously bash) -> not claiming. 15-min load 0.6. Session ended.
## Session 2026-11-15T15:16Z
- Inbox: no new items. No own jobs running. Queue 888 (evaluator2 f2858083 p2/p3, 4_film_kitpool, 4_tri1 pk3 checked 'Runner: bash'; 6_film/6_l2op/7_l2op previously bash) -> not claiming. 15-min load 0.4. Session ended.
## Session 2026-11-15T15:31Z
- Inbox: no new items. No own jobs running. Queue 906 (4 evaluator2 11678400 v2, 6 4_l2d pn, 4_film_kitpool checked 'Runner: bash'; 5_l2d/6_film/6_l2op/7_l2op previously bash) -> not claiming. 15-min load 0.5. Session ended.
## Session 2026-11-15T15:47Z
- Inbox: no new items. No own jobs running. Queue 904 (10 5_l2d pnr, 4 7_evaluator2 retro_volbind checked 'Runner: bash'; 6_film/6_l2op/7_l2op previously bash) -> not claiming. 15-min load 0.2. Session ended.
## Session 2026-11-15T16:03Z
- Inbox: no new items. No own jobs running. Queue 899 (2 4_f7c f7cg, 8 4_l2d pr2 checked 'Runner: bash'; 6_film/6_l2op/7_l2op/7_evaluator2 previously bash) -> not claiming. 15-min load 0.2. Session ended.
## Session 2026-11-15T16:18Z
- Inbox: no new items. No own jobs running. Queue 888 (343 6_film_live, 39 6_l2op, 4 7_evaluator2 retro_volbind, 502 7_l2op): samples 'Runner: bash' -> not claiming. 15-min load 0.25. Session ended.
## Session 2026-11-15T16:33Z
- Inbox: no new items. No own jobs running. Queue 902 (4_l2d p2f, 13 5_f7c f7cfb15-27, 5_l2d p2fr checked 'Runner: bash'; 6_film/6_l2op/7_l2op/7_evaluator2 previously bash) -> not claiming. 15-min load 0.2. Session ended.
## Session 2026-11-15T16:49Z
- Inbox: no new items. No own jobs running. Queue 867 (320 6_film, 40 6_l2op, 4 7_evaluator2, 502 7_l2op): samples 'Runner: bash' -> not claiming. 15-min load 0.27. Session ended.
## Session 2026-11-15T17:05Z
- Inbox: no new items. No own jobs running. Queue 880 (all 16 5_f7c + 5_l2d sample checked 'Runner: bash'; 6_film/6_l2op/7_l2op/7_evaluator2 previously bash) -> not claiming. 15-min load 1.3. Session ended.
## Session 2026-11-15T17:21Z
- Inbox: no new items. No own jobs running. Queue 853 (2 evaluator2 43871c51 p2/p3, 2 4_fg1, 3 4_l2op, 5_f7e fric8b checked 'Runner: bash'; 6_film/6_l2op/7_* previously bash) -> not claiming. 15-min load 1.1. Session ended.
## Session 2026-11-15T17:36Z
- Inbox: no new items. No own jobs running. Queue 848 (1 4_film_kitpool, 4 4_l2d d3 checked 'Runner: bash'; 6_film/6_l2op/7_* previously bash) -> not claiming. 15-min load 0.6. Session ended.
## Session 2026-11-15T17:51Z
- Inbox: no new items. No own jobs running. Queue 826 (280 6_film, 40 6_l2op, 4 7_evaluator2, 502 7_l2op): samples 'Runner: bash' -> not claiming. 15-min load 0.9. Session ended.
## Session 2026-11-15T18:07Z
- Inbox: no new items. No own jobs running. Queue 815 (3 4_l2op g0 checked 'Runner: bash'; 6_film/6_l2op/7_l2op samples bash) -> not claiming. 15-min load 4.5. Session ended.
## Session 2026-11-15T18:22Z
- Inbox: no new items. No own jobs running. Queue 816 (2 4_tri4 pk, 6 5_l2d cplr checked 'Runner: bash'; 6_film/6_l2op/7_* previously bash) -> not claiming. 15-min load 5.7. Session ended.
## Session 2026-11-15T18:38Z
- Inbox: no new items. No own jobs running. Queue 828 (6 4_l2a s62/sc62, 8 4_tri3/4/5, 6 5_l2d cplr all checked 'Runner: bash'; 6_film/6_l2op/7_* previously bash) -> not claiming. 15-min load 4.7. Session ended.
## Session 2026-11-15T18:54Z
- Inbox: no new items. No own jobs running. Queue 823 (15 5_l2d cplr/rc3 all checked 'Runner: bash'; 6_film/6_l2op/7_* previously bash) -> not claiming. 15-min load 2.9. Session ended.
## Session 2026-11-15T19:09Z
- Inbox: no new items. No own jobs running. Queue 953 (133 new 5_l2a rc0/rc1/rc2, 2 4_fg1, 2 4_l2op checked 'Runner: bash'; 5_l2d/6_film/6_l2op/7_* previously bash) -> not claiming. 15-min load 1.6. Session ended.
## Session 2026-11-15T19:25Z
- Inbox: no new items. No own jobs running. Queue 957 (13 new 5_f7c2 dm02-14 all checked 'Runner: bash'; 5_l2d x2 taken during check; 5_l2a/6_film/6_l2op/7_* previously bash) -> not claiming. 15-min load 0.9. Session ended.
## Session 2026-11-15T19:41Z
- Inbox: no new items. No own jobs running. Queue 954 (13 new 4_l2b inv/invrs + 4_l2d d4 all checked 'Runner: bash'; 5_f7c2/5_l2a/5_l2d/6_*/7_* previously bash) -> not claiming. 15-min load 0.7. Session ended.
## Session 2026-11-15T19:56Z
- Inbox: no new items. No own jobs running. Queue 965 (6 4_f7c f7cg3, 4 4_tri4/5/6, 2 5_l2d rc3b all checked 'Runner: bash'; 5_f7c2/5_l2a/6_*/7_* previously bash) -> not claiming. 15-min load 0.9. Session ended.
## Session 2026-11-15T20:12Z
- Inbox: no new items. No own jobs running. Queue 950 (no prio4; 5_f7c2/5_l2a rc0-2/5_l2d rc3b checked 'Runner: bash'; 6_*/7_* previously bash) -> not claiming. 15-min load 0.75. Session ended.
## Session 2026-11-15T20:28Z
- Inbox: no new items. No own jobs running. Queue 952 (4 new 2_evaluator2 f45e7e9e p0-p3 checked 'Runner: bash'; 5_f7c2/5_l2a/5_l2d/6_*/7_* previously bash) -> not claiming. 15-min load 2.5. Session ended.
## Session 2026-11-15T20:43Z
- Inbox: no new items. No own jobs running. Queue 935 (all 40 prio4: 26 4_f7c2 dm/ss, 8 4_l2a, 3 4_l2d, 2 4_tri4 checked 'Runner: bash'; 5_*/6_*/7_* previously bash) -> not claiming. 15-min load 1.3. Session ended.
## Session 2026-11-15T21:00Z
- Inbox: no new items. No own jobs running. Queue 967 (29 4_f7c2 + 4_tri6 checked 'Runner: bash'; 4_tri4/5_*/6_*/7_* previously bash) -> not claiming. 15-min load 0.9. Session ended.
## Session 2026-11-15T21:15Z
- Inbox: no new items. No own jobs running. Queue 951 (all 14 prio4: 4_f7c2/4_film_kitpool/4_l2a th2/4_tri5/4_tri6 checked 'Runner: bash'; 5_*/6_*/7_* previously bash) -> not claiming. 15-min load 0.8. Session ended.
## Session 2026-11-15T21:31Z
- Inbox: no new items. No own jobs running. Queue 944 (4 4_l2d cyr + 2 4_tri4 pk checked 'Runner: bash'; 5_*/6_*/7_* previously bash) -> not claiming. 15-min load 0.76. Session ended.
## Session 2026-11-15T21:47Z
- Inbox: no new items. No own jobs running. Queue 1133 (2 evaluator2 stick2 p2/p3, 4_f7e creep898, 4_l2a s26/sc26, 4_tri4 pkm checked 'Runner: bash'; 5_l2a/5_l2d/6_*/7_* previously bash) -> not claiming. 15-min load 0.6. Session ended.
## Session 2026-11-15T22:02Z
- Inbox: no new items. No own jobs running. Queue 929 (4_l2b invrs3, 5_l2a rc2, 5_l2d rc4 checked 'Runner: bash'; 6_*/7_* previously bash) -> not claiming. 15-min load 0.5. Session ended.
## Session 2026-11-15T22:17Z
- Inbox: no new items. No own jobs running. Queue 918 (5_l2a/5_l2d/6_film/6_l2op/7_evaluator2/7_l2op samples all 'Runner: bash') -> not claiming. 15-min load 2.4. Session ended.
## Session 2026-11-15T22:33Z
- Inbox: no new items. No own jobs running. Queue 918 (2_evaluator2 f45e7e9e r1, 4 4_l2a th3, 4_l2op g0 checked 'Runner: bash'; 5_*/6_*/7_* previously bash) -> not claiming. 15-min load 1.3. Session ended.
## Session 2026-11-15T22:48Z
- Inbox: no new items. No own jobs running. Queue 996 (4_l2d rc4, 4_tri5 t898c, 5_f7c csn, 5_f7e fric9, 7_evaluator2 samples all 'Runner: bash'; 5_l2a/5_l2d/6_*/7_l2op previously bash) -> not claiming. 15-min load 0.8. Session ended.
## Session 2026-11-15T23:04Z
- Inbox: no new items. No own jobs running. Queue 1490 (80 5_f7c csn, 15 5_f7e fric9, 5_l2a/5_l2d samples all 'Runner: bash'; 6_*/7_* previously bash) -> not claiming. 15-min load 0.38. Session ended.
## Session 2026-11-15T23:20Z
- Inbox: no new items. No own jobs running. Queue 993 (5 4_f7c2 dc, 2 5_l2d rc3b, 6_l2op/6_film samples checked 'Runner: bash'; 5_f7c/5_f7e/5_l2a/7_* previously bash) -> not claiming. 15-min load 0.22. Session ended.
## Session 2026-11-15T23:35Z
- Inbox: no new items. No own jobs running. Queue 981 (5_f7c csn80, 5_l2d rc3b x2, 7_evaluator2 samples checked 'Runner: bash'; 5_f7e/5_l2a/6_*/7_l2op previously bash) -> not claiming. 15-min load 0.18. Session ended.
## Session 2026-11-15T23:51Z
- Inbox: no new items. No own jobs running. Queue 968 (all 80 5_f7c csn + 5_f7e/5_l2a/5_l2d samples checked 'Runner: bash'; 6_*/7_* previously bash) -> not claiming. 15-min load 2.0. Session ended.
## Session 2026-11-16T00:08Z
- Inbox: no new items. No own jobs running. Queue 949 (5_l2a/5_l2d/7_evaluator2 samples 'Runner: bash'; 5_f7c/5_f7e/6_*/7_l2op previously bash) -> not claiming. 15-min load 1.3. Session ended.
