#!/bin/bash
# Mechanism retrofits on container C (as rss): delivered twins get the joins their task operates. C has no RTX, so the
# page renders with the tiled (colliders-only) renderer -- enough for a retrofit, which changes physics, not looks.
# usage: start_retro_c.sh <retrofit.csv> <gpus> <per-gpu>
T=/home/rss/retro; RUN=$T/rss_real2sim_pipeline/runner; PY=$T/robosimstudio/.venv/bin/python
export RSS_ROOT=$T RSS_CODEX_PROXY=http://127.0.0.1:18888 RSS_EXTERNAL_SANDBOX=1 TMPDIR=/home/rss/tmp ROBOSIMSTUDIO_RENDERER=tiled
cd $RUN
setsid nohup $PY -u runner.py --retrofit $1 --gpus $2 --per-gpu $3 --agents codex --port-base 8400 >> $T/runner/retrofits.out 2>&1 < /dev/null &
echo "started retrofit runner on C: $1, gpus $2 x $3"
