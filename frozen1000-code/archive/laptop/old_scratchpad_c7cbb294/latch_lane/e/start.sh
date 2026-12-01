#!/bin/bash
# latch1 lane on machine E (user-approved 2026-11-07): rss.latch printer retrofits continued from C (6 of 64 done there),
# Claude agent (Sonnet) instead of Codex (Azure's token limit is used by D and C). Run as rss. Tree: /home/rss/latch1 ->
# /root/autodl-tmp/rss-home/latch1 (E local disk; its robosimstudio is a local symlink farm of the shared checkout with
# its own examples/live/{twins,run}, so twins stay local and apart from the retest runner's). GPU 2 only, ports 8700+
# (the retest runner has GPUs 0,1 and ports 8500+). Needs the laptop Anthropic proxy on E 127.0.0.1:18898.
#   usage: start.sh [list csv, default list_e.csv] [workers, default 2]
T=/home/rss/latch1; RUN=$T/rss_real2sim_pipeline/runner; PY=$T/robosimstudio/.venv/bin/python
mkdir -p /home/rss/tmp; export TMPDIR=/home/rss/tmp
export RSS_ROOT=$T RSS_CLAUDE_PROXY=http://127.0.0.1:18898 RSS_EXTERNAL_SANDBOX=1 ROBOSIMSTUDIO_RENDERER=tiled
export RSS_CLAUDE_MODEL=claude-sonnet-5-5 RSS_RETROFIT_SECONDS=3600
export RSS_CLAUDE_KEYS=/home/rss/.claude-rss/k1.env,/home/rss/.claude-rss/k2.env
export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4
export PATH=/home/rss/.claude-cli/bin:/autodl-fs/data/rss/shared/nvm/versions/node/v22.23.4/bin:$PATH
if pgrep -f "[r]unner.py --retrofit $T/" >/dev/null; then echo "latch1 E runner already running"; exit 1; fi
cd $RUN
setsid nohup $PY -u runner.py --retrofit $T/${1:-list_e.csv} --gpus 2 --per-gpu ${2:-2} --agents claude --port-base 8700 >> $T/runner/run.out 2>&1 < /dev/null &
echo "started latch1 E claude runner (pid $!)"
