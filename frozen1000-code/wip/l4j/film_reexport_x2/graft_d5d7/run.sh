#!/bin/bash
cd ~/rss/film_reexport_x2/graft_d5d7
export OMNI_KIT_ACCEPT_EULA=YES
timeout 1800 ~/rss/isaac/bin/python ~/rss/film_reexport/pipe/rss_isaac_export/isaac_check.py $PWD/bundle --gpu 0 > isaac_check.log 2>&1; echo "isaac_check rc=$?" > rc.txt
cd pk && bash packjob_local.sh graft_d5d7_local 2 > packjob.out 2>&1; echo "pack done" >> ../rc.txt
