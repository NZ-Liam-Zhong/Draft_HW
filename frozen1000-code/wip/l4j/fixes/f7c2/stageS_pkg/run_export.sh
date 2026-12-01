#!/bin/bash
# Export a twin with the f7c2 stageS engine (SuperDex shell contact sampling). Live code is not touched.
# Usage: bash run_export.sh <twin_dir> <out_dir> [settle=100]   (env such as ROBOSIMSTUDIO_SHELL_SAMPLES=0 passes through)
set -e; TW=$(readlink -f $1); OUT=$(readlink -f -m $2); SETTLE=${3:-100}
H=$(cd $(dirname $0) && pwd); R=$HOME/rss/robosimstudio; X=$HOME/rss/rss_real2sim_pipeline; P=$H/pkg
[ -d $P/robosimstudio ] || { mkdir -p $P; tar xzf $H/stageS_robosimstudio.tgz -C $P; }
ln -sfn $R/assets $P/assets
B=$(md5sum $P/robosimstudio/engines/superdex/bridge.py | cut -d' ' -f1); [ $B = 64d8c82a09dcad41bae3693ca58d3748 ] || { echo "bridge md5 $B != stageS"; exit 1; }
# -P is required: 'python -m' puts cwd (live robosimstudio) first on sys.path and would shadow the staged copy.
cd $R; F=$(PYTHONPATH=$P:$X:$R .venv/bin/python -P -c 'import robosimstudio;print(robosimstudio.__file__)')
case $F in $P/*) echo "using staged $F";; *) echo "WRONG robosimstudio: $F"; exit 1;; esac
exec env PYTHONPATH=$P:$X:$R .venv/bin/python -P -m rss_isaac_export $TW --out $OUT --settle $SETTLE
