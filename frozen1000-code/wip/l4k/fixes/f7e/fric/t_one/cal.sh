#!/bin/bash
cd ~/rss/fixes/f7e/fric; export OMNI_KIT_ACCEPT_EULA=YES
nice ~/rss/isaac/bin/python fric_probe.py t_one/scene.usda t_one/${TAG:-cal}.json --match packaged_01 --only --seconds 4.5 --every 0.125 \
  --gramp 1.0:5,1.5:10,2.0:15,2.5:20,3.0:25,3.5:30,4.0:35 $EXTRA --mech t_one/${MAN:-manifest}.json --mech-dir $PWD/dev > t_one/${TAG:-cal}.log 2>&1
echo "CALDONE rc=$?"
