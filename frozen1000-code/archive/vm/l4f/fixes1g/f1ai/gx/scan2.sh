#!/bin/bash
# fixer1ai: weight_2 fold feasibility (groove hinges, pads in / pads out)
cd ~/rss/fixes1g/f1ai/gx; PY=~/rss/isaac/bin/python
$PY t3.py weight_2.npz 0.002 uni 2 -0.040,0.020,-0.0115 -0.0335,0.0095,-0.0115 > s2_in.out 2>&1 &
DOWN=d $PY t3.py weight_2.npz 0.002 uni 2 -0.040,0.020,-0.0115 -0.0335,0.0095,-0.0115 > s2_out.out 2>&1 &
$PY t3.py weight_2.npz 0.002 uni 2 -0.060,-0.038,-0.058 -0.100,-0.038,-0.058 > s2_tail.out 2>&1 &
wait; echo SCAN2_DONE
