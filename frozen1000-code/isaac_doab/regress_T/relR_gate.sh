#!/bin/bash
# evaluator 2: Release R full gate (level1 volbind 38e81019)
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relR --jobs 3 --upload > compare_relR.log 2>&1
echo GATE_DONE rc=$? >> compare_relR.log
