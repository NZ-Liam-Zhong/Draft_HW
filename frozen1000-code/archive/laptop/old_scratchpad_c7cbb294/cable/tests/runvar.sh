#!/bin/bash
# runvar.sh <scene> <src kind: rf|orig> <tag> <gpu> <line...>: make a variant twin and probe it
s=$1; kind=$2; tag=$3; gpu=$4; shift 4
D=/home/rss/rss/dev/cable; PY=/autodl-fs/data/rss/shared/robosimstudio/.venv/bin/python
mkdir -p $D/var/$s/$tag
$PY $D/tests/variant.py $D/$kind/$s/twin $D/var/$s/$tag/twin "$@"
GPU=$gpu nice -n 10 $D/run.sh $D/tests/probe.py $D/var/$s/$tag/twin tag=$tag steps=${STEPS:-200} > $D/out/probe_${tag}_$s.log 2>&1
