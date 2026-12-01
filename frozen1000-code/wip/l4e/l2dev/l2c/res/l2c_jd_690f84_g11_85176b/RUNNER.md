# RESULT 4_l2c_l2c_jd_690f84_g11_85176b
runner: rss-pool-s7 (pool_runner.sh, no LLM)
status: OK
rc: setup=0 run=0 output=0 timed_out=0 success_test=NA
runtime_s: 574  start: 2026-11-15T04:36:57Z  end: 2026-11-15T04:46:31Z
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
start 2026-11-15T04:36:59Z host rss-pool-s7 load 14.75 job l2c_jd_690f84_g11_85176b sid egoinfinity__16a5a5c9-9ca8-48b0-b596-b709df7b04e1_9def210fcdb1 k 11 tk 85176bea04bdf700915cfa76d94906a2
== g11 04:37:06
# l2c_jd_690f84_g11_85176b DONE
host rss-pool-s7  end 2026-11-15T04:46:19Z  runtime 560 s  sid egoinfinity__16a5a5c9-9ca8-48b0-b596-b709df7b04e1_9def210fcdb1
toolkit l2tk_85176bea04bdf700915cfa76d94906a2.tgz; key md5s:
6cb7a08e  rss/isaac_doab/doab_eval.py
776046fa  rss/isaac_doab/level2gap/gap_connector.py
2852c47f  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
bb1f303d  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
23ca8515  rss/isaac_doab/level2/planner_lib.py
graph workflow.json 3fd9dbcf
results:
g11 rc=0 fail primitive hinge hinge_right: no_engage: arc: no clear path to a vert push pose at value -0.0050; then: push face blocked and no clear pinch grasp on the far edge
## output.log tail
job RESULT.md: # l2c_jd_690f84_g11_85176b DONE
