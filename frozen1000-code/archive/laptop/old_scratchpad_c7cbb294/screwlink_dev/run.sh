#!/bin/bash
# run.sh <script> args : RSS python with $DEV_LIB (default dev/screwlink/dev) first on PYTHONPATH (DEV_LIB=none: shared only)
D=/home/rss/rss/dev/screwlink; R=/home/rss/rss
DEV=${DEV_LIB:-$D/dev}; [ "$DEV" = none ] && DEV=""
export PYTHONPATH=$DEV${DEV:+:}$R/rss_real2sim_pipeline:$R/robosimstudio
export CUDA_VISIBLE_DEVICES=${GPU:-2} ROBOSIMSTUDIO_RENDERER=tiled OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1
export ROBOSIMSTUDIO_ASSETS=/root/autodl-fs/rss/shared/robosimstudio/assets
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 TMPDIR=$HOME/tmp
cd $R/robosimstudio
exec timeout ${TMO:-1500} $R/robosimstudio/.venv/bin/python "$@"
