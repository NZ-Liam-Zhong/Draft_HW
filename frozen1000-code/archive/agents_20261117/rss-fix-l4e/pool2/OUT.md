## 2026-11-14T19:54:34Z BLOCKED 2_l2op_stickyC: pkg 79b24b25 lacks graphs for both sids (019fd5fb t0083, 706f315fba2d); both groups failed 'no graph' in 11s. Marked done/FAILED_, RESULT.md in out/l2op/stickyC/. Needs repackaged tgz + re-queue.
## 2026-11-14T20:27:04Z DONE 2_l2op_stickyB
5/5 JOBDONE, rc 0, runtime 2257s; out/l2op/stickyB/
## 2026-11-14T20:27:19Z Queue: 14x 5_f7e_fric_* not claimed (path conflict)
Each job spec says setup MUST live under ~/rss/fixes/f7e_pool_fric_<id> (fixv.py resolves paths relative to it); my brief forbids touching ~/rss/fixes/*.
Options: (a) allow pool runners to create ~/rss/fixes/f7e_pool_fric_* dirs for these jobs only; (b) f7e repackages to run from ~/rss/pool/. Recommend (a) — scoped, no code change.
Still running: crease_pool_a (3715728), regR 2/4 JOBDONE, stickyD 1/2 JOBDONE. Load 25/32.
## 2026-11-14T20:44:31Z DONE 2_l2op_regR
4/4 JOBDONE, rc 0, out/l2op/regR/
## 2026-11-14T20:44:31Z DONE 2_l2op_stickyD
2/2 JOBDONE, rc 0, out/l2op/stickyD/
## 2026-11-14T20:44:31Z claimed 4_f7e_band_1873b5fd, 347354e9, 8752272d (running); crease_pool_a still running
## 2026-11-14T21:00:06Z DONE 4_f7e_band_1873b5fd
BANDDONE, old/new rc=0, 820 s; out/f7e/band_1873b5fd/

## 2026-11-14T21:18Z DONE 4_f7e_band_347354e9
## 2026-11-14T21:18Z DONE 4_f7e_band_d0f27295
## 2026-11-14T21:36:57Z DONE 4_f7e_band_8752272d
## 2026-11-14T21:36:57Z DONE 4_f7e_band_8b05e381
## 2026-11-14T21:36:57Z DONE 4_film_volbind_81ef4b5a9e5b63c4041f420a_9f070a
## 2026-11-14T21:36:57Z DONE 5_film_crease_016c4820a312c21cd75c7577_9f070a
## 2026-11-14T21:53:45Z DONE 5_film_crease_-8a86-2d08eb5f760b_seg_2_9f070a
## 2026-11-14T21:53:45Z DONE 5_film_crease_-8e46-8452a71e9304_seg_2_9f070a
## 2026-11-14T21:53:45Z DONE 5_film_crease_-90b7-633625326660_seg_9_9f070a
## 2026-11-14T22:09:17Z DONE 4_f7e_band3_d0f27295
## 2026-11-14T22:12:20Z DONE 4_f7e_dual_019fe645
## 2026-11-14T22:12:24Z DONE 4_f7e_dual_019fee26
## 2026-11-14T22:12:28Z DONE 4_f7e_dual_019ff5d7
## 2026-11-14T22:29:27Z DONE 5_film_crease_pool_a
## 2026-11-14T22:29:27Z DONE 4_f7e_band3_8b05e381
## 2026-11-14T22:29:27Z DONE 4_f7e_band3_019fea1c
## 2026-11-14T22:29:27Z DONE 5_film_crease_83d2-0fb1009492f9__t0019_1aa097
(crease_pool_a: stopped by owner STOP object 21:19Z after 4/4 scenes ACCEPTED; note shared usd_export.py md5 now cb476c1d, was c3dacc18)
## 2026-11-14T22:33:25Z BLOCKED 5_film_crease_2642089026c_seg_3__t0000_1aa097: shared ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py on rss-fix-l4e is now md5 cb476c1d (was c3dacc18 until at least 22:13Z); filmjob toolkit 1aa097 requires c3dacc18 -> not run (RESULT FAILED uploaded, moved to done/FAILED_). All 5_film_crease_*_1aa097 jobs will fail the same way on this VM; I am not claiming them. Options: (a) redeploy usd_export c3dacc18 to l4e, or (b) re-issue toolkit pinned to cb476c1d. Recommend (a) if cb476c1d is unintended.
## 2026-11-14T22:55:29Z DONE 3_l2op_l2_egoinfinity__Video_0def6b123f6c_g5_02fcda
## 2026-11-14T22:55:29Z DONE 3_l2op_l2_egoinfinity__Video_1ddaa6de304d_g2_02fcda
## 2026-11-14T22:55:29Z DONE 3_l2op_l2_egoinfinity__02b365f205514d1583185e1714642c80_g0_1af135
## 2026-11-14T23:11:15Z DONE 3_l2op_l2_caryx__EM1-0310_g1_02fcda
## 2026-11-14T23:13:03Z BLOCKED 5_f7e_fric4_019fe5b7: f7ejob STOP, live usd_export.py on l4e is ec82a535 (changed 23:04:51Z), job expects 77febf09. FAILED_ in done/, RESULT uploaded. Remaining 12 fric4 will fail the same here; not claiming them on l4e. Report to f7e.
## 2026-11-14T23:13:03Z BLOCKED 5_f7e_fric4_019fe630: f7ejob STOP, live usd_export.py on l4e is ec82a535 (changed 23:04:51Z), job expects 77febf09. FAILED_ in done/, RESULT uploaded. Remaining 12 fric4 will fail the same here; not claiming them on l4e. Report to f7e.
## 2026-11-14T23:13:03Z BLOCKED 5_f7e_fric4_019febea: f7ejob STOP, live usd_export.py on l4e is ec82a535 (changed 23:04:51Z), job expects 77febf09. FAILED_ in done/, RESULT uploaded. Remaining 12 fric4 will fail the same here; not claiming them on l4e. Report to f7e.

## 2026-11-14T23:44:30Z DONE 3_l2op_l2_egoinfinity__02b365f205514d1583185e1714642c80_g1_1af135
## 2026-11-14T23:44:30Z DONE 6_l2op_l2_caryx__EM1-0697_g0_340c8a

## 2026-11-14T23:59:54Z DONE 6_l2op_l2_egoinfinity__Video_0def6b123f6c_g7_340c8a

## 2026-11-15T00:15:23Z DONE 6_l2op_l2_egoinfinity__Video_1317d1b38976_g0_340c8a
## 2026-11-15T00:32:48Z DONE 4_l2a_l2a_oh1_cd304c_g0_08d6e3
## 2026-11-15T00:48:54Z DONE 5_evaluator2_l2s_1c1af7d5_p1
21/21 JOBDONE, runtime 5059s, out tgz md5 852fde10.
## 2026-11-15T00:48:54Z DONE 4_l2a_l2a_oh1_690f84_g18_08d6e3
## 2026-11-15T02:15:05Z DONE 5_evaluator2_l2s_98f622bb_p3
## 2026-11-15T02:31:46Z DONE 5_evaluator2_l2s_98f622bb_p0
21/21 JOBDONE, rc 0, tgz 3ae2f0a6; out/evaluator2/l2s_98f622bb_p0/
## 2026-11-15T02:31:46Z DONE 5_evaluator2_l2s_98f622bb_p1
21/21 JOBDONE, rc 0, tgz 05dfecfd; out/evaluator2/l2s_98f622bb_p1/
## 2026-11-15T03:05:51Z DONE 6_film_live_-8e46-8452a71e9304_seg_2_67b29e
## 2026-11-15T03:21:21Z DONE 6_film_live_-8904-234dfba0150c_seg_2_67b29e
## 2026-11-15T03:21:21Z DONE 4_l2a_l2a_base4_477d2a_g0_340c8a
## 2026-11-15T03:40:07Z DONE 6_film_live_-8b1b-371448bbfca0_seg_6_67b29e
## 2026-11-15T03:40:07Z DONE 5_l2d_l2d_v3r_2bafdf_g0_435660
## 2026-11-15T03:40:07Z DONE 5_l2d_l2d_v3r_95cb15_g1_435660
## 2026-11-15T03:55:39Z DONE 4_l2a_l2a_v4c_04293b_g1_987cdf
## 2026-11-15T03:55:41Z DONE 4_l2a_l2a_v4c_1e8670_g1_987cdf

## 2026-11-15T04:43:01Z DONE 4_l2a_l2a_v4c_16877b_g0_987cdf

## 2026-11-15T04:43:01Z DONE 4_f7c_f7crv01

## 2026-11-15T04:43:01Z DONE 4_f7c_f7crv03
## 2026-11-15T05:31:15Z DONE 2_evaluator2_l2s_296e5ec8_p3
21/21 JOBDONE, rc 0, 38 min; out/evaluator2/l2s_296e5ec8_p3/ (tgz md5 ecbf2a3a). Claimed 2_evaluator2_l2s_4cf66e0a_p2 (running).
## 2026-11-15T06:48:34Z DONE 2_evaluator2_l2s_296e5ec8_p2
21/21 JOBDONE, rc 0, 110 min, out tgz md5 2eef069199c333efcfb79582780de5f8 -> jobpool/out/evaluator2/l2s_296e5ec8_p2/
## 2026-11-15T07:21Z DONE 2_evaluator2_l2s_4cf66e0a_p2

## 2026-11-15T07:37Z DONE 5_f7e_fric6_GX011068
RESULT DONE (runtime 273 min, marker C15DONE) at jobpool/out/f7e/fric6_GX011068/; claimed->done.

## 2026-11-15T07:37Z DONE 2_evaluator2_l2s_cd7ea05e_p3
21/21 JOBDONE, rc 0, out tgz md5 2d034122; uploaded jobpool/out/evaluator2/l2s_cd7ea05e_p3/; claimed->done.
## 2026-11-15T08:09:23Z DONE 2_evaluator2_l2s_27f40517_045e4aff_p3
21/21 JOBDONE, rc 0, out tgz md5 19b3bfc46102cf399d28116b9cb84602
## 2026-11-15T08:42Z DONE 2_evaluator2_l2s_27f40517_045e4aff_p2
21/21 JOBDONE, rc 0, tgz md5 6e2f5055, uploaded jobpool/out/evaluator2/l2s_27f40517_045e4aff_p2/.
## 2026-11-15T09:58Z hourly counts
Running 2 (cap 2): 2_evaluator2_l2s_09ff6d75_p1 20/21 JOBDONE, 2_evaluator2_l2s_fe9961e8_p0 18/21. Done this hour: 0. 15-min load 25.4.
## 2026-11-15T10:14Z DONE 2_evaluator2_l2s_fe9961e8_p0
21/21 JOBDONE, rc 0, 84 min, tgz md5 21a3a948; out/evaluator2/l2s_fe9961e8_p0/

## 2026-11-15T10:30:37Z DONE 2_evaluator2_l2s_09ff6d75_p1
21/21 JOBDONE, rc 0, 133 min, tgz 0a88a064 -> jobpool/out/evaluator2/l2s_09ff6d75_p1/
## 2026-11-15T11:02:20Z DONE 2_evaluator2_l2s_482c953e_p3
21/21 JOBDONE, rc=0, 39 min, tgz 09fbcd5d, out/evaluator2/l2s_482c953e_p3/

## 2026-11-15T12:20:19Z DONE 2_evaluator2_l2s_82cf3ed5_p0
21/21 JOBDONE, rc 0, ~91 min, tgz ee7e25a3 -> jobpool/out/evaluator2/l2s_82cf3ed5_p0/

## 2026-11-15T12:37Z DONE 2_evaluator2_l2s_82cf3ed5_p2
21/21 JOBDONE, tgz 5aa439b0, uploaded out/evaluator2/l2s_82cf3ed5_p2/, claimed->done.
