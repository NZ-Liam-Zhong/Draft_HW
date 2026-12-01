#!/bin/bash
# evaluator 2: Release P full gate (hull film)
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relO --jobs 3 --upload > compare_relO.log 2>&1
echo GATE_DONE rc=$? >> compare_relO.log
