#!/bin/bash
# run_unscrew.sh: 019fd5fb screw_01 (L2 op target) cracked, then held at 0.05 Nm (= crack torque, 10x thread friction): b6 vs v2
export OMNI_KIT_ACCEPT_EULA=YES; cd ~/rss/fixes/f1r
R=~/rss/doab_level2gap/dev/thr632/root/openaoe__raw_019fd5fb-cffa-4e2e-a481-a229fc4acaaf_seg_1__t0083__g2/src
for rt in v2 b6; do
  TF_UNSCREW=0.05 nice -n 5 ~/rss/isaac/bin/python ~/rss/fixes/f1z/tf_diag.py --bundle $R/isaac --twin $R/twin --goal ~/rss/fixes/f1z/g_fd5fb_01.json --rt $PWD/rt_$rt --out ~/rss/fixes/f1z/un_$rt.json --screws screw_01_joint > ~/rss/fixes/f1z/un_$rt.log 2>&1
  echo "$rt $(grep -h "TF_UNSCREW\|THREAD_FRICTION_TEST" ~/rss/fixes/f1z/un_$rt.log | cut -c1-500)"
done; echo UNDONE
