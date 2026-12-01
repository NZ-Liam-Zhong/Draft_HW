#!/bin/bash
# Stage-1 (snap/join) test on D, beside the batch: its own root on the local disk, 1 build + 1 retrofit slot per GPU.
T=/home/rss/s1/root; RUN=$T/rss_real2sim_pipeline/runner; PY=$T/robosimstudio/.venv/bin/python
export RSS_ROOT=$T RSS_CODEX_PROXY=http://127.0.0.1:18888 RSS_EXTERNAL_SANDBOX=1 TMPDIR=/home/rss/tmp
cd $RUN
setsid nohup $PY -u runner.py --queue $T/test_queue.csv --gpus 0,1,2 --per-gpu 1 --agents codex --material "" --port-base 8200 --no-retries >> $T/runner/builds.out 2>&1 < /dev/null &
sleep 5
setsid nohup $PY -u runner.py --retrofit $T/retrofit_test.csv --gpus 0,1,2 --per-gpu 1 --agents codex --port-base 8210 >> $T/runner/retrofits.out 2>&1 < /dev/null &
echo "started stage-1 test runners"
