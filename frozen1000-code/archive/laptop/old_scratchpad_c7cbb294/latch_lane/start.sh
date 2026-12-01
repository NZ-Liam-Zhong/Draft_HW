#!/bin/bash
# latch1 lane (user-approved 2026-11-06): add rss.latch (printer electronic state) to the delivered printer/copier
# scenes (scene-maker feedback, category screen, cohort rss; 64 rows). Codex on Azure, SHARED code, ONE worker on
# GPU 2 (the Azure TPM limit is shared with D's 6 and C's 2 creation workers). Retrofit window: the runner's 1800 s.
T=/home/rss/latch1; RUN=$T/rss_real2sim_pipeline/runner; PY=$T/robosimstudio/.venv/bin/python
export RSS_ROOT=$T RSS_CODEX_PROXY=http://127.0.0.1:18888 RSS_EXTERNAL_SANDBOX=1 RSS_REMOTE_EXPORT=1 TMPDIR=/home/rss/tmp
export ROBOSIMSTUDIO_RENDERER=tiled RSS_RETROFIT_SECONDS=3600
export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4
[ -f /home/rss/.codex-rss-azure/azure.env ] && { set -a; . /home/rss/.codex-rss-azure/azure.env; set +a; }
export PATH=/autodl-fs/data/rss/shared/nvm/versions/node/v22.23.4/bin:$PATH
if pgrep -f "[r]unner.py --retrofit $T/" >/dev/null; then echo "latch1 runner already running"; exit 1; fi
cd $RUN
setsid nohup $PY -u runner.py --retrofit $T/${1:-list.csv} --gpus 2 --per-gpu 1 --agents codex --port-base 9970 >> $T/runner/run.out 2>&1 < /dev/null &
echo started latch1 codex
