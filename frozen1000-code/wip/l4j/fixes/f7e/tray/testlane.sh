#!/bin/bash
# fixer 7e: run the free-tray regression test under the live library, then the private fix
cd ~/rss/fixes/f7e/tray; export TW=$PWD
PYTHONPATH=$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline nice ~/rss/robosimstudio/.venv/bin/python test_free_tray_heap.py > test_live.out 2>&1; echo rc=$? >> test_live.out
PYTHONPATH=$HOME/rss/fixes/f7e/py:$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline nice ~/rss/robosimstudio/.venv/bin/python test_free_tray_heap.py > test_fix.out 2>&1; echo rc=$? >> test_fix.out
