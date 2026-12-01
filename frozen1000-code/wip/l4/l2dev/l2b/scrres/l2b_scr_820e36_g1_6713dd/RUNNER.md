# RESULT 4_l2b_l2b_scr_820e36_g1_6713dd
runner: rss-pool-s5 (pool_runner.sh, no LLM)
status: OK
rc: setup=0 run=0 output=0 timed_out=0 success_test=NA
runtime_s: 769  start: 2026-11-15T07:46:49Z  end: 2026-11-15T07:59:38Z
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
77b6aeb3 robosimstudio/robosimstudio/core/mechanisms.py
b0910651 robosimstudio/robosimstudio/scene/entity.py
9aed5862 robosimstudio/robosimstudio/domains/rigid/entity.py
fd38c9ae isaac_doab/level2gap/gap_connector.py
2852c47f isaac_doab/level2gap/mech_prims.py
2050b47e isaac_doab/level2gap/run_gap.py
94d2e1e6 isaac_doab/level2gap/batch_gap.py
## anomalies
## run.log tail
start 2026-11-15T07:46:50Z host rss-pool-s5 load 19.71 job l2b_scr_820e36_g1_6713dd sid openaoe__raw_019fe636-c201-4815-95a5-f7261ebc3822_seg_1__t0000 k 1 tk 6713dd39cc3667a35cc545a48bebf323
== g1 07:46:57
# l2b_scr_820e36_g1_6713dd DONE
host rss-pool-s5  end 2026-11-15T07:59:29Z  runtime 759 s  sid openaoe__raw_019fe636-c201-4815-95a5-f7261ebc3822_seg_1__t0000
toolkit l2tk_6713dd39cc3667a35cc545a48bebf323.tgz; key md5s:
3bd43550  rss/isaac_doab/doab_eval.py
23d6fdee  rss/isaac_doab/level2gap/gap_connector.py
2852c47f  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
1c1af7d5  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
23ca8515  rss/isaac_doab/level2/planner_lib.py
graph workflow.json 4d6cbe69
results:
g1 rc=0 fail grasp screw_05: no_grasp: 268 geometric grasps, all collide: [('start:/root/Objects/chassis/chassis_collision_00', 136), ('start:/root/Objects/chassis/chassis_collisi
## output.log tail
job RESULT.md: # l2b_scr_820e36_g1_6713dd DONE
