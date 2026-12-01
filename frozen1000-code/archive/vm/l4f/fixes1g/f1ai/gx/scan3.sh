#!/bin/bash
# fixer1ai: weight_2 centre-groove fold, wider bend zones
cd ~/rss/fixes1g/f1ai/gx; PY="nice -n 5 env DOAB_SLOT_HELD=1 /home/test/rss/isaac/bin/python"; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
$PY t3.py weight_2.npz 0.002 uni 2 -0.056,0.040,-0.0115 > s3_a.out 2>&1 &
$PY t3.py weight_2.npz 0.002 uni 2 -0.050,0.030,-0.0115 > s3_b.out 2>&1 &
$PY t3.py weight_2.npz 0.002 uni 2 -0.056,0.040,-0.008 > s3_c.out 2>&1 &
$PY t3.py weight_2.npz 0.002 uni 2 -0.040,0.020,-0.0115 > s3_d_nothread.out 2>&1 &
$PY t3.py weight_2.npz 0.002 uni 3 -0.056,0.040,-0.0115 > s3_e.out 2>&1 &
wait; echo SCAN3_DONE
