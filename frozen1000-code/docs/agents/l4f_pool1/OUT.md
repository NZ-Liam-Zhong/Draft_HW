## 2026-11-14T19:56:10Z BLOCKED 5_f7e_fric_b: spec requires setup under ~/rss/fixes/f7e_pool_fric_b, but my brief forbids touching ~/rss/fixes/*. Not claimed, left in queue. Options: (a) allow pool1 to create/use only ~/rss/fixes/f7e_pool_fric_b (recommended; fixv.py needs that location), (b) leave it for another runner.

## 2026-11-14T20:27:19Z DONE 2_l2op_stickyA
rc 0, 5/5 run.out JOBDONE, runtime 19:36:37Z-20:18:15Z. Out: gs://rss-frozen1000-sync/jobpool/out/l2op/stickyA/ (tgz md5 dee98bcb, RESULT.md, 5 run.out). Spec moved to done/.

## 2026-11-14T20:27:19Z BLOCKED 5_f7e_fric_* (9 per-scene jobs: 019fdc16, 019fe5b7, 019fe630, 019febea, 58962f95, 61bf74b6, 7ea35b0d, 84d6a129, GX011068, ...): same as fric_b, setup must live under ~/rss/fixes/ which my brief forbids. Not claimed. Need inbox OK to use ~/rss/fixes/f7e_pool_fric_* (recommend: allow, it's a fresh own-named dir) or a spec with a different work dir.

## 2026-11-14T20:42:42Z BLOCKED 4_f7e_band_* (5 jobs: 1873b5fd, 347354e9, 8752272d, 8b05e381, d0f27295): run_band.sh creates its work dir under ~/rss/fixes/f7e_pool_band/ (fixv.py requirement), which my brief forbids. Not claimed. Same decision as fric: inbox OK to write ~/rss/fixes/f7e_pool_* (recommend allow) or respec. crease_pool_b still running (fleet PID 4006408, 64 min).
## 2026-11-14T21:00:30Z pool1 count: running 5 (crease_pool_b, 2x 3_l2op_l2_egoinfinity, 5_f7d_l1dev3_a/b), done 1, blocked f7e_band/fric (still awaiting OK for ~/rss/fixes/f7e_pool_*)

## 2026-11-14T21:18:14Z DONE 5_f7d_l1dev3_a
## 2026-11-14T21:18:14Z DONE 5_f7d_l1dev3_b
## 2026-11-14T21:18:14Z status pool1
Running: l2 egoinfinity g5 + g2, crease_pool_b fleet, and 2 newly claimed volbind jobs (f4b543dd, GX011127). GPU nearly full, so no more Isaac claims for now. 5_f7e_fric_* still BLOCKED (they need ~/rss/fixes).
## 2026-11-14T21:33:58Z DONE 3_l2op_l2_egoinfinity__Video_0def6b123f6c_g5_1405ed
## 2026-11-14T21:33:58Z DONE 4_film_volbind_f4b543dd83b519b8462f6d53_9f070a
## 2026-11-14T21:33:58Z DONE 4_film_volbind_y__GX011127_cac55dfd2113_9f070a
## 2026-11-14T21:54:11Z DONE 5_film_crease_-81e6-c162f4455224_seg_2_9f070a
## 2026-11-14T21:54:11Z DONE 5_film_crease_-85d3-6c34d2ccd4ef_seg_1_9f070a
## 2026-11-14T21:54:11Z f7e jobs unblocked
Revised f7ejob.sh (014e9579) writes only ~/rss/pool/<job>/; packages mention ~/rss/fixes only in comments. Claimed + started band3_1873b5fd, band3_347354e9, band3_8752272d. Also started 4_tri1_rodplug2_cmp01 (tgz af578ef1 ok). fric jobs will follow as slots free.
## 2026-11-14T22:10:02Z DONE 3_l2op_l2_egoinfinity__Video_1ddaa6de304d_g2_1405ed
## 2026-11-14T22:10:02Z DONE 4_f7e_band3_1873b5fd
## 2026-11-14T22:10:02Z DONE 4_f7e_band3_347354e9
## 2026-11-14T22:10:02Z DONE 4_f7e_band3_8752272d
## 2026-11-14T22:10:02Z DONE 4_tri1_rodplug2_cmp01
## 2026-11-14T22:10:02Z DONE 5_film_crease_pool_b
## 2026-11-14T22:12:39Z DONE 4_tri1_rodplug2_cmp04
## 2026-11-14T22:12:44Z DONE 4_tri1_rodplug2_cmp05
## 2026-11-14T22:34:26Z DONE 5_film_crease_9204b7884c5_seg_1__t0065_1aa097
## 2026-11-14T22:34:26Z DONE 5_film_crease_94272a03591_seg_3__t0088_1aa097

## 2026-11-14T23:06:41Z DONE 3_tri1_gateU_cmp01
RESULT DONE, 5 scenes 5/5 PASS, runtime 57s, host rss-fix-l4f.
## 2026-11-14T23:23:02Z DONE 6_l2op_l2_caryx__EM1-0699_all_1405ed

## 2026-11-14T23:39:06Z DONE 4_l2d_l2d_base_5d700e_g0_340c8a
## 2026-11-14T23:39:06Z DONE 6_l2op_l2_openaoe__raw_019fd53a-7188-42a5-b58d-d98a5f08594b_seg_1__t0201_all_1405ed
## 2026-11-14T23:55:46Z DONE 4_film_live_y__GX011151_98f66b98c340_a0472f
## 2026-11-15T00:12:45Z pool1 count: running 6 (2 caryx/egoinfinity/openaoe l2op x3, l1g68c, l2d pin2, film live -81e6 seg_2); done this run ~27; no blocked

## 2026-11-15T00:28:14Z DONE 4_l2d_l2d_pin2_5d700e_g0_db26e8
RESULT DONE (g0 rc=0; physics fail pencil_01 slipped = result)

## 2026-11-15T00:28:14Z DONE 5_film_live_-81e6-c162f4455224_seg_2_a0472f
RESULT DONE (marker ACCEPTED)

## 2026-11-15T01:00:20Z DONE 5_f7d_l1g68c
RESULT DONE, runtime 5509s, out/f7d/l1g68c/

## 2026-11-15T01:15:38Z DONE 6_l2op_l2_openaoe__raw_019fd53e-b2d7-4ccf-8b9e-db8548486bac_seg_1_all_1405ed

## 2026-11-15T01:32:44Z DONE 5_evaluator2_l2s_1c1af7d5_p3
## 2026-11-15T01:32:44Z DONE 4_l2a_l2a_base2_477d2a_g0_340c8a
## 2026-11-15T02:06:01Z DONE 6_l2op_l2_caryx__EM1-0697_all_1405ed
## 2026-11-15T02:06:01Z DONE 4_film_live_2f8c117662d_83c657f7aed5_a0472f
## 2026-11-15T02:06:01Z DONE 6_film_live_04e64a178c4f947fe62b805f_8cb673
## 2026-11-15T02:06:01Z DONE 6_film_live_-830a-799ed571099d_seg_2_8cb673

## 2026-11-15T02:24:04Z DONE 4_l2d_l2d_v4sd_eca70b_g0_f7c616
## 2026-11-15T02:24:04Z DONE 6_film_live_-84d7-66d93bf6d379_seg_4_8cb673

## 2026-11-15T02:57:15Z DONE 4_l2a_l2a_bic1_5a2f35_g4_d7fcfa
- RESULT DONE (g4 rc=0, runtime 1281 s; outcome: no collision-free gripper path). Moved to done/.
- Note: claimed/<job>.md.lock contained rss-pool-s12, not pool1 (my queue locks were pool1, run was on this host). I removed that lock with the move before noticing. If s12 also ran this job, its result may duplicate mine.
## 2026-11-15T03:12:40Z DONE 6_film_live_3818f6659e0_seg_1__t0000_67b29e

## 2026-11-15T03:28:45Z DONE 6_l2op_l2_egoinfinity__Video_91d7dab0ff26_all_1405ed
RESULT DONE (out/l2op/l2_egoinfinity__Video_91d7dab0ff26_all_1405ed/).
## 2026-11-15T03:45:12Z DONE 6_film_live_-8401-5878b5e226b9_seg_2_8cb673
## 2026-11-15T03:45:12Z DONE 6_film_live_-85ba-1cefebc29c6e_seg_6_67b29e
## 2026-11-15T03:45:12Z DONE 5_film_livefull_cc7a4be5b1c1e3b33fde2d6d_67b29e
## 2026-11-15T03:45:12Z DONE 4_l2d_l2d_base_5d700e_g18_340c8a
## 2026-11-15T04:02:16Z DONE 6_film_live_0221485c8bc43f6dcdff2ad4_8cb673
## 2026-11-15T04:02:16Z DONE 6_film_live_-8889-36e4b3a95cfd_seg_4_67b29e
## 2026-11-15T04:02:16Z DONE 4_l2a_l2a_v4c_4486ab_g1_987cdf
## 2026-11-15T04:02:16Z DONE 4_l2c_l2c_arc_595c1f_g0_3409ab
## 2026-11-15T04:20:34Z DONE 5_l2b_l2b_all5_02cc60_g0_c8225a
## 2026-11-15T04:21:38Z hourly: 4 running (f7cfc13s, fric6_84d6a129, l2c arc g1, film live GX011422); 1 DONE this session

## 2026-11-15T04:37:30Z DONE 5_f7c_f7cfc13s

## 2026-11-15T04:37:30Z DONE 4_l2c_l2c_arc_595c1f_g1_3409ab

## 2026-11-15T04:37:30Z DONE 4_film_live_y__GX011422_31cbe13196e7_8cb673

## 2026-11-15T06:06:24Z DONE 5_f7e_fric6_84d6a129

## 2026-11-15T06:06:24Z DONE 2_evaluator2_l2s_296e5ec8_p0
rc0, 21/21 JOBDONE, 5037 s
## 2026-11-15T06:22:13Z DONE 2_evaluator2_l2s_296e5ec8_p1
rc0, 21/21 JOBDONE, 5228s; out/evaluator2/l2s_296e5ec8_p1/

## 2026-11-15T08:08:29Z DONE 2_evaluator2_l2s_cd7ea05e_p0
rc0, 21/21 JOBDONE, 5384s; out/evaluator2/l2s_cd7ea05e_p0/ (out tgz 6252deec).

## 2026-11-15T08:08:29Z DONE 2_evaluator2_l2s_cd7ea05e_p2
rc0, 21/21 JOBDONE, 4509s; out/evaluator2/l2s_cd7ea05e_p2/ (out tgz e8b4a250).
## 2026-11-15T08:24:28Z DONE 2_evaluator2_l2s_cd7ea05e_p1

## 2026-11-15T08:56:42Z DONE 2_evaluator2_l2s_09ff6d75_p3
## 2026-11-15T09:12:33Z DONE 2_evaluator2_l2s_09ff6d75_p0

## 2026-11-15T09:45:19Z DONE 2_evaluator2_l2s_fe9961e8_p3
rc0, 21/21 JOBDONE, 1670s; out.tgz ad7b8c5b + RESULT.md in out/evaluator2/l2s_fe9961e8_p3/; moved to done/.
## 2026-11-15T10:01:05Z DONE 2_evaluator2_l2s_fe9961e8_p2

## 2026-11-15T11:06:40Z DONE 2_evaluator2_l2s_482c953e_p0
rc0, 21/21 JOBDONE, 3970s; out.tgz+RESULT.md in out/evaluator2/l2s_482c953e_p0/.

## 2026-11-15T11:53:46Z DONE 2_evaluator2_l2s_82cf3ed5_p3
rc=0, 21/21 JOBDONE, 1990s. out/evaluator2/l2s_82cf3ed5_p3/ (out tgz 86399139). Claimed 2_evaluator2_l2s_ee49720b_p1 (no Runner: bash; 15-min load 13.4).

## 2026-11-15T12:10:02Z DONE 2_evaluator2_l2s_482c953e_p1
rc0, 21/21 JOBDONE, 7399s; out.tgz+RESULT.md -> out/evaluator2/l2s_482c953e_p1/, moved to done/.

## 2026-11-15T13:59:07Z DONE 2_evaluator2_l2s_ee49720b_p1
rc0, 24/24 JOBDONE, 6554s; out.tgz+RESULT.md in out/evaluator2/l2s_ee49720b_p1/.
