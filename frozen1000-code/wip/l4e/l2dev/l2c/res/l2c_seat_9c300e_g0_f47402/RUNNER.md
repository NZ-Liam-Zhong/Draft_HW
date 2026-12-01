# RESULT 5_l2c_l2c_seat_9c300e_g0_f47402
runner: rss-pool-s3 (pool_runner.sh, no LLM)
status: OK
rc: setup=0 run=0 output=0 timed_out=0 success_test=NA
runtime_s: 649  start: 2026-11-15T01:22:58Z  end: 2026-11-15T01:33:47Z
## input md5s (job dir, depth 1)
## live toolkit md5s on runner
6cb7a08e isaac_doab/doab_eval.py
a4b32b18 isaac_doab/level1.py
dd087855 isaac_doab/twin_info.py
85838bd0 isaac_doab/measure_start.py
bb1f303d isaac_doab/level2/level2.py
10991b7b isaac_doab/level2/mech_runtime.py
d51572a8 isaac_doab/level2/planner.py
23ca8515 isaac_doab/level2/planner_lib.py
cde58177 isaac_doab/level2/primitives.py
475e19ab isaac_doab/level2/gripper.py
89cc6957 robosimstudio/robosimstudio/scene/mechanisms.py
2c71e835 robosimstudio/robosimstudio/core/mechanisms.py
b0910651 robosimstudio/robosimstudio/scene/entity.py
9aed5862 robosimstudio/robosimstudio/domains/rigid/entity.py
fd38c9ae isaac_doab/level2gap/gap_connector.py
2852c47f isaac_doab/level2gap/mech_prims.py
2050b47e isaac_doab/level2gap/run_gap.py
94d2e1e6 isaac_doab/level2gap/batch_gap.py
## anomalies
## run.log tail
start 2026-11-15T01:23:00Z host rss-pool-s3 load 25.53 job l2c_seat_9c300e_g0_f47402 sid egoinfinity__GX011319_8c567b0a34bc k 0 tk f474021e73e004dd4d8488fa217ff8b5
== g0 01:23:08
# l2c_seat_9c300e_g0_f47402 DONE
host rss-pool-s3  end 2026-11-15T01:33:35Z  runtime 635 s  sid egoinfinity__GX011319_8c567b0a34bc
toolkit l2tk_f474021e73e004dd4d8488fa217ff8b5.tgz; key md5s:
6cb7a08e  rss/isaac_doab/doab_eval.py
fd38c9ae  rss/isaac_doab/level2gap/gap_connector.py
2852c47f  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
bb1f303d  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
23ca8515  rss/isaac_doab/level2/planner_lib.py
graph workflow.json 9c94904e
results:
g0 rc=0 fail primitive mechanism check 0: no_engage: no clear path to the press pose
## output.log tail
job RESULT.md: # l2c_seat_9c300e_g0_f47402 DONE
