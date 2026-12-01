#!/bin/bash
# evaluator 2: level1 suite with robosimstudio mechanisms.py 77b6aeb3 (f7d, base 2c71e835) via an isolated HOME whose
# rss/robosimstudio has the changed library copy (+ PYTHONPATH). Toolkit = live copy ~/rss/isaac_doab_libgate. No upload.
G=~/rss/ev2_libgate; FH=$G/home; C=$FH/rss/robosimstudio
[ "$(md5sum < $C/robosimstudio/core/mechanisms.py | cut -c1-8)" = 77b6aeb3 ] || { echo "WRONG LIB" > $G/compare_lib.log; exit 1; }
touch ~/rss/doab_level2gap/HOLD
while pgrep -f "level2gap/[r]un_gap.py" >/dev/null; do sleep 30; done
touch $G/start.stamp
cd ~/rss/isaac_doab/regress
HOME=$FH PYTHONPATH=$C python3 run_suite.py --toolkit ~/rss/isaac_doab_libgate --jobs 3 > $G/compare_lib.log 2>&1
echo GATE_DONE rc=$? >> $G/compare_lib.log
rm -f ~/rss/doab_level2gap/HOLD
# proof the copy was used: copy pyc newer than start; real library pyc not rewritten
echo "copy_pyc_new $(find $C/robosimstudio/core/__pycache__ -name "mechanisms*.pyc" -newer $G/start.stamp | wc -l) real_pyc_new $(find ~/rss/robosimstudio/robosimstudio/core/__pycache__ -name "mechanisms*.pyc" -newer $G/start.stamp 2>/dev/null | wc -l)" >> $G/compare_lib.log
