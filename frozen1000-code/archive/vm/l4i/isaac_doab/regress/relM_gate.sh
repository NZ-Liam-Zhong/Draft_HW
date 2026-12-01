#!/bin/bash
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relM --record --jobs 2 --only ringpocket_0953fb97,filmplane_c06c7816 > record_relM.log 2>&1
python3 run_suite.py --toolkit ~/rss/isaac_doab_relM --jobs 4 --upload > compare_relM.log 2>&1
echo M_DONE >> compare_relM.log
