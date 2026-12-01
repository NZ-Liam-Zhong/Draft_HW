# RESULT 4_l2c_l2c_regbase_8f13a9_g2_340c8a
runner: rss-pool-s9 (pool_runner.sh, no LLM)
status: FAILED
rc: setup=0 run=2 output=1 timed_out=0 success_test=NA
runtime_s: 19  start: 2026-11-15T03:51:40Z  end: 2026-11-15T03:51:59Z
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
start 2026-11-15T03:51:42Z host rss-pool-s9 load 0.92 job l2c_regbase_8f13a9_g2_340c8a sid egoinfinity__Video_1ddaa6de304d k 2 tk 340c8a78b07b2bc8bc5e460926c5951d
Terminated
FAILED: toolkit l2tk_340c8a78b07b2bc8bc5e460926c5951d.tgz not in gs://rss-frozen1000-sync/jobpool/inputs/l2c/toolkit
## output.log tail
job RESULT.md: # l2c_regbase_8f13a9_g2_340c8a FAILED
