#!/bin/bash
# level2.py 0afc4ab0 (moved level2_checks scoring) plumbing test on 019fd53f t0201 staged twin + 2 injected test entries, no-op routine
R=~/rss/doab_level2gap/dev/l2c
OMNI_KIT_ACCEPT_EULA=YES timeout 1800 nice -n 5 ~/rss/isaac/bin/python $R/level2/level2.py --bundle $R/case/src/isaac --twin $R/case/staged_twin --routine $R/noop.py --out $R/out --grippers 1 --doab-dir ~/rss/isaac_doab --max-seconds 30 > $R/run.log 2>&1
echo "L2CDONE rc=$?" >> $R/run.log
