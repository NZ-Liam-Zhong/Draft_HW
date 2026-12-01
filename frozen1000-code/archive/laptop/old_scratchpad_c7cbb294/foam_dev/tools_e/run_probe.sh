#!/bin/bash
# run_probe.sh <tag> <scene.py> [steps] [prefix]  (env params pass through) -> ~/rss/dev/foam/logs/probe_<tag>.log
R=~/rss; REPO=$R/robosimstudio; PY=$REPO/.venv/bin/python
export CUDA_VISIBLE_DEVICES=${GPU:-1} OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 TMPDIR=$HOME/tmp
export PYTHONPATH=${DEV_TREE:+$DEV_TREE:}$R/rss_real2sim_pipeline:$REPO ROBOSIMSTUDIO_RENDERER=tiled
tag=$1; scene=$2; shift 2
mkdir -p ~/rss/dev/foam/logs; cd ~/rss/dev/foam
env | grep -E "^(N|PITCH|THR|SMOOTH|PAD|SDF|PEN|SETTLE|DEV_TREE|RSS_[A-Z_]*)=" > ~/rss/dev/foam/logs/probe_$tag.env
timeout ${TO:-1800} $PY ~/rss/dev/foam/tools/probe.py $scene "$@" > ~/rss/dev/foam/logs/probe_$tag.log 2>&1
echo "exit $?" >> ~/rss/dev/foam/logs/probe_$tag.log
