#!/bin/bash
cd ~/rss/isaac_doab/regress
python3 run_suite.py --toolkit ~/rss/isaac_doab_relJ --jobs 4 --upload > compare_relJ2.log 2>&1
echo J_DONE >> compare_relJ2.log
python3 run_suite.py --toolkit ~/rss/isaac_doab_relK --record --jobs 3 --only cavity_7ea35b0d,cavity_7ea35b0d_moved,startspeed_GX011216,ropefam_t0094,unit_collapse,unit_erun_predargs,unit_hproject > record_relK.log 2>&1
echo KREC_DONE >> record_relK.log
