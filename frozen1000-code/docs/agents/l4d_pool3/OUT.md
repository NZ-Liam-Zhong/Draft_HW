## 2026-11-14T19:55:48Z BLOCKED 5_f7e_fric_b: job requires working dir under ~/rss/fixes/ (fixv.py resolves paths relative to it); my brief forbids touching ~/rss/fixes/*. Not claimed, left in queue. Options: (a) authorise pool3 to create only ~/rss/fixes/f7e_pool_fric_b, (b) let another runner/f7e run it. Recommend (a) if allowed.
## 2026-11-14T20:26:41Z BLOCKED 5_f7e_fric_* (14 jobs: 019fdc16, 019fe5b7, 019fe630, 019febea, 58962f95, 61bf74b6, 7ea35b0d, 84d6a129, GX011068, ...): same reason as fric_b — setup must live under ~/rss/fixes/ (fixv.py path resolution), which my brief forbids. Not claimed, left in queue. Same options as before; recommend authorising pool runners to create only ~/rss/fixes/f7e_pool_fric_<id>/ dirs.
## 2026-11-14T20:42:41Z BLOCKED 4_f7e_band_* (5 jobs): run_band.sh work dir is created under ~/rss/fixes/f7e_pool_band/; my brief forbids touching ~/rss/fixes/*. Left in queue.
## 2026-11-14T21:33:16Z DONE 4_film_fr019fd5ca_c90c
## 2026-11-14T21:33:16Z DONE 3_l2op_l2_caryx__EM1-0310_g1_1405ed
## 2026-11-14T21:33:16Z DONE 4_film_volbind_05514d1583185e1714642c80_9f070a
## 2026-11-14T21:50:11Z DONE 4_film_volbind_pool_a
## 2026-11-14T21:50:11Z DONE 3_l2op_l2_egoinfinity__Video_0def6b123f6c_g5_d4e9fc
## 2026-11-14T21:50:11Z DONE 5_film_crease_d79c4c63a6a3f2f330bca223_9f070a
## 2026-11-14T22:07:02Z DONE 4_tri1_rodplug2_cmp00
## 2026-11-14T22:23:58Z DONE 4_tri1_rodplug2_cmp02
10/10 PASS. Uploaded to out/tri1/rodplug2_cmp02/.
## 2026-11-14T22:23:58Z DONE 4_tri1_rodplug2_cmp03
10/12 PASS. eval_1__0e4b68eb71d54302b98ad51141db9f58 FAILS on both base and dev: mechanism_state=unplugged, 4/5 checks. Uploaded to out/tri1/rodplug2_cmp03/.
## 2026-11-14T22:40:19Z BLOCKED 5_film_crease_2a27ec3f194_seg_2__t0155_1aa097: filmjob refused (not run): shared usd_export md5 cb476c1d != toolkit c3dacc18 (exporter on rss-fix-l4d changed/stale vs toolkit 1aa097). Moved to done/FAILED_. Further film crease/volbind jobs will fail the same way here until the exporter/toolkit match; I won't claim film jobs until told.
## 2026-11-14T22:56:53Z DONE 3_l2op_l2_egoinfinity__Video_1ddaa6de304d_g2_d4e9fc
## 2026-11-14T22:56:53Z DONE 3_l2op_l2_egoinfinity__GX011217_c9e32b10c848_g0_177d81
## 2026-11-14T23:13:10Z DONE 3_tri1_gateU2_cmp04
## 2026-11-14T23:44:45Z DONE 6_l2op_l2_caryx__EM1-0721_all_1405ed
## 2026-11-14T23:44:45Z DONE 5_l2b_l2b_base_2b914c_g0_340c8a
## 2026-11-15T00:01:37Z DONE 6_l2op_l2_caryx__EM1-0713_all_1405ed
## 2026-11-15T00:01:37Z DONE 4_f7c_f7cts01
## 2026-11-15T00:01:37Z DONE 4_f7c_f7cts02
## 2026-11-15T00:17:07Z DONE 5_l2c_l2c_bagdiag_3a7b1e_g0_5e7c00
## 2026-11-15T00:17:07Z DONE 5_l2c_l2c_bagdiag_c39f94_g2_5e7c00
## 2026-11-15T00:48:17Z DONE 5_evaluator2_l2s_1c1af7d5_p0

## 2026-11-15T01:52:18Z DONE 5_f7c_f7cfc32

## 2026-11-15T02:23:16Z DONE 5_evaluator2_l2s_1c1af7d5_p2
rc=0, 7885 s, 21/21 JOBDONE, out tgz 7bdf8c08 -> out/evaluator2/l2s_1c1af7d5_p2/
## 2026-11-15T02:39:43Z DONE 5_f7c_f7cfc07
## 2026-11-15T02:56:40Z DONE 5_evaluator2_l2s_98f622bb_p2
rc=0, 5262 s, 21/21 JOBDONE; out tgz md5 fc7274da in out/evaluator2/l2s_98f622bb_p2/.
## 2026-11-15T03:12:42Z DONE 6_l2op_l2_caryx__EM1-0310_all_340c8a
## 2026-11-15T04:15:10Z DONE 4_l2d_l2d_bagfit3_80ed84_g12_308dc6
## 2026-11-15T04:31:47Z DONE 4_l2a_l2a_bag1_722ffb_g9_3d7456
## 2026-11-15T04:31:47Z DONE 4_l2b_l2b_g6_44101d_g0_498ae4
## 2026-11-15T04:48:05Z DONE 4_l2b_l2b_g6_44101d_g1_498ae4

## 2026-11-15T05:04:03Z DONE 5_f7c_f7cfc20c
## 2026-11-15T05:20:06Z DONE 4_l2c_l2c_regarc_8f13a9_g2_3409ab
## 2026-11-15T05:51:17Z DONE 6_l2op_l2_egoinfinity__GX011141_255317012516_all_340c8a
## 2026-11-15T06:07Z DONE 6_l2op_l2_egoinfinity__GX011151_98f66b98c340_all_340c8a
## 2026-11-15T06:35:45Z DONE 2_evaluator2_l2s_4cf66e0a_p0
## 2026-11-15T06:35:45Z DONE 2_evaluator2_l2s_4cf66e0a_p3
## 2026-11-15T06:52Z DONE 2_evaluator2_l2s_4cf66e0a_p1
## 2026-11-15T08:22:36Z DONE 2_evaluator2_l2s_27f40517_045e4aff_p0
rc=0, 4668 s, 21/21 JOBDONE; out/evaluator2/l2s_27f40517_045e4aff_p0/ (out tgz 1c5f7f1b).

## 2026-11-15T08:54:23Z DONE 2_evaluator2_l2s_27f40517_045e4aff_p1
rc=0, 6650 s, 21/21 JOBDONE, out tgz 5e0e0672 -> out/evaluator2/l2s_27f40517_045e4aff_p1/

## 2026-11-15T09:40:30Z DONE 2_evaluator2_l2s_09ff6d75_p2
rc=0, 3985 s, 21/21 JOBDONE, out tgz 6fd351f1 -> out/evaluator2/l2s_09ff6d75_p2/
## 2026-11-15T10:58:17Z DONE 2_evaluator2_l2s_fe9961e8_p1
rc=0, 21/21 JOBDONE, 6480 s; out/evaluator2/l2s_fe9961e8_p1/ (tgz md5 4c6eecb3)
## 2026-11-15T11:14:31Z DONE 2_evaluator2_l2s_482c953e_p2
## 2026-11-15T12:01:08Z DONE 2_evaluator2_l2s_ee49720b_p0
rc=0, 2635 s, 24/24 JOBDONE, out tgz 03be3a01; uploaded to out/evaluator2/l2s_ee49720b_p0/, job moved to done/.

## 2026-11-15T12:47:35Z DONE 2_evaluator2_l2s_82cf3ed5_p1
