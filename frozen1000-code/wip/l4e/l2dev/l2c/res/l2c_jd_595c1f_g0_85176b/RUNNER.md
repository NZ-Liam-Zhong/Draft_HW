# RESULT 4_l2c_l2c_jd_595c1f_g0_85176b
runner: rss-pool-s16 (pool_runner.sh, no LLM)
status: FAILED
rc: setup=0 run=0 output=1 timed_out=0 success_test=NA
runtime_s: 544  start: 2026-11-15T04:37:55Z  end: 2026-11-15T04:46:59Z
## input md5s (job dir, depth 1)
## live toolkit md5s on runner
3bd43550 isaac_doab/doab_eval.py
91b54a6f isaac_doab/level1.py
dd087855 isaac_doab/twin_info.py
85838bd0 isaac_doab/measure_start.py
1c1af7d5 isaac_doab/level2/level2.py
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
start 2026-11-15T04:37:57Z host rss-pool-s16 load 18.65 job l2c_jd_595c1f_g0_85176b sid egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec1 k 0 tk 85176bea04bdf700915cfa76d94906a2
== g0 04:38:05
# l2c_jd_595c1f_g0_85176b DONE
host rss-pool-s16  end 2026-11-15T04:46:49Z  runtime 532 s  sid egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec1
toolkit l2tk_85176bea04bdf700915cfa76d94906a2.tgz; key md5s:
6cb7a08e  rss/isaac_doab/doab_eval.py
776046fa  rss/isaac_doab/level2gap/gap_connector.py
2852c47f  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
bb1f303d  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
23ca8515  rss/isaac_doab/level2/planner_lib.py
graph workflow.json c738ee36
results:
g0 rc=0 fail primitive hinge flap_left_hinge: no_engage: arc: no clear path to a tip push pose at value 0.0000; then: push face blocked and no clear pinch grasp on the far edge
Terminated
## output.log tail
job RESULT.md: 
