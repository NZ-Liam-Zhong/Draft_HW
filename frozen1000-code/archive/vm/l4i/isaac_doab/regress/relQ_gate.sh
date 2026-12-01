#!/bin/bash
# evaluator 2: Release Q full gate (P + pocket detail + reap; crease level1; mech_runtime 10991b7b)
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relQ --jobs 3 --upload > compare_relQ.log 2>&1
echo GATE_DONE rc=$? >> compare_relQ.log
