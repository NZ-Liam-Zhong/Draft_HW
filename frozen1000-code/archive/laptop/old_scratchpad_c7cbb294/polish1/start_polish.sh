#!/bin/bash
# start_polish.sh <list.csv> <seconds> <port-base>: one fidelity-pass retrofit runner on E GPU 2 (Claude Opus), root /home/rss/polish1
T=/home/rss/polish1; RUN=$T/rss_real2sim_pipeline/runner; PY=$T/robosimstudio/.venv/bin/python
mkdir -p /home/rss/tmp; export TMPDIR=/home/rss/tmp
export RSS_ROOT=$T RSS_CLAUDE_PROXY=http://127.0.0.1:18898 RSS_EXTERNAL_SANDBOX=1 ROBOSIMSTUDIO_RENDERER=tiled
export RSS_CLAUDE_MODEL=claude-opus-5-5 RSS_RETROFIT_SECONDS=$2
export RSS_CLAUDE_KEYS=/home/rss/.claude-rss/k1.env,/home/rss/.claude-rss/k2.env
export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4
export PATH=/home/rss/.claude-cli/bin:/autodl-fs/data/rss/shared/nvm/versions/node/v22.23.4/bin:$PATH
cd $RUN
setsid nohup $PY -u runner.py --retrofit $T/$1 --gpus 2 --per-gpu 1 --agents claude --port-base $3 >> $T/runner/run_$3.out 2>&1 < /dev/null &
echo "started polish runner $1 (pid $!)"
