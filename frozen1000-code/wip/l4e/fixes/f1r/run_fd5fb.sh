#!/bin/bash
export OMNI_KIT_ACCEPT_EULA=YES; cd ~/rss/fixes/f1r
R=~/rss/doab_level2gap/dev/thr632/root/openaoe__raw_019fd5fb-cffa-4e2e-a481-a229fc4acaaf_seg_1__t0083__g2/src
for rt in b6 v2; do
  nice -n 5 ~/rss/isaac/bin/python thread_friction_test.py --bundle $R/isaac --twin $R/twin --goal $PWD/g_fd5fb.json --rt $PWD/rt_$rt --out fd_$rt.json --screws screw_08_joint > fd_$rt.log 2>&1
  echo "$rt $(grep -h THREAD_FRICTION_TEST fd_$rt.log | cut -c1-500)"
done; echo FDDONE
