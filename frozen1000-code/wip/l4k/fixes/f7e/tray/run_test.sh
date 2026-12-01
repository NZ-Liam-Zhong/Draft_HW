#!/bin/bash
# GX011574 regression test on l4k: live library then fix library (py/ with mpm.py 9382deb7)
cd ~/rss/fixes/f7e/tray; R=$HOME/rss
for v in live fix; do if [ $v = fix ]; then P=$R/fixes/f7e/py:; else P=; fi
 PYTHONPATH=$P$R/robosimstudio:$R/rss_real2sim_pipeline nice ~/rss/robosimstudio/.venv/bin/python test_free_tray_heap.py > test_$v.out 2>&1; echo "$v rc=$?"; tail -3 test_$v.out; done
echo TESTDONE
