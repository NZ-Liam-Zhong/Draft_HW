#!/bin/bash
# fixer1ai: fold-shape scan (CPU, 8 procs max)
cd ~/rss/fixes1g/f1ai/gx; PY=~/rss/isaac/bin/python
run(){ $PY t3.py "$@" ; }
for g in 0.001 0.002; do for p in 2 3; do
 run weight_1.npz $g uni $p -0.050,0.015,-0.0175 -0.050,0.015,-0.020 -0.050,0.015,-0.015 -0.070,0.035,-0.0175 -0.070,0.015,-0.0175 > s1_${g}_${p}.out 2>&1 &
done; done; wait; echo SCAN1_DONE
