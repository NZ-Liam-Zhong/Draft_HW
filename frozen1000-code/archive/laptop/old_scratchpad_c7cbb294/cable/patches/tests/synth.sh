#!/bin/bash
# synth.sh <tag> <gpu> PHYS ATTACH POSE [MECH]: probe the synthetic scene in one configuration
tag=$1; gpu=$2; D=/home/rss/rss/dev/cable
mkdir -p $D/synth/$tag; cp -r $D/tests/synth $D/synth/$tag/twin
export CABLE_PHYS=$3 CABLE_ATTACH=$4 CABLE_POSE=$5 CABLE_MECH=${6:-0} CABLE_HOST=${CABLE_HOST:-.3,.06,.04,.02}
GPU=$gpu nice -n 10 $D/run.sh $D/tests/probe.py $D/synth/$tag/twin tag=$tag steps=${STEPS:-300} block=${BLOCK:-50} > $D/out/synth_$tag.log 2>&1
