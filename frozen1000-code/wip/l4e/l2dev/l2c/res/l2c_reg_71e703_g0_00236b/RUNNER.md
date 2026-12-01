# RESULT 4_l2c_l2c_reg_71e703_g0_00236b
runner: rss-pool-s10 (pool_runner.sh, no LLM)
status: OK
rc: setup=0 run=0 output=0 timed_out=0 success_test=NA
runtime_s: 694  start: 2026-11-15T03:05:26Z  end: 2026-11-15T03:17:00Z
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
start 2026-11-15T03:05:28Z host rss-pool-s10 load 19.11 job l2c_reg_71e703_g0_00236b sid egoinfinity__Video_6e83cc115e8b k 0 tk 00236be9b896bfc6185c7eaf2143c2a4
== g0 03:05:36
# l2c_reg_71e703_g0_00236b DONE
host rss-pool-s10  end 2026-11-15T03:16:44Z  runtime 676 s  sid egoinfinity__Video_6e83cc115e8b
toolkit l2tk_00236be9b896bfc6185c7eaf2143c2a4.tgz; key md5s:
6cb7a08e  rss/isaac_doab/doab_eval.py
979489bf  rss/isaac_doab/level2gap/gap_connector.py
2852c47f  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
bb1f303d  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
23ca8515  rss/isaac_doab/level2/planner_lib.py
graph workflow.json 49384633
results:
g0 rc=0 fail path paper_stack: no_path: no Level 1 goal pose; no free spot satisfying containment >= 0.95 (paper_tray_region) among 165 candidates; target box [np.float64(-0.23),
## output.log tail
job RESULT.md: # l2c_reg_71e703_g0_00236b DONE
