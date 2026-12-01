#!/bin/bash
# exp.sh TWIN OUT PIPEDIR [ENV...]: export a twin with a pipe dir (settle 100), as tfjob.sh does
T=$1; O=$(realpath -m $2); P=$3; shift 3; mkdir -p $O
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 "$@"
cd ~/rss/robosimstudio && env PYTHONPATH=$P:$HOME/rss/fixes/f7c/ts/pool/pkgdir/hooks:$HOME/rss/robosimstudio timeout 2400 .venv/bin/python -m rss_isaac_export $T --out $O/isaac --settle 100 > $O/export.log 2>&1
echo "EXPDONE $O $?"
