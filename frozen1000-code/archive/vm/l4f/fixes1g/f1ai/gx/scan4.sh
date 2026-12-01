#!/bin/bash
cd ~/rss/fixes1g/f1ai/gx; PY="nice -n 5 env DOAB_SLOT_HELD=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 $HOME/rss/isaac/bin/python"
FIXY=1 $PY t3.py weight_1.npz 0.002 uni 2 -0.050,0.015,-0.0175 > s4_w1y.out 2>&1 &
FIXY=1 $PY t3.py weight_2.npz 0.002 uni 2 -0.056,0.040,-0.0115 > s4_w2y_a.out 2>&1 &
FIXY=1 $PY t3.py weight_2.npz 0.002 uni 2 -0.040,0.020,-0.0115 > s4_w2y_b.out 2>&1 &
FIXY=1 $PY t3.py weight_2.npz 0.002 uni 2 -0.030,0.010,-0.0115 > s4_w2y_c.out 2>&1 &
$PY t3.py weight_2.npz 0.002 uni 2 -0.030,0.010,-0.0115 > s4_w2_c.out 2>&1 &
FIXY=1 DOWN=d $PY t3.py weight_2.npz 0.002 uni 2 -0.040,0.020,-0.0115 > s4_w2yd_b.out 2>&1 &
wait; echo SCAN4_DONE
