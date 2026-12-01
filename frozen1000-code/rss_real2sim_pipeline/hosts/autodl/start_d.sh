#!/bin/bash
# Start the RSS batch on AutoDL container D: runner (3 GPUs x 4), feeder, page reaper. Codex reaches the OpenAI API
# through the laptop's reverse tunnel (RSS_CODEX_PROXY); only the agent process gets that proxy.
R=~/rss; PY=$R/robosimstudio/.venv/bin/python; RUN=$R/rss_real2sim_pipeline/runner
export RSS_CODEX_PROXY=http://127.0.0.1:18888
mkdir -p $R/results $R/sources $R/runner/logs
cd $RUN
setsid nohup $PY -u runner.py --gpus 0,1,2 --per-gpu 4 --agents codex --material "" >> $R/runner/batch.out 2>&1 < /dev/null &
sleep 10
setsid nohup $PY -u feeder.py --round 1 --material rigid,granular,flexible --weights 2,1,1 --ready 6 >> $R/runner/feeder.out 2>&1 < /dev/null &
cd $R/runner && (setsid nohup bash reap_pages.sh loop >> reap_pages.out 2>&1 < /dev/null &)
echo "$(date -u +%FT%TZ) started runner (3 GPUs x 4), feeder, reaper on $(hostname)"
