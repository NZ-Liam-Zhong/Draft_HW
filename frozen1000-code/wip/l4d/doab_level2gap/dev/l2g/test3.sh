#!/bin/bash
R=~/rss/doab_level2gap/dev/l2g; T=~/rss/robosimstudio/examples/live/twins
bash ~/rss/doab_level2gap/dev/l2g_capwait.sh
rm -rf $R/out3_e0796; mkdir -p $R/out3_e0796
OMNI_KIT_ACCEPT_EULA=YES timeout 1800 nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle $T/caryx__EM1-0796__isaac --twin $R/tw0796 --routine $R/noop.py --out $R/out3_e0796 --grippers 1 --doab-dir ~/rss/isaac_doab --max-seconds 30 > $R/run3_e0796.log 2>&1
echo "L2GDONE rc=$?" >> $R/run3_e0796.log
