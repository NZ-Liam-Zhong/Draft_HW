# RESULT 5_l2c_l2c_slide_1e5ec8_g3_1e1151
runner: rss-pool-s12 (pool_runner.sh, no LLM)
status: OK
rc: setup=0 run=0 output=0 timed_out=0 success_test=NA
runtime_s: 2538  start: 2026-11-15T00:47:57Z  end: 2026-11-15T01:30:15Z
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
start 2026-11-15T00:47:58Z host rss-pool-s12 load 22.94 job l2c_slide_1e5ec8_g3_1e1151 sid egoinfinity__Video_ae4dd8ad796f k 3 tk 1e115174b334f51c0acbff0fc7b6ebe4
== g3 00:48:06
# l2c_slide_1e5ec8_g3_1e1151 DONE
host rss-pool-s12  end 2026-11-15T01:29:55Z  runtime 2517 s  sid egoinfinity__Video_ae4dd8ad796f
toolkit l2tk_1e115174b334f51c0acbff0fc7b6ebe4.tgz; key md5s:
6cb7a08e  rss/isaac_doab/doab_eval.py
3a3b8c9e  rss/isaac_doab/level2gap/gap_connector.py
fef2bc75  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
bb1f303d  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
23ca8515  rss/isaac_doab/level2/planner_lib.py
graph workflow.json 269d0ea4
results:
g3 rc=0 fail grasp support_ring: no_grasp: 2563 geometric grasps, all collide: [('start:/root/Objects/tray_top/tray_top_collision_00', 514), ('start:/root/Objects/leg_frame_b/leg_
## output.log tail
job RESULT.md: # l2c_slide_1e5ec8_g3_1e1151 DONE
