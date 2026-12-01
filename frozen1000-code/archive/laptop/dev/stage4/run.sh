#!/bin/bash
# run a python script on the host with the stage-4 env: run.sh <gpu> <script> [args...]
D=~/rss/dev/stage4
GPU=$1; shift
export CUDA_VISIBLE_DEVICES=$GPU OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
unset ROBOSIMSTUDIO_DEVICE
export PYTHONPATH=$D/robosimstudio:$D:$D/rss_mechanisms
exec ~/rss/robosimstudio/.venv/bin/python "$@"
