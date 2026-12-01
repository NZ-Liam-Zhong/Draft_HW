#!/bin/bash
cd ~/rss/fixes/f7e/fric; export OMNI_KIT_ACCEPT_EULA=YES; M="--mech t_one/manifest.json --mech-dir $PWD/dev"
TAG=cal_p MAN=manifest t_one/cal.sh
for g in 15 33 40; do nice ~/rss/isaac/bin/python fric_probe.py t_one/scene.usda t_one/p_g$g.json --match packaged_01 --only --seconds 2 --gtilt $g $M > t_one/p_g$g.log 2>&1; echo "p_g$g rc=$?"; done
echo RUN2DONE
