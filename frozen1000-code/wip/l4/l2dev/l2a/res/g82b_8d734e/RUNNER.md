# RESULT 4_l2a_l2a_g82b_8d734e_g1_bd8087
runner: rss-pool-s7 (pool_runner.sh, no LLM)
status: OK
rc: setup=0 run=0 output=0 timed_out=0 success_test=NA
runtime_s: 393  start: 2026-11-15T13:27:10Z  end: 2026-11-15T13:33:43Z
## input md5s (job dir, depth 1)
## live toolkit md5s on runner
3bd43550 isaac_doab/doab_eval.py
91b54a6f isaac_doab/level1.py
dd087855 isaac_doab/twin_info.py
85838bd0 isaac_doab/measure_start.py
1c1af7d5 isaac_doab/level2/level2.py
10991b7b isaac_doab/level2/mech_runtime.py
d51572a8 isaac_doab/level2/planner.py
09ff6d75 isaac_doab/level2/planner_lib.py
cde58177 isaac_doab/level2/primitives.py
475e19ab isaac_doab/level2/gripper.py
89cc6957 robosimstudio/robosimstudio/scene/mechanisms.py
77b6aeb3 robosimstudio/robosimstudio/core/mechanisms.py
b0910651 robosimstudio/robosimstudio/scene/entity.py
9aed5862 robosimstudio/robosimstudio/domains/rigid/entity.py
27f40517 isaac_doab/level2gap/gap_connector.py
045e4aff isaac_doab/level2gap/mech_prims.py
2050b47e isaac_doab/level2gap/run_gap.py
94d2e1e6 isaac_doab/level2gap/batch_gap.py
## anomalies
## run.log tail
start 2026-11-15T13:27:11Z host rss-pool-s7 load 1.82 job l2a_g82b_8d734e_g1_bd8087 sid egoinfinity__1f6dace3620f43c8ad486ff72d380197 k 1 tk bd8087f112cc8bf3ec36fcae83cd887c
graph: template-only from this toolkit's author.py
== g1 13:27:19
# l2a_g82b_8d734e_g1_bd8087 DONE
host rss-pool-s7  end 2026-11-15T13:33:31Z  runtime 380 s  sid egoinfinity__1f6dace3620f43c8ad486ff72d380197
toolkit l2tk_bd8087f112cc8bf3ec36fcae83cd887c.tgz; key md5s:
3bd43550  rss/isaac_doab/doab_eval.py
d678cae5  rss/isaac_doab/level2gap/gap_connector.py
48a94a73  rss/isaac_doab/level2gap/mech_prims.py
2050b47e  rss/isaac_doab/level2gap/run_gap.py
1c1af7d5  rss/isaac_doab/level2/level2.py
10991b7b  rss/isaac_doab/level2/mech_runtime.py
09ff6d75  rss/isaac_doab/level2/planner_lib.py
graph workflow.json 3253e633
results:
g1 rc=0 relaxed guard guard:palm_contact: palm (kinematic) touched scene bodies at t=15.052s: /root/Objects/charger_cable_edge_body_3/charger_cable_edge_capsule_3, /root/Objects/char
## output.log tail
job RESULT.md: # l2a_g82b_8d734e_g1_bd8087 DONE
