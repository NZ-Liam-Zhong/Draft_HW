# pool3 STATE
- 2026-11-14T19:21:55Z session 1: read POOL.md (Running section). Queue empty (only .keep), claimed/ empty. No jobs claimed, no PIDs running.
- Inbox: empty, nothing handled.
- VM: 32 cores, load ~23 at check (limit 38.4; parallel jobs <= 8).
- Next: on restart, list queue/, claim lowest prio/oldest via cp -n lock + verify name, then mv queue->claimed; work in ~/rss/pool/<jobid>/.
- 2026-11-14T19:37:40Z session 2: inbox empty. Claimed 4_film_fr019fd5ca_c90c (lock=pool3). Input md5 7c3da93f OK, hook 57c3b7a5 OK, bundled usd_export c90c8a24, shared c3dacc18.
  RUNNING PID 3403880 (bash wrapper) in ~/rss/pool/fr019fd5ca_c90c; writes ../rc.txt and ../end.ts on exit; start ../start.ts.
  Finish: tar logs, RESULT.md, upload to jobpool/out/film/fr019fd5ca_c90c/, mv claimed/4_film_fr019fd5ca_c90c.md -> done/.
- 2026-11-14T19:39:35Z crease_pool_a lock=pool2, crease_pool_b lock=pool1 (not mine, untouched). Queue empty. Job PID 3403880 running (Isaac started, logs/<sid>/ present).
  Next session: if ~/rss/pool/fr019fd5ca_c90c/rc.txt exists -> finalize (RESULT.md: rc, runtime end.ts-start.ts, host, shared usd_export c3dacc18 / bundled c90c8a24, input 7c3da93f, hook 57c3b7a5; upload run.out + logs tar; mv claimed->done; OUT.md DONE). Else check PID alive, check queue, end.
- 2026-11-14T19:55:48Z session 3: inbox empty. Film job fr019fd5ca_c90c still RUNNING (PID 3403880, ~17 min; run.out still 0 bytes, no rc.txt yet).
  Claimed 4_film_volbind_pool_a (lock=pool3, mv queue->claimed done). Input 7c3da93f OK, shared usd_export c3dacc18 OK, isaac_check a81883ce OK, bundled c90c8a24.
  RUNNING fleet PID 3422370 in ~/rss/pool/volbind_pool_a/film_reexport (fleet.log, summary.jsonl); start ../start.ts. Do NOT kill (in-flight scenes).
  Done when PID exits and summary.jsonl ends fleet_done/fleet_stopped. Finish: RESULT.md (rc, runtime, host, md5s) + summary.jsonl + logs/volbind_*.line -> jobpool/out/film/volbind_pool_a/; mv claimed->done.
  NOT claimed 5_f7e_fric_b: setup requires ~/rss/fixes/f7e_pool_fric_b, my brief forbids touching ~/rss/fixes/*. Reported BLOCKED in OUT.md; left in queue.
- 2026-11-14T20:11:03Z session 4: inbox empty. Both jobs still RUNNING: film PID 3403880 (~33 min, run.out 0 bytes, no rc.txt), volbind fleet PID 3422370 (~16 min, summary.jsonl 2/13 scenes ACCEPTED so far).
  Queue: only 5_f7e_fric_b (BLOCKED, already reported; not re-reported). Nothing claimed. Next session: same finalize checks as above.
- 2026-11-14T20:26:41Z session 5: inbox empty. film PID 3403880 RUNNING (~49 min, L1 base/patched logs being written, no rc.txt). volbind fleet PID 3422370 RUNNING (~31 min, summary.jsonl 3/13 ACCEPTED).
  Queue now 14x 5_f7e_fric_* — all require ~/rss/fixes/ setup -> BLOCKED, reported once in OUT.md (don't re-report). Nothing new claimed. Next session: same finalize checks.
- 2026-11-14T20:42:30Z session 6: inbox empty. film PID 3403880 RUNNING (~64 min, no rc.txt). volbind fleet PID 3422370 RUNNING (~47 min, 3/13 ACCEPTED).
  Claimed 3_l2op_l2_caryx__EM1-0310_g1_1405ed (lock=pool3, mv queue->claimed). l2job.sh md5 c1d1bdd6. RUNNING PID 3520341 (setsid) in ~/rss/pool/l2/, log l2_caryx__EM1-0310_g1_1405ed.run.out, start .start.ts.
  Script uploads its own outputs to out/l2op/l2_caryx__EM1-0310_g1_1405ed/. Finish: when PID gone, check RESULT.md first line there; mv claimed->done (prefix FAILED_ if FAILED).
  Queue: 5x 4_f7e_band_* + 14x 5_f7e_fric_* — both run under ~/rss/fixes/ -> BLOCKED (band reported this session; fric already reported).
- 2026-11-14T21:00Z session 7: inbox empty. All 3 jobs RUNNING: film PID 3403880 (~80 min, no rc.txt), volbind fleet PID 3422370 (~63 min, 4/13 ACCEPTED), l2 caryx PID 3520341 (~16 min).
  Tried claiming 2x 3_l2op_egoinfinity: pool1 had already claimed+moved them (pool1 uses lock name claimed/<job-without-.md>.lock). I removed my stray .md.lock files (mine only). 5_f7d_l1dev3_a/b also already claimed by others.
  CLAIM NOTE: before claiming, check BOTH claimed/<job>.lock and claimed/<job>.md.lock, and verify the queue file still exists before writing a lock.
  Queue left: 4_f7e_band_* + 5_f7e_fric_* (BLOCKED, ~/rss/fixes/, already reported). Next session: same finalize checks for the 3 jobs.
- 2026-11-14T21:15Z session 8: inbox empty. film PID 3403880 (~97 min), volbind fleet PID 3422370 (~79 min, 4/13 ACCEPTED), l2 caryx PID 3520341 (~32 min) all RUNNING.
  Queue now has 4x 4_film_volbind_*_9f070a + ~80x 5_film_crease_*_9f070a (template film_reexport.md, runs in ~/rss/pool/film/<J>, OK to claim) + blocked f7e band/fric.
  Claimed 4_film_volbind_05514d1583185e1714642c80_9f070a (lock=pool3). filmjob.sh md5 b6abefc8. RUNNING PID 3622222 (setsid) cwd ~/rss/pool/film, log volbind_05514d1583185e1714642c80_9f070a.run.out, start .start.ts.
  Script uploads its own RESULT.md to out/film/<J>/. Finish: PID gone -> check RESULT.md first line; mv claimed/<job>.md -> done/ (FAILED_ prefix if FAILED; SKIPPED = success).
  GPU: single L4 23GB, ~9.4GB used before launch; each film job needs >=6GB free -> check nvidia-smi before claiming more film jobs (max ~1 more).
- 2026-11-14T21:33:16Z session 9: inbox empty. FINISHED: film fr019fd5ca_c90c (rc=0, 6539 s, accepted, uploaded RESULT/run.out/logs tgz, mv->done); l2 caryx EM1-0310_g1 (RESULT DONE, mv->done); volbind_0551..._9f070a (RESULT DONE, export failed/unresolved, mv->done).
  volbind_pool_a fleet PID 3422370 still RUNNING (~95 min, 4/13 ACCEPTED). Same finalize as before.
  Claimed + RUNNING (cwd ~/rss/pool/l2, l2job.sh c1d1bdd6, self-uploading): 3_l2op_l2_egoinfinity__Video_0def6b123f6c_g5_d4e9fc PID 3722090; 3_l2op_l2_egoinfinity__Video_1ddaa6de304d_g2_d4e9fc PID 3726347. Finish: RESULT.md first line in out/l2op/<J>/; mv claimed->done (FAILED_ if FAILED).
  Claimed + RUNNING 5_film_crease_d79c4c63a6a3f2f330bca223_9f070a PID 3733648 (cwd ~/rss/pool/film, filmjob.sh now md5 c208084c, log <J>.run.out). Finish: RESULT.md in out/film/<J>/; mv claimed->done.
  NOTE: with setsid, $! is the wrapper; real PID = pgrep -f. GPU 4.3GB used at launch before Isaac ramp; check nvidia-smi before claiming more film jobs.
- 2026-11-14T21:50:11Z session 10: inbox empty. FINISHED+mv->done: volbind_pool_a (fleet_stopped via crease_pool STOP 21:19Z; 6 scenes here 4 ACCEPTED/2 FAIL; RESULT+summary+logs uploaded), l2 0def6b g5 (DONE), crease_d79c (SKIPPED=already done).
  STILL RUNNING: l2 egoinfinity 1ddaa6 g2 PID 3726347 (finish: out/l2op/<J>/RESULT.md first line; mv claimed->done).
  Claimed + RUNNING 4_tri1_rodplug2_cmp00 (input md5 fb4705f7 OK) PID 3778332 (run_cmp.sh, setsid) in ~/rss/pool/rodplug2_cmp00, start .start.ts. Up to 4 Isaac slots.
  Finish: run_cmp.out ends CMPDONE -> RESULT.md (rc, runtime, host, input md5, last 5 lines run_cmp.out) + run_cmp.out -> out/tri1/rodplug2_cmp00/; mv claimed/4_tri1_rodplug2_cmp00.md -> done/.
  crease_pool STOP is for the old fleet only; per-scene 5_film_crease_* jobs are claimable. Queue: tri1 cmp01-05, 111 crease, blocked f7e band/fric.
- 2026-11-14T22:07:02Z session 11: inbox empty. FINISHED: 4_tri1_rodplug2_cmp00 (CMPDONE, 12/12 PASS, 67 s; RESULT.md+run_cmp.out uploaded; mv->done).
  STILL RUNNING: l2 egoinfinity 1ddaa6 g2 PID 3726347 (~35 min; finish: out/l2op/<J>/RESULT.md first line; mv claimed->done).
  Claimed + RUNNING (setsid, real PIDs): 4_tri1_rodplug2_cmp02 PID 3826951 (input 68e64825 OK) and 4_tri1_rodplug2_cmp03 PID 3834653 (input 4cc0dc31 OK), in ~/rss/pool/rodplug2_cmp0{2,3}, start .start.ts.
  Finish each: run_cmp.out ends CMPDONE -> RESULT.md (rc, runtime, host, input md5, PASS/FAIL count, last 5 lines) + run_cmp.out -> out/tri1/rodplug2_cmp0N/; mv claimed/<job>.md -> done/.
  Queue left: tri1 cmp04/05, 4 crease seg_*_1aa097, 7x 6_l2op_*_1405ed, blocked f7e band/fric. Load ~10/32 at claim.
- 2026-11-14T22:23:58Z session 12: inbox empty. FINISHED: tri1 cmp02 (10/10 PASS, ~68 s) and cmp03 (10/12 PASS; eval_1__0e4b68eb base+dev FAIL mechanism_state=unplugged). RESULT.md+out.tgz+run_cmp.out+summary.txt uploaded; both mv->done.
  STILL RUNNING: l2 egoinfinity 1ddaa6 g2 PID 3726347 (~50 min; finish: out/l2op/<J>/RESULT.md first line; mv claimed->done).
  Claimed + RUNNING (self-uploading; finish = RESULT.md first line in out/, then mv claimed->done, FAILED_ prefix if FAILED):
   6_l2op_l2_caryx__EM1-0713_all_1405ed PID 3883782 (dir ~/rss/pool/l2_caryx__EM1-0713_all_1405ed, l2job.sh 3741853a)
   6_l2op_l2_caryx__EM1-0721_all_1405ed PID 3884138 (dir ~/rss/pool/l2_caryx__EM1-0721_all_1405ed)
   5_film_crease_2a27ec3f194_seg_2__t0155_1aa097 PID 3894204 (dir ~/rss/pool/crease_2a27ec3f194_seg_2__t0155_1aa097, filmjob 2d300bfd; out/film/<S>/)
  Claim helper: /tmp/pool3_claim.sh <job.md> (checks both lock names, cp -n, verify, mv). 4 Isaac slots in use now.
- 2026-11-14T22:40:19Z session 13: inbox empty. FINISHED: crease_2a27ec3f194_seg_2 FAILED (shared usd_export now cb476c1d != toolkit c3dacc18, not run) -> done/FAILED_, BLOCKED reported. Don't claim film jobs until exporter/toolkit md5s match again.
  STILL RUNNING (finish = out/l2op/<J>/RESULT.md first line; mv claimed->done, FAILED_ if FAILED): l2 1ddaa6 g2 d4e9fc PID 3726347 (~67 min); caryx EM1-0713_all PID 3883782; caryx EM1-0721_all PID 3884138.
  Claimed + RUNNING 3_l2op_l2_egoinfinity__GX011217_c9e32b10c848_g0_177d81 PID 3950912 (dir ~/rss/pool/l2_egoinfinity__GX011217_c9e32b10c848_g0_177d81, l2job.sh f73c1d4e, run.out). 4 Isaac slots in use.
  Queue left: 6x 3_l2op_*_177d81, 4x 6_l2op_*_1af135 (claimable when a slot frees).
- 2026-11-14T22:57Z session 14: inbox empty. FINISHED+mv->done: l2 1ddaa6 g2 d4e9fc (DONE, 4959 s), l2 GX011217 g0 177d81 (DONE, 700 s).
  STILL RUNNING (finish = out/l2op/<J>/RESULT.md first line; mv claimed->done, FAILED_ if FAILED): caryx EM1-0713_all PID 3883782; caryx EM1-0721_all PID 3884138.
  Claimed + RUNNING 3_tri1_gateU2_cmp04 PID 4007598 (dir ~/rss/pool/gateU2_cmp04, input c476a71a OK, log run_gU.out, start .start.ts; up to 3 Isaac slots, ~1-2 h).
   Self-uploads RESULT.md/summary.txt/out.tgz to out/tri1/gateU2_cmp04/. Finish: RESULT.md first line; mv claimed/3_tri1_gateU2_cmp04.md -> done/ (FAILED_ if FAILED).
  cmp02/cmp03 taken by others. Queue: gateU2_cmp05, 5 film selfcoll + 2 crease _4678af (check exporter md5 first), many 6_l2op_*_340c8a/1af135, 4x 7_evaluator2. ~5 Isaac slots in use: claim more only after caryx jobs finish.
- 2026-11-14T23:13:10Z session 15: inbox empty. FINISHED: 3_tri1_gateU2_cmp04 (DONE, 79 s, 12 scenes 0 errors; self-uploaded) -> mv done.
  STILL RUNNING (finish = out/l2op/<J>/RESULT.md first line; mv claimed->done, FAILED_ if FAILED): caryx EM1-0713_all PID 3883782; caryx EM1-0721_all PID 3884138.
  Claimed + RUNNING 5_evaluator2_l2s_1c1af7d5_p0 wrapper PID 4074973 (dir ~/rss/pool/l2s_1c1af7d5_p0, tgz md5 348c63f5 OK, xargs -P2, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_1c1af7d5_p0_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, tgz md5, count jobs/*/*/run.out ending JOBDONE, success=21) to out/evaluator2/l2s_1c1af7d5_p0/; mv claimed->done.
  Claimed + RUNNING 5_l2b_l2b_base_2b914c_g0_340c8a PID 4074977 (dir ~/rss/pool/l2b_base_2b914c_g0_340c8a, l2bjob.sh eba114ac, run.out). Self-uploads to out/l2b/<J>/; finish: RESULT.md first line; mv claimed->done (FAILED_ if FAILED).
  ~5 Isaac slots in use. Queue: many 5_l2b/5_l2c/5_evaluator2 (claimable, templates fine), f7e fric4 (BLOCKED, ~/rss/fixes). Claim more when caryx finish.
- 2026-11-14T23:28:23Z session 16: inbox empty. All 4 jobs RUNNING: caryx EM1-0713_all PID 3883782, caryx EM1-0721_all PID 3884138 (~65 min); evaluator2 l2s_1c1af7d5_p0 wrapper PID 4074973, l2b base_2b914c_g0 PID 4074977 (~15 min). Finish steps as in session 12/15 entries.
  Load 43.2/32 cores (> 38.4 limit) -> claimed nothing. Next session: finalize finished jobs; claim only if load < ~30.
- 2026-11-14T23:44:45Z session 17: inbox empty. FINISHED+mv->done: caryx EM1-0721_all (DONE, 4457 s), l2b base_2b914c_g0 (DONE, 1475 s).
  STILL RUNNING: caryx EM1-0713_all PID 3883782 (finish: out/l2op/<J>/RESULT.md first line; mv claimed->done); evaluator2 l2s_1c1af7d5_p0 wrapper PID 4074973 (finish per session 15 entry).
  Claimed + RUNNING (setsid, timeout 150m, tsjob.sh 4589e1ef, self-uploading to out/f7c/<id>/): 4_f7c_f7cts01 PID 17232 (~/rss/pool/f7cts01), 4_f7c_f7cts02 PID 17787 (~/rss/pool/f7cts02); log run.out, start .start.ts.
   Finish: RESULT.md first line '# f7ctsNN DONE|FAILED'; mv claimed/4_f7c_f7ctsNN.md -> done/ (FAILED_ if FAILED).
  Load 15/32 at claim. Queue: 22 more f7c, 4_film_live_a0472f (check exporter md5 before film), l2d, l2b/l2c/l2a/l2op, evaluator2.
- 2026-11-15T00:01:37Z session 18: inbox empty. FINISHED+mv->done: caryx EM1-0713_all (DONE, 4972 s), f7cts01 (DONE), f7cts02 (DONE).
  STILL RUNNING: evaluator2 l2s_1c1af7d5_p0 wrapper PID 4074973 (finish per session 15 entry).
  Claimed + RUNNING:
   5_evaluator2_l2s_1c1af7d5_p2 wrapper PID 128378 (dir ~/rss/pool/l2s_1c1af7d5_p2, tgz 348c63f5 OK, part2.txt, writes rc.txt/end.ts). Finish same as p0 but name p2 (tgz l2s_1c1af7d5_p2_out.tgz -> out/evaluator2/l2s_1c1af7d5_p2/).
   5_l2c_l2c_bagdiag_3a7b1e_g0_5e7c00 PID 129259 (timeout 90m; dir ~/rss/pool/<J>, l2cjob.sh dfda9f8f, run.out); 5_l2c_l2c_bagdiag_c39f94_g2_5e7c00 PID 129824.
   l2c self-upload to out/l2c/<J>/; finish: RESULT.md first line; mv claimed->done (FAILED_ if FAILED).
  ~6 Isaac slots in use; load 19 at claim. Queue: 5_evaluator2 (p3, 98f622bb p0-3), 5_l2c (9 more), 485 5_film (check exporter md5 first), 6_l2a/l2op, f7e (BLOCKED).
- 2026-11-15T00:17:07Z session 19: inbox empty. FINISHED+mv->done: l2c bagdiag_3a7b1e_g0 (DONE, 810 s), l2c bagdiag_c39f94_g2 (DONE, 211 s) — both rc=0, result 'fail path' (no collision-free path).
  STILL RUNNING: evaluator2 l2s_1c1af7d5_p0 wrapper PID 4074973 (~64 min), l2s_1c1af7d5_p2 wrapper PID 128378 (~15 min); finish per session 15/18 entries.
  Load 54/32 (> 38.4) -> claimed nothing. Next session: finalize evaluators when rc.txt appears; claim only if load < ~30.
- 2026-11-15T00:32:16Z session 20: inbox 00:32Z coordinator handled: claim nothing until 15-min load < 32 (1.0x cores); max 4 own jobs; don't kill running jobs.
  STILL RUNNING: evaluator2 l2s_1c1af7d5_p0 wrapper PID 4074973 (~79 min), l2s_1c1af7d5_p2 wrapper PID 128378 (~31 min); no rc.txt yet. Finish per session 15/18 entries.
  Load 56/54/48.5 -> claimed nothing. Next: finalize evaluators when rc.txt appears; claim only if 15-min load < 32 and own jobs < 4.
- 2026-11-15T00:49Z session 21: inbox unchanged (00:32Z item already handled). FINISHED: evaluator2 l2s_1c1af7d5_p0 (rc=0, 5212 s, 21/21 JOBDONE; out tgz+RESULT uploaded; mv->done).
  STILL RUNNING: evaluator2 l2s_1c1af7d5_p2 wrapper PID 128378 (~46 min; finish per session 15/18 entries).
  Load 44/43/46.9 -> claimed nothing. Next: finalize p2 when rc.txt appears; claim only if 15-min load < 32 and own jobs < 4.
- 2026-11-15T01:06Z session 22: inbox unchanged (00:32Z item handled). Load 18.8/21.1/31.5 (15-min < 32) -> claimed 1 job.
  STILL RUNNING: evaluator2 l2s_1c1af7d5_p2 wrapper PID 128378 (~62 min, no rc.txt; finish per session 15/18 entries).
  Claimed + RUNNING 5_f7c_f7cfc07 PID 444321 (timeout 195m, fcjob.sh dcb6f5ed OK; script wipes ~/rss/pool/f7cfc07 and logs to job.log; start ts in ~/rss/pool/f7cfc07.start.ts).
   Self-uploads to out/f7c/f7cfc07/. Finish: RESULT.md first line '# f7cfc07 DONE|FAILED'; mv claimed/5_f7c_f7cfc07.md -> done/ (FAILED_ if FAILED).
  NOTE: never background a whole '&&' chain with &; run setup in foreground then (setsid nohup ... &).
  Own jobs: 2 (max 4). Queue: 4 evaluator2 98f622bb, 30 f7c fc, 2 f7d, 140 film, 58 l2op. Next: claim only if 15-min load < 32.
- 2026-11-15T01:25Z session 23: inbox unchanged (00:32Z handled). Load 17/19/24 -> claimed 2 (own jobs now 4 = max).
  STILL RUNNING: evaluator2 l2s_1c1af7d5_p2 wrapper PID 128378 (~80 min; finish per session 15/18); f7cfc07 PID 444321 (finish per session 22).
  Claimed + RUNNING 5_evaluator2_l2s_98f622bb_p2 wrapper PID 532299 (dir ~/rss/pool/l2s_98f622bb_p2, tgz 31c5734f OK, part2.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_98f622bb_p2_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, tgz md5, JOBDONE count /21) to out/evaluator2/l2s_98f622bb_p2/; mv claimed->done.
  Claimed + RUNNING 5_f7c_f7cfc32 timeout PID 537555 (job bash 537556) (timeout 105m, fcjob.sh dcb6f5ed OK, start ~/rss/pool/f7cfc32.start.ts, log f7cfc32/job.log). Self-uploads out/f7c/f7cfc32/; finish: RESULT.md first line; mv claimed->done (FAILED_ if FAILED).
  Note: queue 4_l2a_*.lock files are stray pool1 locks, not jobs. Next: claim only when own jobs < 4 and 15-min load < 32.
- 2026-11-15T01:36:47Z session 24: inbox unchanged (00:32Z handled). All 4 own jobs RUNNING (max): evaluator2 l2s_1c1af7d5_p2 PID 128378 (~95 min), f7cfc07 PID 444321 (~32 min), evaluator2 l2s_98f622bb_p2 PID 532299 (~16 min), f7cfc32 PID 537555 (~15 min). No rc.txt yet.
  Load 44/38/31 -> claimed nothing. Finish steps per sessions 15/18/22/23. Next: finalize when done; claim only if own jobs < 4 and 15-min load < 32.
- 2026-11-15T01:52:18Z session 25: inbox unchanged (00:32Z handled). FINISHED: f7cfc32 (RESULT DONE, mv->done).
  STILL RUNNING: evaluator2 l2s_1c1af7d5_p2 PID 128378 (~110 min), f7cfc07 PID 444321 (~48 min), evaluator2 l2s_98f622bb_p2 PID 532299 (~31 min). No rc.txt yet. Finish per sessions 15/18/22/23.
  Load 31/37/36.8 (15-min > 32) -> claimed nothing. Next: finalize when done; claim only if own jobs < 4 and 15-min load < 32.
- 2026-11-15T02:07:27Z session 26: inbox unchanged (00:32Z handled). STILL RUNNING: evaluator2 l2s_1c1af7d5_p2 PID 128378 (~126 min), f7cfc07 PID 444321 (~63 min, no RESULT yet), evaluator2 l2s_98f622bb_p2 PID 532299 (~47 min). No rc.txt yet. Finish per sessions 15/18/22/23.
  Load 28.7/28.9/32.4 (15-min > 32) -> claimed nothing. Next: finalize when done; claim only if own jobs < 4 and 15-min load < 32.
- 2026-11-15T02:23:16Z session 27: inbox unchanged (00:32Z handled). FINISHED: evaluator2 l2s_1c1af7d5_p2 (rc=0, 7885 s, 21/21 JOBDONE, out tgz 7bdf8c08 uploaded; mv->done).
  STILL RUNNING: f7cfc07 PID 444321 (~78 min), evaluator2 l2s_98f622bb_p2 PID 532299 (~62 min). Finish per sessions 22/23.
  Load 23/29.6/32.0 (15-min not < 32) -> claimed nothing. Own jobs 2. Next: finalize when done; claim only if own jobs < 4 and 15-min load < 32.
- 2026-11-15T02:39:43Z session 28: inbox unchanged (00:32Z handled). FINISHED: f7cfc07 (RESULT DONE; job file already in done/).
  STILL RUNNING: evaluator2 l2s_98f622bb_p2 wrapper PID 532299 (~78 min; finish per session 23).
  Load 13.7/20.9/25.1 -> claimed 2 (own jobs now 3):
   4_l2a_l2a_bag1_722ffb_g9_3d7456 timeout PID 923222 (150m; dir ~/rss/pool/l2a_bag1_722ffb_g9_3d7456, l2a_job.sh 04affc94, run.out, .start.ts). Self-uploads out/l2a/<N>/.
   6_l2op_l2_caryx__EM1-0310_all_340c8a timeout PID 928980 (390m; dir ~/rss/pool/l2_caryx__EM1-0310_all_340c8a, l2job.sh f73c1d4e, run.out). Self-uploads out/l2op/<N>/.
   Finish both: RESULT.md first line; mv claimed/<job>.md -> done/ (FAILED_ if FAILED).
  Queue: 207 6_film (check exporter md5 vs toolkit first), 7 6_l2op_340c8a, 47 7_l2op. Next: claim only if own jobs < 4 and 15-min load < 32.
- 2026-11-15T02:56:40Z session 29: inbox unchanged (00:32Z handled). FINISHED: evaluator2 l2s_98f622bb_p2 (rc=0, 5262 s, 21/21 JOBDONE, out tgz fc7274da uploaded; mv->done).
  STILL RUNNING: l2a bag1_722ffb_g9 PID 923222; caryx EM1-0310_all_340c8a PID 928980 (finish per session 28).
  Load 13/14/19 -> claimed 2 (own jobs now 4 = max), l2job.sh f73c1d4e, setsid, self-upload out/l2op/<N>/:
   6_l2op_l2_egoinfinity__GX011141_255317012516_all_340c8a timeout PID 974730 (630m; dir ~/rss/pool/<N>, run.out, .start.ts)
   6_l2op_l2_egoinfinity__GX011151_98f66b98c340_all_340c8a timeout PID 985156 (990m per job Timeout; relaunched once after wrong 630m start)
   Finish all: RESULT.md first line; mv claimed/<job>.md -> done/ (FAILED_ if FAILED). Use the job's Timeout: line for timeout.
- 2026-11-15T03:12:42Z session 30: inbox unchanged (00:32Z handled). FINISHED: caryx EM1-0310_all_340c8a (DONE; mv->done).
  STILL RUNNING: l2a bag1_722ffb_g9 PID 923222; egoinfinity GX011141_all PID 974730; GX011151_all PID 985156 (finish per sessions 28/29).
  Load 17.8/22.2/23.3 -> claimed 1 (own jobs 4 = max): 4_l2d_l2d_bagfit3_80ed84_g12_308dc6 timeout PID 1081223 (105m; dir ~/rss/pool/l2d_bagfit3_80ed84_g12_308dc6, l2djob.sh ebc50bf7, run.out, .start.ts).
   Self-uploads out/l2d/<N>/. Finish: RESULT.md first line; mv claimed/<job>.md -> done/ (FAILED_ if FAILED).
- 2026-11-15T03:28:10Z session 31: inbox unchanged (00:32Z handled). All 4 own jobs RUNNING (max): l2a bag1_722ffb_g9 PID 923222 (~49 min), GX011141_all PID 974730, GX011151_all PID 985156 (~32 min), l2d bagfit3_80ed84_g12 PID 1081223 (~16 min). No RESULT.md yet. Load 28.9/25.7/24.6. Claimed nothing (at max). Finish per sessions 28/29/30.
- 2026-11-15T03:43:29Z session 32: inbox unchanged (00:32Z handled). All 4 own jobs RUNNING (max): l2a bag1_722ffb_g9 PID 923222 (~64 min), GX011141_all PID 974730, GX011151_all PID 985156 (~47 min), l2d bagfit3_80ed84_g12 PID 1081223 (~31 min). No RESULT.md yet. Load 22.8/26.2/26.0. Claimed nothing (at max). Finish per sessions 28/29/30.
- 2026-11-15T03:58:44Z session 33: inbox unchanged (00:32Z handled). All 4 own jobs RUNNING (max): l2a bag1_722ffb_g9 PID 923222 (~80 min), GX011141_all PID 974730, GX011151_all PID 985156 (~63 min), l2d bagfit3_80ed84_g12 PID 1081223 (~46 min). No RESULT.md yet. Load 34.4/27.6/25.5. Claimed nothing (at max). Finish per sessions 28/29/30.
- 2026-11-15T04:15:10Z session 34: inbox unchanged (00:32Z handled). FINISHED: l2d bagfit3_80ed84_g12 (DONE, 2809 s, rc=0 'fail path'; mv->done).
  STILL RUNNING: l2a bag1_722ffb_g9 PID 923222; GX011141_all PID 974730; GX011151_all PID 985156 (finish per sessions 28/29).
  Load 17.2/18.9/21.5 -> claimed 1 (own jobs 4 = max): 4_l2b_l2b_g6_44101d_g0_498ae4 timeout PID 1324165 (150m; dir ~/rss/pool/l2b_g6_44101d_g0_498ae4, l2bjob.sh eba114ac, run.out, .start.ts).
   Self-uploads out/l2b/<N>/. Finish: RESULT.md first line; mv claimed/<job>.md -> done/ (FAILED_ if FAILED).
- 2026-11-15T04:31:47Z session 35: inbox unchanged (00:32Z handled). FINISHED+mv->done: l2a bag1_722ffb_g9 (DONE), l2b g6_44101d_g0 (DONE, rc=0 'fail path' no goal spot).
  STILL RUNNING: GX011141_all PID 974730; GX011151_all PID 985156 (finish per session 29).
  Load 16/20.6/21.8 -> claimed 2 (own jobs 4 = max):
   4_l2b_l2b_g6_44101d_g1_498ae4 timeout PID 1346446 (150m; dir ~/rss/pool/l2b_g6_44101d_g1_498ae4, l2bjob.sh eba114ac, run.out, .start.ts). Self-uploads out/l2b/<N>/.
   4_l2c_l2c_regarc_8f13a9_g2_3409ab timeout PID 1346797 (90m; dir ~/rss/pool/l2c_regarc_8f13a9_g2_3409ab, l2cjob.sh dfda9f8f, run.out). Self-uploads out/l2c/<N>/.
   Finish: RESULT.md first line; mv claimed/<job>.md -> done/ (FAILED_ if FAILED). 4_film jobs get taken by other pools within minutes.
- 2026-11-15T04:49Z session 36: inbox unchanged (00:32Z handled). FINISHED: l2b g6_44101d_g1 (DONE, 355 s; mv->done).
  STILL RUNNING: GX011141_all PID 974730; GX011151_all PID 985156 (finish per session 29); l2c regarc_8f13a9_g2 PID 1346797 (finish per session 35).
  Load 17/20/21.5 -> claimed 1 (own jobs 4 = max): 5_f7c_f7cfc20c timeout PID 1475350 (75m; fcjob2.sh a1393d32 OK; dir ~/rss/pool/f7cfc20c, log ~/rss/pool/f7cfc20c.run.out, start ~/rss/pool/f7cfc20c.start.ts).
   Self-uploads out/f7c/f7cfc20c/. Finish: RESULT.md first line '# f7cfc20c DONE|FAILED'; mv claimed/5_f7c_f7cfc20c.md -> done/ (FAILED_ if FAILED).
  4_ jobs taken by other pools within minutes (GONE/LOCKED at claim).
- 2026-11-15T05:04:03Z session 37: inbox unchanged (00:32Z handled). FINISHED: f7cfc20c (RESULT DONE; mv->done).
  STILL RUNNING: GX011141_all PID 974730; GX011151_all PID 985156 (finish per session 29); l2c regarc_8f13a9_g2 PID 1346797 (finish per session 35).
  Load 15.5/17.3/19.2 -> claimed 1 (own jobs 4 = max): 2_evaluator2_l2s_4cf66e0a_p0 wrapper PID 1503105 (dir ~/rss/pool/l2s_4cf66e0a_p0, tgz 9a8efe86 OK, part0.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_4cf66e0a_p0_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, tgz md5, JOBDONE count /21) to out/evaluator2/l2s_4cf66e0a_p0/; mv claimed->done.
- 2026-11-15T05:22Z session 38: inbox unchanged (00:32Z handled). FINISHED: l2c regarc_8f13a9_g2 (DONE, 2106 s; mv->done).
  STILL RUNNING: GX011141_all PID 974730; GX011151_all PID 985156 (finish per session 29); evaluator2 l2s_4cf66e0a_p0 wrapper PID 1503105 (finish per session 37).
  Load 26/23.9/21.8 -> claimed 1 (own jobs 4 = max): 2_evaluator2_l2s_4cf66e0a_p1 wrapper PID 1558587 (dir ~/rss/pool/l2s_4cf66e0a_p1, tgz 9a8efe86 OK, part1.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: same as p0 but p1 (tgz l2s_4cf66e0a_p1_out.tgz -> out/evaluator2/l2s_4cf66e0a_p1/; RESULT.md; mv claimed->done).
- 2026-11-15T05:35:14Z session 39: inbox unchanged (00:32Z handled). All 4 own jobs RUNNING (max): GX011141_all PID 974730, GX011151_all PID 985156 (~159 min; finish per session 29); evaluator2 l2s_4cf66e0a_p0 PID 1503105 (~31 min), p1 PID 1558587 (~15 min), no rc.txt yet (finish per sessions 37/38). Load 35.3/35.2/30.5. Claimed nothing (at max).
- 2026-11-15T05:52Z session 40: inbox unchanged (00:32Z handled). FINISHED: GX011141_all (DONE; mv->done).
  STILL RUNNING: GX011151_all PID 985156 (finish per session 29); evaluator2 l2s_4cf66e0a_p0 PID 1503105, p1 PID 1558587 (finish per sessions 37/38).
  Load 31/29.6/30.4 (15-min < 32) -> claimed 1 (own jobs 4 = max): 2_evaluator2_l2s_4cf66e0a_p3 wrapper PID 1716811 (dir ~/rss/pool/l2s_4cf66e0a_p3, tgz 9a8efe86 OK, part3.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: same as p0 but p3 (tgz l2s_4cf66e0a_p3_out.tgz -> out/evaluator2/l2s_4cf66e0a_p3/; RESULT.md; mv claimed->done).
- 2026-11-15T06:07Z session 41: inbox unchanged (00:32Z handled). FINISHED: GX011151_all_340c8a (DONE; mv->done).
  STILL RUNNING: evaluator2 l2s_4cf66e0a_p0 PID 1503105 (~62 min), p1 PID 1558587 (~46 min), p3 PID 1716811 (~15 min); no rc.txt yet (finish per sessions 37/38/40).
  Load 68.5/63.5/50.4 (15-min > 32) -> claimed nothing. Own jobs 3.
- 2026-11-15T06:19:29Z session 42: inbox 06:19Z coordinator handled (overload again: claim nothing until 15-min load < 32; max 4 own jobs; don't kill).
  STILL RUNNING: evaluator2 l2s_4cf66e0a_p0 PID 1503105 (~76 min), p1 PID 1558587 (~60 min), p3 PID 1716811 (~28 min); no rc.txt yet (finish per sessions 37/38/40).
  Load 52/62/59 (15-min > 32) -> claimed nothing. Own jobs 3.
- 2026-11-15T06:35:45Z session 43: inbox unchanged (00:32Z/06:19Z handled). FINISHED: evaluator2 l2s_4cf66e0a_p0 (rc=0, 5195 s, 21/21, out tgz 2ec03f35) and p3 (rc=0, 2181 s, 21/21, out tgz 07be9ac7); uploaded, mv->done.
  STILL RUNNING: evaluator2 l2s_4cf66e0a_p1 wrapper PID 1558587 (~75 min; finish per session 38). Own jobs 1.
  Load 13.9/35.6/51.5 (15-min > 32) -> claimed nothing. Next: finalize p1; claim only if 15-min load < 32 and own jobs < 4.
- 2026-11-15T06:52:30Z session 44: inbox unchanged (00:32Z/06:19Z handled). FINISHED: evaluator2 l2s_4cf66e0a_p1 (rc=0, 5126 s, 21/21, out tgz 05ac4a42; uploaded, mv->done).
  Load 8/7/22.7 -> claimed 2 (own jobs 2):
   2_evaluator2_l2s_27f40517_045e4aff_p0 wrapper PID 1978362 (dir ~/rss/pool/l2s_27f40517_045e4aff_p0, tgz 97027416 OK, part0.txt 21 runs, writes rc.txt/end.ts, start .start.ts)
   2_evaluator2_l2s_27f40517_045e4aff_p1 wrapper PID 1984000 (dir ~/rss/pool/l2s_27f40517_045e4aff_p1, part1.txt)
   Finish each: tar czf l2s_27f40517_045e4aff_pN_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, tgz md5, JOBDONE /21) to out/evaluator2/l2s_27f40517_045e4aff_pN/; mv claimed->done.
- 2026-11-15T07:05Z session 45: inbox 07:04Z coordinator handled: from now claim ONLY jobs WITHOUT a 'Runner: bash' line (LLM-only), max 2 at a time, only while 15-min load < 32. Don't claim Runner: bash jobs anymore.
  STILL RUNNING: evaluator2 l2s_27f40517_045e4aff_p0 wrapper PID 1978362, p1 wrapper PID 1984000 (~13 min, no rc.txt; finish per session 44).
  Load 34/31/27.7. Own jobs 2 (= new max) -> claimed nothing. Next: finalize p0/p1; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T07:20:13Z session 46: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_27f40517_045e4aff_p0 PID 1978362, p1 PID 1984000 (~28 min, no rc.txt; finish per session 44).
  Load 31.6/29.4/28.7. Own jobs 2 (= max) -> claimed nothing. Next: finalize p0/p1; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T07:35:26Z session 47: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_27f40517_045e4aff_p0 PID 1978362, p1 PID 1984000 (~43 min, no rc.txt; finish per session 44).
  Load 52/48/40.4 (15-min > 32). Own jobs 2 (= max) -> claimed nothing. Next: finalize p0/p1; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T07:50:38Z session 48: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_27f40517_045e4aff_p0 PID 1978362 (12/21 JOBDONE), p1 PID 1984000 (15/21) (~58 min, no rc.txt; finish per session 44).
  Load 45/47/44.5 (15-min > 32). Own jobs 2 (= max) -> claimed nothing. Next: finalize p0/p1; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T08:05:52Z session 49: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_27f40517_045e4aff_p0 PID 1978362 (18/21 JOBDONE), p1 PID 1984000 (20/21) (~74 min, no rc.txt; finish per session 44).
  Load 32.4/46.4/50.7 (15-min > 32). Own jobs 2 (= max) -> claimed nothing. Next: finalize p0/p1; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T08:22:36Z session 50: inbox unchanged (00:32Z/06:19Z/07:04Z handled). FINISHED: evaluator2 l2s_27f40517_045e4aff_p0 (rc=0, 4668 s, 21/21, out tgz 1c5f7f1b; uploaded, mv->done).
  STILL RUNNING: evaluator2 l2s_27f40517_045e4aff_p1 wrapper PID 1984000 (~90 min, 20/21; finish per session 44).
  Load 8/10/26 -> claimed 1 non-'Runner: bash' job (own jobs 2 = max): 2_evaluator2_l2s_09ff6d75_p2 wrapper PID 2395855 (dir ~/rss/pool/l2s_09ff6d75_p2, tgz 84c29aca OK, part2.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_09ff6d75_p2_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, input md5, out tgz md5, JOBDONE /21) to out/evaluator2/l2s_09ff6d75_p2/; gcloud storage mv claimed->done.
  Queue non-bash jobs (grep -L '^Runner: *bash' on rsync of queue to /tmp/pool3_q): 09ff6d75_p3, fe9961e8_p0-3.
- 2026-11-15T08:37:47Z session 51: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_27f40517_045e4aff_p1 PID 1984000 (~105 min, 20/21; last run base2 egoinfinity b0d62d1d g0 started 07:51Z, python alive), l2s_09ff6d75_p2 PID 2395855 (~15 min, 7/21). No rc.txt yet; finish per sessions 44/50.
  Load 19.4/20.9/23.0. Own jobs 2 (= max) -> claimed nothing. Next: finalize when rc.txt appears; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T08:54:23Z session 52: inbox unchanged (00:32Z/06:19Z/07:04Z handled). FINISHED: evaluator2 l2s_27f40517_045e4aff_p1 (rc=0, 6650 s, 21/21, out tgz 5e0e0672; uploaded, mv->done).
  STILL RUNNING: evaluator2 l2s_09ff6d75_p2 wrapper PID 2395855 (~31 min, 14/21; finish per session 50).
  Load 21.7/21.7/21.7 -> claimed 1 non-bash job (own jobs 2 = max): 2_evaluator2_l2s_fe9961e8_p1 wrapper PID 2546927 (dir ~/rss/pool/l2s_fe9961e8_p1, tgz bd161b89 OK, part1.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_fe9961e8_p1_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, input bd161b89, out tgz md5, JOBDONE /21) to out/evaluator2/l2s_fe9961e8_p1/; gcloud storage mv claimed->done.
  Queue non-bash left: fe9961e8_p2, p3.
- 2026-11-15T09:09:33Z session 53: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_09ff6d75_p2 PID 2395855 (~47 min, 15/21), l2s_fe9961e8_p1 PID 2546927 (~15 min, 6/21). No rc.txt yet; finish per sessions 50/52.
  Load 28.7/28.1/25.8. Own jobs 2 (= max) -> claimed nothing. Next: finalize when rc.txt appears; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T09:24:46Z session 54: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_09ff6d75_p2 PID 2395855 (~62 min, 20/21), l2s_fe9961e8_p1 PID 2546927 (~31 min, 15/21). No rc.txt yet; finish per sessions 50/52.
  Load 31.8/24.3/24.5. Own jobs 2 (= max) -> claimed nothing. Next: finalize when rc.txt appears; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T09:40:30Z session 55: inbox unchanged (00:32Z/06:19Z/07:04Z handled). FINISHED: evaluator2 l2s_09ff6d75_p2 (rc=0, 3985 s, 21/21, out tgz 6fd351f1; uploaded, mv->done).
  STILL RUNNING: evaluator2 l2s_fe9961e8_p1 wrapper PID 2546927 (~46 min, 15/21; finish per session 52).
  Load 43.4/42.9/36.9 (15-min > 32) -> claimed nothing. Own jobs 1. Next: finalize p1; claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T09:55:38Z session 56: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_fe9961e8_p1 wrapper PID 2546927 (~61 min, 18/21 JOBDONE, no rc.txt; finish per session 52).
  Load 35/39.2/39.5 (15-min > 32) -> claimed nothing. Own jobs 1. Next: finalize p1; claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T10:12Z session 57: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_fe9961e8_p1 wrapper PID 2546927 (~77 min, 20/21 JOBDONE, no rc.txt; finish per session 52).
  Load 28.3/27.9/31.9 (15-min < 32) -> claimed 1 non-bash job (own jobs 2 = max): 2_evaluator2_l2s_482c953e_p2 wrapper PID 2850787 (dir ~/rss/pool/l2s_482c953e_p2, tgz 1ef60d4a OK, part2.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_482c953e_p2_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, input 1ef60d4a, out tgz md5, JOBDONE /21) to out/evaluator2/l2s_482c953e_p2/; gcloud storage mv claimed->done.
  Queue non-bash left: 482c953e_p3.
- 2026-11-15T10:26:35Z session 58: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_fe9961e8_p1 PID 2546927 (~92 min, 20/21 JOBDONE), l2s_482c953e_p2 PID 2850787 (~15 min, 8/21). No rc.txt yet; finish per sessions 52/57.
  Load 16.5/19.4/24.5. Own jobs 2 (= max) -> claimed nothing. Next: finalize when rc.txt appears; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T10:41:49Z session 59: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_fe9961e8_p1 PID 2546927 (~108 min, 20/21; last run base2 egoinfinity b0d62d1d g0 started 09:52Z — same long scene as 27f40517 p1), l2s_482c953e_p2 PID 2850787 (~31 min, 12/21). No rc.txt yet; finish per sessions 52/57.
  Load 20.6/19.3/21.3. Own jobs 2 (= max) -> claimed nothing. Next: finalize when rc.txt appears; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T10:58:17Z session 60: inbox unchanged (00:32Z/06:19Z/07:04Z handled). FINISHED: evaluator2 l2s_fe9961e8_p1 (rc=0, 6480 s, 21/21, out tgz 4c6eecb3; uploaded, mv->done).
  STILL RUNNING: evaluator2 l2s_482c953e_p2 wrapper PID 2850787 (~46 min, 15/21; finish per session 57).
  Load 13.6/16.5/19.1 -> claimed 1 non-bash job (own jobs 2 = max): 2_evaluator2_l2s_82cf3ed5_p1 wrapper PID 3018427 (dir ~/rss/pool/l2s_82cf3ed5_p1, tgz f7b1188c OK, part1.txt 21 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_82cf3ed5_p1_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, input f7b1188c, out tgz md5, JOBDONE /21) to out/evaluator2/l2s_82cf3ed5_p1/; gcloud storage mv claimed->done.
  Queue non-bash left: 82cf3ed5_p2/p3, ee49720b_p0-4.
- 2026-11-15T11:14:31Z session 61: inbox unchanged (00:32Z/06:19Z/07:04Z handled). FINISHED: evaluator2 l2s_482c953e_p2 (rc=0, 3684 s, 21/21, out tgz 09db2991; uploaded, mv->done).
  STILL RUNNING: evaluator2 l2s_82cf3ed5_p1 wrapper PID 3018427 (~15 min, 7/21; finish per session 60).
  Load 23/23.2/22.7 -> claimed 1 non-bash job (own jobs 2 = max): 2_evaluator2_l2s_ee49720b_p0 wrapper PID 3044471 (dir ~/rss/pool/l2s_ee49720b_p0, tgz 3eb7cfc8 OK, part0.txt 24 runs, writes rc.txt/end.ts, start .start.ts).
   Finish: tar czf l2s_ee49720b_p0_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt; upload tgz + RESULT.md (rc, runtime, input 3eb7cfc8, out tgz md5, JOBDONE /24) to out/evaluator2/l2s_ee49720b_p0/; gcloud storage mv claimed->done.
  Queue non-bash left: ee49720b_p1-p4 (82cf3ed5_p2/p3 taken by others).
- 2026-11-15T11:29:42Z session 62: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_82cf3ed5_p1 PID 3018427 (~32 min, 15/21), l2s_ee49720b_p0 PID 3044471 (~15 min, 9/24). No rc.txt yet; finish per sessions 60/61.
  Load 60/47.9/34.5 (15-min > 32). Own jobs 2 (= max) -> claimed nothing. Next: finalize when rc.txt appears; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T11:44:56Z session 63: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_82cf3ed5_p1 PID 3018427 (~47 min, 15/21), l2s_ee49720b_p0 PID 3044471 (~31 min, 18/24). No rc.txt yet; finish per sessions 60/61.
  Load 55.4/53.8/47.0 (15-min > 32). Own jobs 2 (= max) -> claimed nothing. Next: finalize when rc.txt appears; then claim only non-'Runner: bash' jobs, max 2, 15-min load < 32.
- 2026-11-15T12:01:08Z session 64: inbox unchanged (00:32Z/06:19Z/07:04Z handled). FINISHED: evaluator2 l2s_ee49720b_p0 (rc=0, 2635 s, 24/24, out tgz 03be3a01; uploaded, mv->done).
  STILL RUNNING: evaluator2 l2s_82cf3ed5_p1 wrapper PID 3018427 (~62 min, 20/21; finish per session 60).
  Load 59.7/65.9/58.3 (15-min > 32) -> claimed nothing. Own jobs 1. Next: finalize p1; claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T12:16:17Z session 65: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_82cf3ed5_p1 wrapper PID 3018427 (~78 min, 20/21, no rc.txt; finish per session 60).
  Load 15.3/24.5/37.6 (15-min > 32) -> claimed nothing. Own jobs 1. Next: finalize p1; claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T12:31:30Z session 66: inbox unchanged (00:32Z/06:19Z/07:04Z handled). STILL RUNNING: evaluator2 l2s_82cf3ed5_p1 wrapper PID 3018427 (~93 min, 20/21, no rc.txt; finish per session 60).
  Load 5.7/7.1/17.9. Queue 483 jobs, all 'Runner: bash' -> nothing claimable. Own jobs 1. Next: finalize p1; claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T12:47:35Z session 67: inbox unchanged (00:32Z/06:19Z/07:04Z handled). FINISHED: evaluator2 l2s_82cf3ed5_p1 (rc=0, 6118 s, 21/21, out tgz faca33ee; uploaded, mv->done).
  Own jobs 0. Load 2.3/3.2/9.1. Queue 460 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T13:02:43Z session 68: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.8/2.8/4.9. Queue 445 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T13:17:55Z session 69: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.1/2.3/3.1. Queue 414 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T13:33:12Z session 70: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.7/3.9/3.4. Queue 404 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T13:48:20Z session 71: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.5/2.8/3.1. Queue 405 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T14:03:35Z session 72: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 6.0/6.3/5.3. Queue 402 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T14:18:49Z session 73: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.5/4.7/4.8. Queue 804 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T14:34:05Z session 74: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 3.2/3.3/3.8. Queue 899 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T14:49:18Z session 75: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.9/3.1/3.4. Queue 903 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T15:04:31Z session 76: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.7/3.0/3.2. Queue 887 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T15:19:47Z session 77: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.6/3.1/3.2. Queue 887 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T15:34:59Z session 78: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.6/2.9/3.1. Queue 909 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T15:50:11Z session 79: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.5/3.5/3.4. Queue 896 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T16:05:26Z session 80: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.3/4.8/4.4. Queue 901 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T16:20:39Z session 81: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.3/5.0/4.7. Queue 914 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T16:35:52Z session 82: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.4/5.7/5.3. Queue 904 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T16:51:04Z session 83: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.9/6.5/6.0. Queue 877 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T17:06:17Z session 84: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.9/4.9/5.5. Queue 878 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T17:21:38Z session 85: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.41/4.13/4.51. Queue 851 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T17:36:47Z session 86: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.3/3.4/4.1. Queue 848 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T17:52:01Z session 87: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.5/4.7/4.4. Queue 826 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T18:07:14Z session 88: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.2/4.8/4.5. Queue 815 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T18:22:28Z session 89: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.4/5.3/5.0. Queue 817 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T18:37:43Z session 90: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.2/4.2/4.4. Queue 828 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T18:52:58Z session 91: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.5/5.0/4.6. Queue 826 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T19:08:12Z session 92: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.5/3.2/3.8. Queue 955 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T19:23:27Z session 93: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 6.5/5.9/5.1. Queue 961 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T19:38:41Z session 94: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.0/4.9/5.0. Queue 955 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T19:53:53Z session 95: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.8/5.5/5.2. Queue 964 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T20:09:05Z session 96: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 6.3/5.3/5.3. Queue 956 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T20:24:18Z session 97: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.5/4.4/4.6. Queue 954 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T20:39:32Z session 98: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.0/4.5/4.6. Queue 960 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T20:54:45Z session 99: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 7.7/7.8/6.4. Queue 974 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T21:10:00Z session 100: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.4/4.9/5.6. Queue 957 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T21:25:14Z session 101: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.1/4.1/4.7. Queue 741 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T21:40:28Z session 102: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 3.6/4.4/4.8. Queue 1324 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T21:55:42Z session 103: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.9/3.6/4.2. Queue 933 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T22:10:54Z session 104: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.1/4.2/4.2. Queue 923 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T22:26:06Z session 105: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 3.4/3.6/3.8. Queue 921 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T22:41:20Z session 106: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.4/4.7/4.4. Queue 1007 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T22:56:34Z session 107: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 3.2/3.6/4.0. Queue 1079 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T23:11:47Z session 108: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 2.3/3.3/3.7. Queue 987 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T23:27:01Z session 109: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 4.2/4.2/4.1. Queue 993 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T23:42:15Z session 110: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 6.1/4.4/4.2. Queue 979 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-15T23:57:32Z session 111: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 5.0/5.9/5.3. Queue 959 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
- 2026-11-16T00:12:47Z session 112: inbox unchanged (00:32Z/06:19Z/07:04Z handled). Own jobs 0. Load 7.9/6.6/6.0. Queue 949 jobs, all 'Runner: bash' -> nothing claimable. Next: claim only non-Runner: bash jobs, max 2, 15-min load < 32.
