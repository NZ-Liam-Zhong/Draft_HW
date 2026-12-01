#!/bin/bash
# f7e: support friction through exporter (fric/dev export of 898) + dev mech_runtime. Full packet pile, 3 s.
cd ~/rss/fixes/f7e/fric; S=exp898/dev/scene.usda; M="--mech exp898/dev/manifest.json --mech-dir $PWD/dev"
export OMNI_KIT_ACCEPT_EULA=YES
run() { tag=$1; shift; [ -f t_mech/$tag.json ] && return; nice ~/rss/isaac/bin/python fric_probe.py $S t_mech/$tag.json --match 'packaged.*' --only --seconds 3 "$@" > t_mech/$tag.log 2>&1; echo "$tag rc=$?"; }
run g0_off; run g0_mech $M; run g15_off --gtilt 15; run g15_mech --gtilt 15 $M; run g42_mech --gtilt 42 $M
echo TMECHDONE
