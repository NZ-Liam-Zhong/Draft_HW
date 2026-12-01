#!/bin/bash
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relL --record --jobs 2 --only ringpocket_0953fb97,ringpocket_0953fb97_out > record_relL2.log 2>&1
python3 run_suite.py --toolkit ~/rss/isaac_doab_relL --jobs 4 --upload > compare_relL.log 2>&1
echo L_DONE >> compare_relL.log
