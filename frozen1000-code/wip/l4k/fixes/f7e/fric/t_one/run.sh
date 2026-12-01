#!/bin/bash
cd ~/rss/fixes/f7e/fric; S=t_one/scene.usda; M="--mech t_one/manifest.json --mech-dir $PWD/dev"; export OMNI_KIT_ACCEPT_EULA=YES
run() { tag=$1; shift; [ -f t_one/$tag.json ] && return; nice ~/rss/isaac/bin/python fric_probe.py $S t_one/$tag.json --match 'packaged_01' --only --seconds 2 "$@" > t_one/$tag.log 2>&1; echo "$tag rc=$?"; }
run g15_off --gtilt 15; run g15_mech --gtilt 15 $M; run g33_off --gtilt 33; run g33_mech --gtilt 33 $M; run g40_off --gtilt 40; run g40_mech --gtilt 40 $M
echo TONEDONE
