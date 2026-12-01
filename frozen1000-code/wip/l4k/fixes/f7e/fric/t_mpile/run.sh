#!/bin/bash
cd ~/rss/fixes/f7e/fric; export OMNI_KIT_ACCEPT_EULA=YES; S=t_mpile/scene.usda; M="--mech t_mpile/manifest.json --mech-dir $PWD/dev"
while ! grep -q MOMDONE t_mom/run.out; do sleep 20; done
run() { tag=$1; shift; nice ~/rss/isaac/bin/python fric_probe.py $S t_mpile/$tag.json --match 'packaged.*' --only --seconds 3 "$@" > t_mpile/$tag.log 2>&1; echo "$tag rc=$?"; }
run g0 $M; run g15 --gtilt 15 $M; run g42 --gtilt 42 $M
echo MPILEDONE
