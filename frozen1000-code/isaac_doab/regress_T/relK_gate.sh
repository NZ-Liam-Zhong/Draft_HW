#!/bin/bash
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relK --record --jobs 2 --only cavity_7ea35b0d,cavity_7ea35b0d_moved > record_relK2.log 2>&1
python3 run_suite.py --toolkit ~/rss/isaac_doab_relK --jobs 4 --upload > compare_relK.log 2>&1
echo K_DONE >> compare_relK.log
