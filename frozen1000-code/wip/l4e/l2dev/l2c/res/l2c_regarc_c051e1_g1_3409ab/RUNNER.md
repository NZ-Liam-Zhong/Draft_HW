# RESULT 4_l2c_l2c_regarc_c051e1_g1_3409ab
runner: rss-pool-s15 (pool_runner.sh, no LLM)
status: OK
rc: setup=0 run=0 output=0 timed_out=0 success_test=NA
runtime_s: 334  start: 2026-11-15T04:33:11Z  end: 2026-11-15T04:38:45Z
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
start 2026-11-15T04:33:13Z host rss-pool-s15 load 16.64 job l2c_regarc_c051e1_g1_3409ab sid openaoe__raw_019ff3ee-15da-4166-aea5-8fef2521828b_seg_1__t0000 k 1 tk 3409abc1da51394faa5a4979f1cb5d2b
== g1 04:33:21
# l2c_regarc_c051e1_g1_3409ab DONE
host rss-pool-s15  end 2026-11-15T04:38:35Z  runtime 322 s  sid openaoe__raw_019ff3ee-15da-4166-aea5-8fef2521828b_seg_1__t0000
toolkit l2tk_3409abc1da51394faa5a4979f1cb5d2b.tgz; key md5s:
6cb7a08e  rss/isaac_doab/doab_eval.py
fd38c9ae  rss/isaac_doab/level2gap/gap_connector.py
045e4aff  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
bb1f303d  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
23ca8515  rss/isaac_doab/level2/planner_lib.py
graph workflow.json 46a52fe8
results:
g1 rc=0 fail grasp motherboard_screw: no_grasp: 70 geometric grasps, all collide: [('start:/root/Objects/smartphone/smartphone', 53), ('start:/root/Objects/bit_kit/bit_kit', 17)]
## output.log tail
job RESULT.md: # l2c_regarc_c051e1_g1_3409ab DONE
