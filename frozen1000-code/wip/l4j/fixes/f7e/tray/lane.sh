#!/bin/bash
# fixer 7e tray lane: lane.sh TAG VARIANT [env...]
cd ~/rss/fixes/f7e/tray; export TW=$PWD PYTHONPATH=${F7E_PY:+$F7E_PY:}$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline
T=$1; V=$2; shift 2
env VARIANT=$V "$@" timeout 1500 nice ~/rss/robosimstudio/.venv/bin/python tray_probe2.py ${SCENE:-tray_scene2.py} > o_$T.log 2>&1; echo rc=$? >> o_$T.log
