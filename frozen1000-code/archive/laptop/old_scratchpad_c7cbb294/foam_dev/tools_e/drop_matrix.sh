#!/bin/bash
cd ~/rss/dev/foam; P=$HOME/rss/dev/foam/probe/scene.py
for sm in 0 .00002 .00005 .0001 .0002; do for pitch in .0082 .0062; do
  SMOOTH=$sm N=15 PITCH=$pitch GPU=1 bash tools/run_probe.sh dm $P 20
  echo "SMOOTH=$sm PITCH=$pitch $(grep JSON logs/probe_dm.log | sed "s/\"build_s[^,]*, //")"
done; done
echo MATRIX_DONE
