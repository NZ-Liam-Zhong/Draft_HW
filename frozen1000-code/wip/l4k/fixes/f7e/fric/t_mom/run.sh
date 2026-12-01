#!/bin/bash
cd ~/rss/fixes/f7e/fric; export OMNI_KIT_ACCEPT_EULA=YES; S=t_mom/scene.usda; M="--mech t_mom/manifest.json --mech-dir $PWD/dev"
run() { tag=$1; shift; nice ~/rss/isaac/bin/python fric_probe.py $S t_mom/$tag.json --match packaged_01 --only "$@" > t_mom/$tag.log 2>&1; echo "$tag rc=$?"; }
run ramp --seconds 6 --every 0.125 --gramp 1.0:5,1.5:10,2.0:15,2.5:20,3.0:25,3.5:30,4.0:35,4.5:40,5.0:45 $M
run g15 --seconds 3 --gtilt 15 $M
run g40 --seconds 3 --gtilt 40 $M
run g40_off --seconds 3 --gtilt 40
echo MOMDONE
