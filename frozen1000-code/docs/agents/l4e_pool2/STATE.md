# pool2 STATE
- 2026-11-14T19:21Z session 1: queue empty, no claims. Inbox empty.
- 2026-11-14T19:38Z session 2: inbox empty (nothing to handle). VM 32 cores (max 8 parallel jobs, load<38).
## Claimed jobs
1. 2_l2op_stickyB — DONE 20:27Z (5/5 JOBDONE, uploaded out/l2op/stickyB/, claimed->done/2_l2op_stickyB.md). Was: Dir ~/rss/pool/l2op_stickyB. PIDs: wrapper bash 3711483, xargs 3711485. 19:53Z: 3/5 JOBDONE, g14 + seg_4 g1 running.
   md5 ok: pkg 79b24b25..., code/mech_prims.py 2852c47f, live mech_runtime.py 10991b7b. Writes xargs.rc when done; start.ts = epoch start.
   Finish: tar out (excl mp4/usd), upload tgz + jobs/*/run.out as <sid>__g<k>.run.out to out/l2op/stickyB/, RESULT.md (rc, runtime, md5s, last line per run.out; success = 5x JOBDONE), mv claimed->done.
2. 5_film_crease_pool_a — RUNNING since 19:37Z. Dir ~/rss/pool/crease_pool_a. fleet PID 3715728 (in fleet.pid). md5 tgz 7c3da93f..., shared usd_export c3dacc18 ok, isaac_check a81883ce.
   summary/log are in film_reexport/ (summary.jsonl, fleet.log; empty at 19:55Z). Done when PID exits & summary.jsonl ends fleet_done/fleet_stopped. Then RESULT.md (rc, runtime, host, md5s) + summary.jsonl + logs/crease_*.line to out/film/crease_pool_a/, mv claimed->done. Never kill in-flight scenes; stop = touch ~/rss/pool/crease_pool_a/STOP.
- Lost claim race on 4_film_fr019fd5ca_c90c (pool3 holds it). Left 5_film_crease_pool_b in queue for others.
3. 2_l2op_stickyC — FAILED 19:54Z: pkg lacks graphs for both sids. RESULT.md + run.outs in out/l2op/stickyC/, moved to done/FAILED_2_l2op_stickyC.md, BLOCKED in OUT.md. Closed.
4. 2_l2op_regR — DONE 20:45Z (4/4 JOBDONE, uploaded out/l2op/regR/, claimed->done). Was: Dir ~/rss/pool/l2op_regR. wrapper bash 3755486, xargs 3755488. pkg 76d11361 ok, l2/planner_lib a2e6f8bf, level2 bb1f303d, l2/mech_runtime 10991b7b, code/mech_prims d8057606. 4 groups, xargs.rc (plain rc) when done.
   Finish: tar l2op_regR_out.tgz (excl mp4/usd) jobs pool_run.log -> out/l2op/regR/, run.outs as <sid>__g<k>.run.out, RESULT.md (rc, runtime, md5s, last line each run.out; success=4x JOBDONE), mv claimed->done.
- 2026-11-14T19:55Z session 3: inbox empty. Left in queue: 4_film_volbind_pool_a, 5_f7e_fric_b (holding at 3 running jobs / 6 Isaac slots).
5. 2_l2op_stickyD — DONE 20:45Z (2/2 JOBDONE, uploaded out/l2op/stickyD/, claimed->done). Was: Dir ~/rss/pool/l2op_stickyD. wrapper bash 3772452, xargs 3772454. pkg af72e4e3 ok, code/mech_prims 2852c47f, live mech_runtime 10991b7b. 2 groups (019fd5fb g2, 706f g0), xargs.rc (plain rc) when done.
   Finish: tar l2op_stickyD_out.tgz (excl mp4/usd) jobs pool_run.log -> out/l2op/stickyD/, run.outs as <sid>__g<k>.run.out, RESULT.md (rc, runtime, md5s, last line each run.out; success=2x JOBDONE), mv claimed->done.
- 2026-11-14T20:13Z session 4: inbox empty. stickyB 4/5 JOBDONE, regR 1 JOBDONE, crease 2 of 209 scenes in flight (slow, ~30+ min/scene), load 25. Claimed stickyD. Left 5_f7e_fric_b in queue.
- 2026-11-14T20:27Z session 5: inbox empty. stickyB finished+uploaded. regR 2/4, stickyD 1/2, crease running. Queue = only 14x 5_f7e_fric_* which need ~/rss/fixes/ (forbidden) -> not claimed, asked coordinator in OUT.md. NB claimed objects are named <job>.md.
6-8. 4_f7e_band_{1873b5fd,347354e9,8752272d} — 1873b5fd DONE 21:00Z, 347354e9 DONE 21:16Z (uploaded, claimed->done); 8752272d DONE 21:35Z (uploaded, claimed->done). Dirs ~/rss/pool/f7e_band_<h>, run_band.sh PIDs 3800302/3801510/3803368 (run.pid), start.ts. tgz md5 4be64292 ok, usd_export c3dacc18 ok.
   Done when run_band.out ends BANDDONE (script uploads band_out.tgz itself). Then RESULT.md ('<sid> <v> rc=' lines, BANDDONE/error, runtime, host) + run_band.out -> out/f7e/band_<h>/, mv claimed/4_f7e_band_<h>.md -> done/. If "STOP:" -> FAILED_ prefix.
9. 4_f7e_band_8b05e381 — DONE 21:35Z (uploaded, claimed->done). Was: Dir ~/rss/pool/f7e_band_8b05e381, run_band.sh PID 3843503 (run.pid), start.ts. tgz 4be64292 ok, live usd_export c3dacc18 ok. Finish same as 6-8.
10. 4_f7e_band_d0f27295 — DONE 21:16Z (uploaded, claimed->done). Was: Dir ~/rss/pool/f7e_band_d0f27295, PID in run.pid (3849735), tgz 4be64292 ok. Finish same as 6-8.
- 2026-11-14T20:45Z session 6: inbox empty. Finished regR+stickyD. Queue: 2 more f7e_band (d0f27295, 8b05e381) left for others + 5_f7e_fric_*.
11. 4_film_volbind_81ef4b5a9e5b63c4041f420a_9f070a — DONE (RESULT DONE uploaded; claimed->done 21:35Z). Was: filmjob.sh PID 3869543 (~/rss/pool/film/<job>.pid, .start.ts, log ~/rss/pool/film/<job>.job.log). filmjob.sh md5 b6abefc8. Script uploads RESULT.md itself to out/film/<job>/; when PID exits: verify RESULT.md uploaded (first line DONE|FAILED|SKIPPED), then mv claimed/<job>.md -> done/ (FAILED_ prefix if FAILED).
12. 5_film_crease_016c4820a312c21cd75c7577_9f070a — DONE (RESULT DONE uploaded; claimed->done 21:35Z). Was: filmjob.sh PID 3907432 (~/rss/pool/film/<job>.pid). Finish same as 11.
- Lost claim on 4_film_volbind_y__GX011127 (pool1).
- Isaac slots now 6/6 (crease_pool_a 2, band 8752272d+8b05e381, volbind 81ef, crease_016c). Claim nothing more until one exits.
- 2026-11-14T21:16Z session 8: inbox empty. Finished band 347354e9 + d0f27295. Queue now also has 5_film_crease_* (single-scene film jobs, claimable next session if slots free).
## Next
On restart: check crease (3715728) and 3 band jobs; finish whichever exited; re-check queue if load allows (f7e_band jobs are OK: write only in ~/rss/pool).
Do not claim 5_f7e_fric_* unless inbox authorizes ~/rss/fixes/f7e_pool_fric_*.
- 2026-11-14T21:00:06Z session 7: inbox empty. band_1873b5fd finished+uploaded. 347354e9, 8752272d, crease still running.
  Claimed d0f27295 too (6/6 Isaac slots: crease 2 + band 4). Queue now only 5_f7e_fric_* (not claimable).
- 2026-11-14T21:36:57Z session 9: inbox empty. Finished bands 8752272d, 8b05e381 + film volbind_81ef, crease_016c. filmjob.sh updated from toolkit (now md5 c208084c).
13-15. Film crease single-scene jobs DONE (all 3 RESULT DONE, claimed->done 21:53Z). Were (PIDs in ~/rss/pool/film/<id>.pid, id = job minus '5_film_'):
   5_film_crease_-8a86-2d08eb5f760b_seg_2_9f070a PID 3944540; 5_film_crease_-8e46-8452a71e9304_seg_2_9f070a PID 3954685; 5_film_crease_-90b7-633625326660_seg_9_9f070a PID 3962845.
   Finish same as 11 (verify out/film/<id>/RESULT.md first line, mv claimed/<job>.md -> done/, FAILED_ prefix if FAILED).
   Isaac slots: crease_pool_a 2 + these 3 = 5; GPU 23 GB, each needs >=6 GB free -> don't add more unless GPU used < 17 GB.
- 2026-11-14T21:53:45Z session 10: inbox empty. Finished crease 8a86/8e46/90b7. Queue: 2x band3 (claimed), 4x 4_tri1_rodplug2_cmp0{2..5} (up to 4 Isaac slots each, left for others/next session), 5_f7e_fric_* (not claimable), many 5_film_crease_*.
16-17. 4_f7e_band3_{8b05e381,d0f27295} (d0f27295 DONE 22:10Z, claimed->done) — 8b05e381 RUNNING since 21:53Z. Dirs ~/rss/pool/band3_<h>, f7ejob.sh md5 014e9579 (script wipes its dir: start.ts lost; start ~21:53Z), PIDs 3998657 / 3999046 (run.pid). Script uploads RESULT.md itself to out/f7e/band3_<h>/ (first line '# band3_<h> DONE|FAILED').
   Finish: when PID exits, verify RESULT.md first line, mv claimed/4_f7e_band3_<h>.md -> done/ (FAILED_ prefix if FAILED), OUT.md DONE/BLOCKED.
   Isaac slots now: crease_pool_a 2 + band3 2 = 4. Next session: if GPU used < 17 GB and load ok, consider one rodplug2 (4 slots) only once slots <= 2, else 5_film_crease_* singles.
- 2026-11-14T22:09Z session 11: inbox empty. Finished band3_d0f27295. Claimed 4 jobs (f7ejob.sh now md5 7231d837; it re-forks, real PIDs below; launch out in pids/):
18. 4_f7e_band3_019fea1c PID 4021972 (Isaac 1 slot). Dir ~/rss/pool/band3_019fea1c.
19-21. 4_f7e_dual_{019fe645 PID 4022361, 019fee26 PID 4023763, 019ff5d7 PID 4025679/4025685} (no GPU, ~15 min). Dirs ~/rss/pool/dual_<h>.
   Finish all: when PID gone, check out/f7e/<id>/RESULT.md first line DONE|FAILED, mv claimed/4_f7e_<id>.md -> done/ (FAILED_ prefix), OUT.md DONE/BLOCKED. Also rm claimed/<job>.lock? (left as-is; POOL.md doesn't say).
   Queue left: 4 more f7e_dual, 2 rodplug2, film crease singles, 6_l2op_l2_*.
- 22:13Z: duals 019fe645/019fee26/019ff5d7 DONE (claimed->done). Other duals taken by others.
22. 5_film_crease_83d2-0fb1009492f9__t0019_1aa097 RUNNING since 22:13Z. Dir ~/rss/pool/crease_83d2-0fb1009492f9__t0019_1aa097, filmjob.sh md5 2d300bfd, PID 4039888 (pgrep -f "filmjob.sh <id>"). Script uploads RESULT.md to out/film/<id>/ (check its Output section for exact path); finish like 11.
   Isaac slots now 5 (crease_pool_a 2, band3_8b05 + band3_019fea1c, this). GPU was 13.5 GB before it. Claim nothing more this session.
- 2026-11-14T22:28Z session 12: inbox empty. All prior jobs finished: crease_pool_a (stopped by owner GCS STOP 21:19Z, 4/4 ACCEPTED, RESULT uploaded), band3_8b05e381, band3_019fea1c, crease_83d2 -> done/. DONE lines in OUT.md.
  !! Shared usd_export.py now md5 cb476c1d (changed 22:22Z); filmjob 1aa097 refuses to run -> 5_film_crease_2642089026c... FAILED_ + BLOCKED in OUT.md. Do NOT claim 5_film_crease_* until inbox/coordinator fixes (or usd_export back to c3dacc18).
  !! Lock naming: others use claimed/<job>.lock, some claimed/<job>.md.lock. Claim with BOTH (cp -n each, both must read pool2) before mv. Removed my stray .md.lock on ae48 and 91d7dab0ff26 (lost races).
23-27. l2op jobs (l2job.sh md5 f73c1d4e, self-uploading to out/l2op/<id>/RESULT.md, first line DONE|FAILED). id = job minus '3_l2op_'. PID in ~/rss/pool/<id>.pid, log ~/rss/pool/<id>.nohup.out:
   3_l2op_l2_caryx__EM1-0310_g1_02fcda PID 4073737; 3_l2op_l2_egoinfinity__Video_0def6b123f6c_g5_02fcda PID 4076559; 3_l2op_l2_egoinfinity__Video_1ddaa6de304d_g2_02fcda PID 4079946;
   3_l2op_l2_egoinfinity__02b365f205514d1583185e1714642c80_g{0,1}_1af135 PIDs 4094203 / 4096981. All started 22:30-22:35Z.
   22:55Z: 0def6b g5, 1ddaa6 g2, 02b365 g0_1af135 DONE (claimed->done). caryx g1_02fcda + 02b365 g1_1af135 still running.
   Finish: when PID gone, check out/l2op/<id>/RESULT.md first line, mv claimed/<job>.md -> done/ (FAILED_ prefix if FAILED), OUT.md DONE/BLOCKED.
   Load 34/38 at 22:36Z -> claimed nothing more. Queue left: 2x 3_l2op 019fd53a g0/g1 1af135, 2x 6_l2op _all, film crease (blocked).
- 2026-11-14T22:37Z session 13: inbox empty. All 5 l2op jobs (23-27) still running (just started). Load 35/38 -> claimed nothing. Ended session.
- 2026-11-14T22:56Z session 14: inbox empty. Finished 3 l2op (above). Lost races on 3_tri1_gateU_cmp00/01 (removed my stray locks).
28-30. 6_l2op 340c8a jobs (same l2job.sh f73c1d4e, same finish as 23-27; id = job minus '6_l2op_'; PID in ~/rss/pool/<id>.pid):
   l2_caryx__EM1-0697_g0_340c8a PID 4120065; l2_egoinfinity__Video_0def6b123f6c_g7_340c8a PID 4129035; l2_egoinfinity__Video_1317d1b38976_g0_340c8a PID 4132316. Started 22:53-22:55Z.
   Running now: 5 jobs (23, 27, 28-30). Up to 8 allowed; next session claim more 6_l2op_*_340c8a if load < 30.
- 2026-11-14T23:15Z session 15: inbox empty. caryx g1_02fcda DONE (claimed->done). NB l2op RESULT path is gs://.../jobpool/out/l2op/<id>/RESULT.md (jobpool/ prefix!).
  fric4 019fe5b7/019fe630/019febea claimed -> all FAILED at once (STOP: live usd_export.py ec82a535 since 23:04:51Z, need 77febf09) -> done/FAILED_, BLOCKED in OUT.md. Don't claim 5_f7e_fric4_* on l4e unless usd_export is 77febf09.
31. 5_evaluator2_l2s_1c1af7d5_p1 RUNNING since 23:14Z. Dir ~/rss/pool/l2s_1c1af7d5_p1, wrapper bash 18352, xargs 18353 (-P 2, 2 Isaac slots), start.ts, xargs.rc when done. tgz md5 348c63f5 ok. 21 runs, ~105 min.
   Finish: tar czf l2s_1c1af7d5_p1_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt -> gsutil cp to jobpool/out/evaluator2/l2s_1c1af7d5_p1/; RESULT.md there (rc, runtime, tgz md5, count jobs/*/*/run.out ending JOBDONE, success=21); mv claimed->done.
   Running now: l2op 27 (4096981), 28-30 (4120065/4129035/4132316), evaluator2 p1. Next: finish exits; claim more evaluator2 parts / 6_l2op if GPU <15 GB and load <30.
- 2026-11-14T23:29Z session 16: inbox empty. All 5 running (l2op 27, 28-30, evaluator2 p1 ~15 min in). Load 36.8/38 -> claimed nothing. Ended session.
- 2026-11-14T23:44Z session 17: inbox empty. 02b365 g1_1af135 (27) + caryx EM1-0697 g0_340c8a (28) DONE (claimed->done, OUT.md).
  Still running: l2op 29 (4129035), 30 (4132316), evaluator2 p1 (18352/18353, ~31 min in). Load 46.5/38 -> claimed nothing.
- 2026-11-15T00:00Z session 18: inbox empty. 0def6b g7_340c8a (29) DONE (claimed->done, OUT.md).
  Still running: l2op 30 (4132316), evaluator2 p1 (18352/18353, ~46 min in). Load 36.7/38 -> claimed nothing. Queue: evaluator2 p2/p3 + 98f622bb p0-p3, fric6 (check usd_export req), film live/crease.
- 2026-11-15T00:15Z session 19: inbox empty. 1317d1b38976 g0_340c8a (30) DONE (claimed->done, OUT.md). evaluator2 p1 19/21 JOBDONE, last 2 runs in flight (18352/18353).
  Lost race on 4_l2a_oh1_4452a8_g3 (removed my stray .lock).
32-33. 4_l2a jobs (l2a_job.sh md5 04affc94, self-uploading to jobpool/out/l2a/<id>/RESULT.md, first line DONE|FAILED; id = job minus '4_l2a_'; PID ~/rss/pool/<id>.pid, log ~/rss/pool/<id>.nohup.out):
   4_l2a_l2a_oh1_690f84_g18_08d6e3 PID 155443 (00:16Z); 4_l2a_l2a_oh1_cd304c_g0_08d6e3 PID 161958 (00:17Z). Timeout 150 min.
   Finish: when PID gone, check RESULT.md first line, mv claimed/<job>.md -> done/ (FAILED_ prefix if FAILED), OUT.md DONE/BLOCKED.
   Running now: evaluator2 p1 + 2 l2a. Next: finish exits; claim more 4_l2a / 5_l2a / evaluator2 parts if load < 30 and GPU < 15 GB.
- 2026-11-15T00:33Z session 20: inbox empty. l2a cd304c_g0 (33) DONE (claimed->done, OUT.md). Still running: evaluator2 p1 (18352/18353, 20/21 JOBDONE, 1 in flight), l2a 690f84_g18 (155443). Load 43.9/38 -> claimed nothing. Queue: evaluator2 p3 + 98f622bb p0-3, 5_l2c_*, 6_film_live_*.
- 2026-11-15T00:49Z session 21: inbox empty. evaluator2 p1 (31) DONE 21/21 (uploaded out/evaluator2/l2s_1c1af7d5_p1/, tgz 852fde10, claimed->done) and l2a 690f84_g18 (32) DONE (claimed->done). OUT.md DONE lines.
  Nothing of mine running now. Load 33/38 (other work) -> claimed nothing. Queue: evaluator2 98f622bb p0-p3, 5_l2b_*, 5_l2c_*, 6_film_live_*. Next session: claim lowest-prio if load < 30 and GPU < 15 GB.
- 2026-11-15T01:07Z session 22: inbox empty. Load 4, GPU 7 GB. Lost races f7cfc09/10 to bash runners (removed my stray .lock). NB claim lock check: bash runners use .md.lock.
34-35. 5_evaluator2_l2s_98f622bb_p{0,1} RUNNING. Dirs ~/rss/pool/l2s_98f622bb_p<N>, tgz md5 31c5734f ok. p0 wrapper bash 305306 / xargs 305307 (start 01:04Z); p1 wrapper 311998 / xargs 312000 (restarted clean 01:07Z after I accidentally double-launched it; killed the duplicate+original trees by PID, wiped dir, re-extracted). start.ts, xargs.rc when done. 21 runs each, 2 Isaac slots each.
   Finish (each): tar czf l2s_98f622bb_p<N>_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt -> gsutil cp to jobpool/out/evaluator2/l2s_98f622bb_p<N>/; RESULT.md there (rc, runtime, tgz md5, count jobs/*/*/run.out ending JOBDONE, success=21; note p1 restart in anomalies); mv claimed->done.
   Next session: if load < 30 and GPU < 15 GB, claim more (f7c singles are raced by bash runners; 6_film_live_*).
- 2026-11-15T01:22Z session 23: inbox empty. p0 6/21, p1 12/21 JOBDONE, both running. Load 26.8, GPU 7 GB.
36. 5_evaluator2_l2s_98f622bb_p3 RUNNING since 01:22Z (claimed with both locks). Dir ~/rss/pool/l2s_98f622bb_p3, tgz 31c5734f ok, wrapper bash 386862 / xargs 386864, start.ts, xargs.rc when done. Finish same as 34-35 (no anomalies).
   Isaac slots now 6 (p0, p1, p3 x2). Claim nothing more until one part finishes. Queue: 5_f7c singles (raced), 5_l2c_seat_*, 6_film_live_*.
- 2026-11-15T01:37Z session 24: inbox empty. p0 8/21, p1 15/21, p3 9/21 JOBDONE, all running. Load 67.5/38 (mostly other runners), GPU 12.4 GB -> claimed nothing. Ended session.
- 2026-11-15T01:44Z session 25: inbox item 01:43Z handled: claim nothing new until 15-min load < 32 (1.0x cores); max 4 own jobs on l4e from now on; don't kill running jobs.
  p0 9/21, p1 15/21, p3 11/21 JOBDONE, all running (3 own jobs). Load 15-min 50.4 -> claimed nothing. Ended session.
- 2026-11-15T01:59Z session 26: inbox unchanged (01:43Z item already handled). p0 11/21, p1 18/21, p3 18/21 JOBDONE (grep -l count), all 3 running. Load 15-min 61.7 (1-min 83), GPU 18.5 GB -> claimed nothing. Ended session.
- 2026-11-15T02:15Z session 27: inbox unchanged. p3 (36) DONE 21/21 (uploaded out/evaluator2/l2s_98f622bb_p3/, tgz 17859e30, claimed->done, OUT.md).
  Still running: p0 13/21 (305306), p1 20/21 (311998). Load 15-min 56.8 -> claimed nothing. Ended session.
- 2026-11-15T02:31:46Z session 28: inbox unchanged. p0 (34) + p1 (35) DONE 21/21 (uploaded, tgz 3ae2f0a6 / 05dfecfd, claimed->done, OUT.md).
  Nothing of mine running. 15-min load 34.2 (>32) -> claimed nothing. Next session: claim (max 4 own) only if 15-min load < 32.
- 2026-11-15T02:47Z session 29: inbox unchanged. 15-min load 13.7 (<32), GPU 2.9 GB -> claimed 4 (max 4 own). Lost race fric6_84d6a129 (rss-pool-s9; removed my stray .lock).
37. 5_f7e_fric6_GX011068 RUNNING since 02:48Z. f7ejob.sh md5 3226c099 (wipes its dir). Real PID 680400 (pgrep -f "f7ejob.sh fric6_GX011068"); log ~/rss/pool/fric6_GX011068.nohup.out. 1 Isaac slot, 1-6 h, timeout 720 min.
   Finish: PID gone -> check jobpool/out/f7e/fric6_GX011068/RESULT.md first line DONE|FAILED, mv claimed/5_f7e_fric6_GX011068.md -> done/ (FAILED_ prefix), OUT.md.
38-40. 6_film_live jobs (filmjob.sh md5 93c2f136, self-uploading jobpool/out/film/<id>/RESULT.md, first line DONE|FAILED|SKIPPED; SKIPPED=success). id = job minus '6_film_'. Log ~/rss/pool/<id>.nohup.out; pgrep -f "filmjob.sh <id>":
   live_-8904-234dfba0150c_seg_2_67b29e (PIDs 680823/680834, 02:48Z); live_-8b1b-371448bbfca0_seg_6_67b29e (682004/682034, 02:48Z); live_-8e46-8452a71e9304_seg_2_67b29e (692053, 02:49Z). 30-90 min each.
   Finish: PID gone -> verify RESULT.md first line, mv claimed/6_film_<id>.md -> done/ (FAILED_ prefix if FAILED), OUT.md DONE/BLOCKED.
   4 own jobs running = cap. Claim nothing more until one finishes (and 15-min load < 32).
- 2026-11-15T03:04Z session 30: inbox unchanged. film live_-8e46 (40) DONE (RESULT DONE, claimed->done, OUT.md). 15-min load 11, GPU 4.7 GB.
  Still running: fric6_GX011068 (680400), live_-8904 (680823), live_-8b1b (682004).
41. 4_l2a_l2a_base4_477d2a_g0_340c8a RUNNING since 03:05Z (claimed with both locks). l2job.sh md5 04affc94, real PID 760227 (in ~/rss/pool/<id>.pid; pgrep -f "l2job.sh l2a_base4_477d2a_g0_340c8a"), log ~/rss/pool/l2a_base4_477d2a_g0_340c8a.nohup.out. Timeout 150.
   Finish: PID gone -> jobpool/out/l2a/l2a_base4_477d2a_g0_340c8a/RESULT.md first line, mv claimed/<job>.md -> done/ (FAILED_ prefix), OUT.md.
   4 own jobs = cap. Claim nothing more until one finishes (and 15-min load < 32). Queue prio 4: 4_l2a_oh4_477d2a, 3x 4_l2c_reg_*.
- 2026-11-15T03:21Z session 31: inbox unchanged. live_-8904 (39) + l2a_base4 g0 (41) DONE (claimed->done, OUT.md). 15-min load 10.4, GPU 4.7 GB.
  Still running: fric6_GX011068 (680400), live_-8b1b (682004).
42-43. 5_l2d jobs (l2djob.sh md5 ebc50bf7, self-uploading jobpool/out/l2d/<id>/RESULT.md, first line DONE|FAILED; id = job minus '5_l2d_'; log ~/rss/pool/<id>.nohup.out; pgrep -f "l2djob.sh <id>"). Timeout 105. Started 03:21Z:
   l2d_v3r_2bafdf_g0_435660 PID 816873; l2d_v3r_95cb15_g1_435660 PID 816874.
   Finish: PID gone -> RESULT.md first line, mv claimed/5_l2d_<id>.md -> done/ (FAILED_ prefix), OUT.md.
   4 own jobs = cap. Claim nothing more until one finishes (and 15-min load < 32).
- 2026-11-15T03:40:07Z session 32: inbox unchanged. live_-8b1b (38), l2d 2bafdf g0 + 95cb15 g1 (42-43) DONE (claimed->done, OUT.md). 15-min load 8.5, GPU 4 GB.
  Still running: fric6_GX011068 (680400).
44-46. 4_l2a v4c 987cdf jobs (l2a_job.sh md5 04affc94, self-uploading jobpool/out/l2a/<id>/RESULT.md; id = job minus '4_l2a_'; real PID in ~/rss/pool/<id>.pid; pgrep -f "l2job.sh <id>"; log ~/rss/pool/<id>.nohup.out). Timeout 150. Started 03:38-03:40Z:
   l2a_v4c_04293b_g1_987cdf PID 864468; l2a_v4c_16877b_g0_987cdf PID 868885; l2a_v4c_1e8670_g1_987cdf PID 874481.
   Finish: PID gone -> RESULT.md first line, mv claimed/4_l2a_<id>.md -> done/ (FAILED_ prefix), OUT.md.
   4 own jobs = cap. Claim nothing more until one finishes (and 15-min load < 32). Queue ~590 (4_l2a_v4c/v4h, l2b, film livefull...).
- 2026-11-15T03:57Z session 33: inbox unchanged. l2a v4c 04293b_g1 + 1e8670_g1 (44, 46) DONE (claimed->done, OUT.md). 15-min load 8.4, GPU 7.5 GB.
  Still running: fric6_GX011068 (680400), l2a_v4c_16877b_g0 (868885). Lost race 4_f7c_f7crv02 (.md.lock rss-pool-s14; removed my .lock).
47-48. 4_f7c f7crv01 / f7crv03 RUNNING since 03:56Z (rtjob2.sh md5 4b38a675, self-uploading jobpool/out/f7c/<id>/RESULT.md first line '# <id> DONE|FAILED'; timeout 240; 1 Isaac slot each).
   PIDs in ~/rss/pool/<id>.pid (912831 / 913377), log ~/rss/pool/<id>.nohup.out. Dirs ~/rss/pool/<id>.
   Finish: PID gone -> RESULT.md first line, mv claimed/4_f7c_<id>.md -> done/ (FAILED_ prefix), OUT.md.
   4 own jobs = cap. Claim nothing more until one finishes (and 15-min load < 32).
- 2026-11-15T04:12Z session 34: inbox unchanged. All 4 own jobs running (fric6_GX011068 680400 ~84 min, l2a_v4c_16877b_g0 868885, f7crv01 912831, f7crv03 913377). Cap 4 -> claimed nothing. 15-min load 13.5, GPU 16.9 GB.
- 2026-11-15T04:27Z session 35: inbox unchanged. All 4 own jobs running (fric6_GX011068 680400 ~99 min, l2a_v4c_16877b_g0 868885, f7crv01 912831, f7crv03 913377). Cap 4 -> claimed nothing. 15-min load 15.2, GPU 12.5 GB.
- 2026-11-15T04:43Z session 36: inbox unchanged. l2a_v4c_16877b_g0 (45), f7crv01 (47), f7crv03 (48) DONE (claimed->done, OUT.md). 15-min load 8.6, GPU 8.6 GB.
  Still running: fric6_GX011068 (680400).
49-50. 2_evaluator2_l2s_296e5ec8_p{2,3} RUNNING since 04:44Z (claimed with both locks). Dirs ~/rss/pool/l2s_296e5ec8_p<N>, tgz md5 fed82022 ok. p2 wrapper bash 986445 / xargs 986448; p3 wrapper 986449 / xargs 986451. start.ts, xargs.rc when done. 21 runs each, 2 Isaac slots each.
   Finish (each): tar czf l2s_296e5ec8_p<N>_out.tgz --exclude='*.mp4' --exclude='*.usd*' --exclude='live' jobs pool_run.log MD5S.txt -> gsutil cp to jobpool/out/evaluator2/l2s_296e5ec8_p<N>/; RESULT.md there (rc, runtime, tgz md5, count jobs/*/*/run.out ending JOBDONE, success=21); mv claimed->done.
   3 own jobs (5 Isaac slots). Could add 1 more if 15-min load < 32, but holding (GPU) this session.
- 2026-11-15T04:59Z session 37: inbox unchanged. All 3 own jobs running (fric6_GX011068 680400 ~131 min, evaluator2 296e5ec8 p2 6/21, p3 9/21). 1-min load 30 rising, GPU 9.2 GB -> claimed nothing (holding at 3 jobs/5 Isaac slots).
- 2026-11-15T05:15Z session 38: inbox unchanged. All 3 own jobs running (fric6_GX011068 680400 ~146 min, evaluator2 296e5ec8 p2 10/21, p3 17/21). 15-min load 19.9, GPU 11.6 GB -> holding (p3 near done; claim next session after it finishes).
- 2026-11-15T05:30Z session 39: inbox unchanged. evaluator2 296e5ec8 p3 (50) DONE 21/21 (uploaded out/evaluator2/l2s_296e5ec8_p3/, tgz ecbf2a3a, claimed->done, OUT.md). 15-min load 18.6, GPU 4.4 GB.
  Still running: fric6_GX011068 (680400 ~162 min), evaluator2 296e5ec8 p2 (986445/986448, 15/21).
51. 2_evaluator2_l2s_4cf66e0a_p2 RUNNING since 05:32Z (claimed with both locks). Dir ~/rss/pool/l2s_4cf66e0a_p2, tgz md5 9a8efe86 ok. wrapper bash 1139304 / xargs 1139305, start.ts, xargs.rc when done. 21 runs, 2 Isaac slots.
   Finish: same as 49-50 with l2s_4cf66e0a_p2 (out/evaluator2/l2s_4cf66e0a_p2/, success=21).
   3 own jobs (5 Isaac slots) -> holding. Queue still has 2_evaluator2_l2s_4cf66e0a_p3 (prio 2) for next session.
- 2026-11-15T05:46Z session 40: inbox unchanged. All 3 own jobs running (fric6_GX011068 680400 ~178 min, evaluator2 296e5ec8 p2 15/21, 4cf66e0a p2 5/21). 15-min load 21.3, GPU 12 GB -> holding at 5 Isaac slots (claim 4cf66e0a_p3 after 296e5ec8 p2 finishes).
- 2026-11-15T06:02Z session 41: inbox unchanged. All 3 own jobs running (fric6_GX011068 680400 ~193 min, evaluator2 296e5ec8 p2 15/21, 4cf66e0a p2 8/21). 15-min load 23.2, GPU 13.2 GB -> holding at 5 Isaac slots (claim 4cf66e0a_p3 after 296e5ec8 p2 finishes).
- 2026-11-15T06:17Z session 42: inbox unchanged. All 3 own jobs running (fric6_GX011068 680400 ~209 min, evaluator2 296e5ec8 p2 16/21, 4cf66e0a p2 12/21). 15-min load 22.6, GPU 9.9 GB -> holding at 5 Isaac slots (claim 4cf66e0a_p3 after 296e5ec8 p2 finishes).
- 2026-11-15T06:32Z session 43: inbox unchanged. All 3 own jobs running (fric6_GX011068 680400 ~224 min, evaluator2 296e5ec8 p2 20/21, 4cf66e0a p2 15/21). 15-min load 23, GPU 7.7 GB -> holding at 5 Isaac slots (claim 4cf66e0a_p3 after 296e5ec8 p2 finishes).
- 2026-11-15T06:47Z session 44: inbox unchanged. evaluator2 296e5ec8 p2 (49) DONE 21/21 (uploaded out/evaluator2/l2s_296e5ec8_p2/, tgz 2eef0691, claimed->done, OUT.md). 15-min load 19.5, GPU 9.9 GB. 4cf66e0a_p3 was taken by others.
52. 2_evaluator2_l2s_cd7ea05e_p3 RUNNING since 06:48Z (claimed with both locks). Dir ~/rss/pool/l2s_cd7ea05e_p3, tgz md5 aaad5fd8 ok. wrapper bash 1241469 / xargs 1241470, start.ts, xargs.rc when done. 21 runs, 2 Isaac slots.
   Finish: same as 49-50 with l2s_cd7ea05e_p3 (out/evaluator2/l2s_cd7ea05e_p3/, success=21).
   Running: fric6_GX011068 (680400 ~240 min), 4cf66e0a p2 (1139304, 16/21), cd7ea05e p3. 3 own jobs / 5 Isaac slots -> holding. Queue prio 2: 27f40517_045e4aff p0-p3 for next session.
- 2026-11-15T07:04Z session 45: inbox unchanged. All 3 own jobs running (fric6_GX011068 680400 ~255 min, 4cf66e0a p2 20/21, cd7ea05e p3 6/21). 15-min load 20.7, GPU 15.6 GB -> holding at 5 Isaac slots. Next: finish 4cf66e0a p2 when xargs.rc appears; then consider 27f40517_045e4aff part.
- 2026-11-15T07:05Z session 46: inbox item 07:04Z handled: from now claim ONLY jobs WITHOUT a 'Runner: bash' line, max 2 own at a time, only while 15-min load < 32. Don't kill running jobs.
  All 3 own jobs running (fric6_GX011068 680400 ~257 min, 4cf66e0a p2 20/21, cd7ea05e p3 8/21). 3 > new cap 2 -> claim nothing until own count < 2. Next: finish 4cf66e0a p2 when xargs.rc appears.
- 2026-11-15T07:21Z session 47: inbox unchanged (07:04Z item already handled). evaluator2 4cf66e0a p2 (51) DONE 21/21 (uploaded out/evaluator2/l2s_4cf66e0a_p2/, tgz a173815e, claimed->done, OUT.md).
  Still running: fric6_GX011068 (680400 ~272 min), cd7ea05e p3 (1241469, 13/21). 2 own = cap 2 -> claimed nothing. Next: finish cd7ea05e p3 when xargs.rc appears (finish as 49-50); then claim only non-'Runner: bash' jobs, max 2, if 15-min load < 32.
- 2026-11-15T07:37Z session 48: inbox unchanged. fric6_GX011068 (37) DONE + cd7ea05e p3 (52) DONE 21/21 (tgz 2d034122) -> done/, OUT.md. Removed my stray cd7ea05e_p3 locks wrongly placed in queue/ (claim locks belong in claimed/).
  15-min load 11.3. Claimed 2 non-bash jobs (cap 2):
53-54. 2_evaluator2_l2s_27f40517_045e4aff_p{2,3} RUNNING since 07:38Z. Dirs ~/rss/pool/l2s_27f40517_045e4aff_p<N>, tgz md5 97027416 ok. p2 wrapper bash 1319645 / xargs 1319648; p3 wrapper 1320535 / xargs 1320537. start.ts, xargs.rc when done. 21 runs each.
   Finish (each): same as 49-50 with l2s_27f40517_045e4aff_p<N> (out/evaluator2/l2s_27f40517_045e4aff_p<N>/, success=21), mv claimed->done.
   2 own = cap -> claim nothing more until one finishes.
- 2026-11-15T07:53Z session 49: inbox unchanged. Both own jobs running (27f40517_045e4aff p2 8/21, p3 13/21). 2 own = cap -> claimed nothing. 15-min load 19.7.
- 2026-11-15T08:08Z session 50: inbox unchanged. 27f40517_045e4aff p3 (54) DONE 21/21 (uploaded out/evaluator2/l2s_27f40517_045e4aff_p3/, tgz 19b3bfc4, claimed->done, OUT.md). p2 (53) running 15/21 (1319645).
55. 2_evaluator2_l2s_09ff6d75_p1 RUNNING since 08:10Z (no Runner: bash line; claimed with both locks). Dir ~/rss/pool/l2s_09ff6d75_p1, tgz md5 84c29aca ok. wrapper bash 1430672 / xargs 1430673, start.ts, xargs.rc when done. 21 runs.
   Finish: same as 49-50 with l2s_09ff6d75_p1 (out/evaluator2/l2s_09ff6d75_p1/, success=21), mv claimed->done.
   2 own = cap -> claim nothing more until one finishes (only non-'Runner: bash', 15-min load < 32).
- 2026-11-15T08:24Z session 51: inbox unchanged. Both own jobs running (27f40517_045e4aff p2 18/21, 09ff6d75 p1 8/21). 2 own = cap -> claimed nothing. 15-min load 22.7, GPU 6.9 GB.
- 2026-11-15T08:42Z session 52: inbox unchanged. 27f40517_045e4aff p2 (53) DONE 21/21 (uploaded out/evaluator2/l2s_27f40517_045e4aff_p2/, tgz 6e2f5055, claimed->done, OUT.md). 15-min load 24.7.
  Still running: 09ff6d75 p1 (55, 1430672, 15/21).
56. 2_evaluator2_l2s_fe9961e8_p0 RUNNING since 08:41Z (no Runner: bash line; claimed with both locks). Dir ~/rss/pool/l2s_fe9961e8_p0, tgz md5 bd161b89 ok. wrapper bash 1492115 / xargs 1492116, start.ts, xargs.rc when done. 21 runs.
   Finish: same as 49-50 with l2s_fe9961e8_p0 (out/evaluator2/l2s_fe9961e8_p0/, success=21), mv claimed->done.
   2 own = cap -> claim nothing more until one finishes. Queue still has fe9961e8 p1-p3 (no Runner: bash).
- 2026-11-15T08:56Z session 53: inbox unchanged. Both own jobs running (09ff6d75 p1 15/21, fe9961e8 p0 6/21). 2 own = cap -> claimed nothing. 15-min load 38 (>32).
- 2026-11-15T09:12Z session 54: inbox unchanged. Both own jobs running (09ff6d75 p1 15/21 - last group egoinfinity b0d62d1d g0 base+cand in flight ~40 min, Isaac children active 149% CPU, no timeout in run_one.sh; fe9961e8 p0 8/21). 2 own = cap -> claimed nothing. 15-min load 28.3.
- 2026-11-15T09:27Z session 55: inbox unchanged. Both own jobs running (09ff6d75 p1 15/21 - b0d62d1d g0 base+cand ~55 min, progressing: new Isaac children started ~09:00Z; fe9961e8 p0 10/21). 2 own = cap -> claimed nothing. 15-min load 20.7.
- 2026-11-15T09:42Z session 56: inbox unchanged. Both own jobs running (09ff6d75 p1 20/21, fe9961e8 p0 12/21). 2 own = cap -> claimed nothing. 15-min load 27.4, GPU 5.3 GB.
- 2026-11-15T09:58Z session 57: inbox unchanged. Both own jobs running (09ff6d75 p1 20/21, fe9961e8 p0 18/21). 2 own = cap -> claimed nothing. 15-min load 25.4, GPU 12.7 GB.
- 2026-11-15T10:13Z session 58: inbox unchanged. fe9961e8 p0 (56) DONE 21/21 (uploaded out/evaluator2/l2s_fe9961e8_p0/, tgz 21a3a948, claimed->done, OUT.md). 15-min load 14.9, GPU 4.9 GB.
  Still running: 09ff6d75 p1 (55, 1430672, 20/21).
57. 2_evaluator2_l2s_482c953e_p3 RUNNING since 10:15Z (no Runner: bash line; claimed with both locks). Dir ~/rss/pool/l2s_482c953e_p3, tgz md5 1ef60d4a ok. wrapper bash 1595787 / xargs 1595788, start.ts, xargs.rc when done. 21 runs.
   Finish: same as 49-50 with l2s_482c953e_p3 (out/evaluator2/l2s_482c953e_p3/, success=21), mv claimed->done.
   2 own = cap -> claim nothing more until one finishes. (NB queue/ has stray pool1 locks for 482c953e p0/p1 - not mine, left alone.)
- 2026-11-15T10:30:37Z session 59: inbox unchanged. 09ff6d75 p1 (55) DONE 21/21 (uploaded out/evaluator2/l2s_09ff6d75_p1/, tgz 0a88a064, claimed->done, OUT.md).
  Still running: 482c953e p3 (57, 1595787, 9/21). Load 1/5/15-min 46.9/39.5/28.1 (rising, >32 short-term) -> claimed nothing this session. Next: if 15-min load < 32 claim 1 non-'Runner: bash' job (cap 2).
- 2026-11-15T10:46Z session 60: inbox unchanged. 482c953e p3 (57) running 17/21 (1595787). 15-min load 24.3, GPU 8.4 GB.
58. 2_evaluator2_l2s_82cf3ed5_p0 RUNNING since 10:46Z (no Runner: bash line; claimed with both locks). Dir ~/rss/pool/l2s_82cf3ed5_p0, tgz md5 f7b1188c ok. wrapper bash 1734605 / xargs 1734607, start.ts, xargs.rc when done. 21 runs.
   Finish: same as 49-50 with l2s_82cf3ed5_p0 (out/evaluator2/l2s_82cf3ed5_p0/, success=21), mv claimed->done.
   2 own = cap -> claim nothing more until one finishes.
- 2026-11-15T11:02Z session 61: inbox unchanged. 482c953e p3 (57) DONE 21/21 (uploaded out/evaluator2/l2s_482c953e_p3/, tgz 09fbcd5d, claimed->done, OUT.md). 15-min load 27.9, GPU 8 GB.
  Still running: 82cf3ed5 p0 (58, 1734605, 6/21).
59. 2_evaluator2_l2s_82cf3ed5_p2 RUNNING since 11:03Z (no Runner: bash line; claimed with both locks). Dir ~/rss/pool/l2s_82cf3ed5_p2, tgz md5 f7b1188c ok. wrapper bash 1800983 / xargs 1800984, start.ts, xargs.rc when done. 21 runs.
   Finish: same as 49-50 with l2s_82cf3ed5_p2 (out/evaluator2/l2s_82cf3ed5_p2/, success=21), mv claimed->done.
   2 own = cap -> claim nothing more until one finishes.
- 2026-11-15T11:18Z session 62: inbox unchanged. Both own jobs running (82cf3ed5 p0 8/21, p2 7/21). 2 own = cap -> claimed nothing. 15-min load 31.6.
- 2026-11-15T11:33Z session 63: inbox unchanged. Both own jobs running (82cf3ed5 p0 10/21, p2 12/21). 2 own = cap -> claimed nothing. 15-min load 30.2.
- 2026-11-15T11:48Z session 64: inbox unchanged. Both own jobs running (82cf3ed5 p0 11/21, p2 15/21). 2 own = cap -> claimed nothing. 15-min load 32.8.
- 2026-11-15T12:04Z session 65: inbox unchanged. Both own jobs running (82cf3ed5 p0 16/21, p2 15/21). 2 own = cap -> claimed nothing. 15-min load 34.2.
- 2026-11-15T12:20:19Z session 66: inbox unchanged. 82cf3ed5 p0 (58) DONE 21/21 (uploaded out/evaluator2/l2s_82cf3ed5_p0/, tgz ee7e25a3, claimed->done, OUT.md). 15-min load 29.5.
  Still running: 82cf3ed5 p2 (59, 1800983, 20/21). Queue 481 jobs, ALL have 'Runner: bash' -> nothing claimable (checked by copying queue/*.md to tmp + grep -L). Next: finish p2 when xargs.rc appears.
- 2026-11-15T12:37Z session 67: inbox unchanged. 82cf3ed5 p2 (59) DONE 21/21 (uploaded out/evaluator2/l2s_82cf3ed5_p2/, tgz 5aa439b0, claimed->done, OUT.md).
  Nothing of mine running. Queue 454 jobs, ALL Runner: bash -> nothing claimable. 15-min load 28.3. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T12:52Z session 68: inbox unchanged. Nothing of mine running. Queue 431 jobs, ALL Runner: bash -> nothing claimable. 15-min load 22.4. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T13:06Z session 69: inbox unchanged. Nothing of mine running. Queue 430 jobs, ALL Runner: bash -> nothing claimable. 15-min load 24.7. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T13:22Z session 70: inbox unchanged. Nothing of mine running. Queue 406 jobs, ALL Runner: bash -> nothing claimable. 15-min load 23.4. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T13:37Z session 71: inbox unchanged. Nothing of mine running. Queue 399 jobs, ALL Runner: bash -> nothing claimable. 15-min load 20.1. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T13:52Z session 72: inbox unchanged. Nothing of mine running. Queue 406 jobs, ALL Runner: bash -> nothing claimable. 15-min load 38.1 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T14:08Z session 73: inbox unchanged. Nothing of mine running. Queue 504 jobs, ALL Runner: bash -> nothing claimable. 15-min load 39.2 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T14:23Z session 74: inbox unchanged. Nothing of mine running. Queue 900 jobs, ALL Runner: bash -> nothing claimable. 15-min load 33.8 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T14:38Z session 75: inbox unchanged. Nothing of mine running. Queue 908 jobs, ALL Runner: bash -> nothing claimable. 15-min load 28.5. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T14:54Z session 76: inbox unchanged. Nothing of mine running. Queue 896 jobs, ALL Runner: bash -> nothing claimable. 15-min load 25.3. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T15:09Z session 77: inbox unchanged. Nothing of mine running. Queue 883 jobs, ALL Runner: bash -> nothing claimable. 15-min load 28.3. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T15:24Z session 78: inbox unchanged. Nothing of mine running. Queue 886 jobs, ALL Runner: bash -> nothing claimable. 15-min load 29.0. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T15:39Z session 79: inbox unchanged. Nothing of mine running. Queue 906 jobs, ALL Runner: bash -> nothing claimable. 15-min load 34.5 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T15:55Z session 80: inbox unchanged. Nothing of mine running. Queue 891 jobs, ALL Runner: bash -> nothing claimable. 15-min load 34.4 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T16:10Z session 81: inbox unchanged. Nothing of mine running. Queue 897 jobs, ALL Runner: bash -> nothing claimable. 15-min load 34.4 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T16:25Z session 82: inbox unchanged. Nothing of mine running. Queue 903 jobs, ALL Runner: bash -> nothing claimable. 15-min load 34.0 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T16:41Z session 83: inbox unchanged. Nothing of mine running. Queue 890 jobs, ALL Runner: bash -> nothing claimable. 15-min load 28.7. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T16:56Z session 84: inbox unchanged. Nothing of mine running. Queue 864 jobs, ALL Runner: bash -> nothing claimable. 15-min load 27.0. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T17:11Z session 85: inbox unchanged. Nothing of mine running. Queue 860 jobs, ALL Runner: bash -> nothing claimable. 15-min load 22.7. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T17:27Z session 86: inbox unchanged. Nothing of mine running. Queue 845 jobs, ALL Runner: bash -> nothing claimable. 15-min load 16.4. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T17:42Z session 87: inbox unchanged. Nothing of mine running. Queue 839 jobs, ALL Runner: bash -> nothing claimable. 15-min load 13.7. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T17:57Z session 88: inbox unchanged. Nothing of mine running. Queue 821 jobs, ALL Runner: bash -> nothing claimable. 15-min load 14.1. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T18:13Z session 89: inbox unchanged. Nothing of mine running. Queue 818 jobs, ALL Runner: bash -> nothing claimable. 15-min load 16.1. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T18:28Z session 90: inbox unchanged. Nothing of mine running. Queue 829 jobs, ALL Runner: bash -> nothing claimable. 15-min load 19.7. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T18:43Z session 91: inbox unchanged. Nothing of mine running. Queue 820 jobs, ALL Runner: bash -> nothing claimable. 15-min load 29.1. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T18:58Z session 92: inbox unchanged. Nothing of mine running. Queue 949 jobs, ALL Runner: bash -> nothing claimable. 15-min load 30.5. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T19:14Z session 93: inbox unchanged. Nothing of mine running. Queue 968 jobs, ALL Runner: bash -> nothing claimable. 15-min load 34.8 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T19:29Z session 94: inbox unchanged. Nothing of mine running. Queue 953 jobs, ALL Runner: bash -> nothing claimable. 15-min load 26.0. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T19:45Z session 95: inbox unchanged. Nothing of mine running. Queue 954 jobs, ALL Runner: bash -> nothing claimable. 15-min load 37.6 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T20:00Z session 96: inbox unchanged. Nothing of mine running. Queue 970 jobs, ALL Runner: bash -> nothing claimable. 15-min load 50.5 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T20:15Z session 97: inbox unchanged. Nothing of mine running. Queue 965 jobs, ALL Runner: bash -> nothing claimable. 15-min load 41.1 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T20:31Z session 98: inbox unchanged. Nothing of mine running. Queue 950 jobs, ALL Runner: bash -> nothing claimable. 15-min load 25.7. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T20:46Z session 99: inbox unchanged. Nothing of mine running. Queue 970 jobs, ALL Runner: bash -> nothing claimable. 15-min load 31.2. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T21:01Z session 100: inbox unchanged. Nothing of mine running. Queue 965 jobs, ALL Runner: bash -> nothing claimable. 15-min load 24.3. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T21:17Z session 101: inbox unchanged. Nothing of mine running. Queue 949 jobs, ALL Runner: bash -> nothing claimable. 15-min load 27.0. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T21:32Z session 102: inbox unchanged. Nothing of mine running. Queue 943 jobs, ALL Runner: bash -> nothing claimable. 15-min load 30.3. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T21:47Z session 103: inbox unchanged. Nothing of mine running. Queue 1039 jobs, ALL Runner: bash -> nothing claimable. 15-min load 37.1 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T22:03Z session 104: inbox unchanged. Nothing of mine running. Queue 928 jobs, ALL Runner: bash -> nothing claimable. 15-min load 42.7 (>32 anyway). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T22:18Z session 105: inbox unchanged. Nothing of mine running. 15-min load 43.3 (>32) -> claimed nothing (no queue scan). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T22:33Z session 106: inbox unchanged. Nothing of mine running. 15-min load 37.6 (>32) -> claimed nothing (no queue scan). Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T22:49Z session 107: inbox unchanged. Nothing of mine running. Queue 996 jobs, ALL Runner: bash -> nothing claimable. 15-min load 24.1. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T23:04Z session 108: inbox unchanged. Nothing of mine running. Queue 1490 jobs, ALL Runner: bash -> nothing claimable. 15-min load 30.5. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T23:19Z session 109: inbox unchanged. Nothing of mine running. Queue 993 jobs, ALL Runner: bash -> nothing claimable. 15-min load 27.2. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T23:35Z session 110: inbox unchanged. Nothing of mine running. Queue 981 jobs, ALL Runner: bash -> nothing claimable. 15-min load 26.1. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-15T23:50Z session 111: inbox unchanged. Nothing of mine running. Queue 973 jobs, ALL Runner: bash -> nothing claimable. 15-min load 25.2. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
- 2026-11-16T00:05Z session 112: inbox unchanged. Nothing of mine running. Queue 950 jobs, ALL Runner: bash -> nothing claimable. 15-min load 29.2. Next: re-check queue for non-bash jobs (cap 2, 15-min load < 32).
