#!/bin/bash
# One-scene retrofit lane (user-approved 2026-11-06): openaoe 019ff06f seg_3 -- remeshed pickup_ribbon on SuperDex,
# add pickup_ribbon_plug + mechanism_state check, fix ribbon rest drift. Codex on Azure, SHARED code, 1 worker on GPU 2.
T=/home/rss/ribbon1; RUN=$T/rss_real2sim_pipeline/runner; PY=$T/robosimstudio/.venv/bin/python
export RSS_ROOT=$T RSS_CODEX_PROXY=http://127.0.0.1:18888 RSS_EXTERNAL_SANDBOX=1 RSS_REMOTE_EXPORT=1 TMPDIR=/home/rss/tmp
export ROBOSIMSTUDIO_RENDERER=tiled RSS_RETROFIT_SECONDS=3600
export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4
[ -f /home/rss/.codex-rss-azure/azure.env ] && { set -a; . /home/rss/.codex-rss-azure/azure.env; set +a; }
export PATH=/autodl-fs/data/rss/shared/nvm/versions/node/v22.23.4/bin:$PATH
cd $RUN
setsid nohup $PY -u runner.py --retrofit $T/${1:-list.csv} --gpus 2 --per-gpu 1 --agents codex --port-base 9990 >> $T/runner/run.out 2>&1 < /dev/null &
echo started ribbon1 codex
