#!/bin/bash
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
export NVM_DIR=$HOME/.nvm; . $NVM_DIR/nvm.sh >/dev/null; nvm use 22.23.4 >/dev/null
mkdir -p $R/results $R/sources $R/runner/logs
cd $RUN
setsid nohup $PY -u runner.py --gpus 0,1 --per-gpu 2 --agents codex --material "" >> $R/runner/batch.out 2>&1 < /dev/null &
sleep 10
setsid nohup $PY -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 2 >> $R/runner/feeder.out 2>&1 < /dev/null &
echo "$(date -u +%FT%TZ) started runner (2/GPU) and feeder on $(hostname)"
