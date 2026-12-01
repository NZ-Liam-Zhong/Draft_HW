#!/bin/bash
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relL --record --jobs 1 --only region_9b0e9e45 > record_relL.log 2>&1
python3 run_suite.py --toolkit ~/rss/isaac_doab_relL --jobs 4 --upload > compare_relL.log 2>&1
echo L_DONE >> compare_relL.log
