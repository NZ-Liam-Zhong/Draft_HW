#!/bin/bash
# jolt_run.sh: 1ddaa spontaneous-crack check (jolt_test.py), b6 vs v2 runtime, phases none/tray/frame_push/frame_twist, + nothread variant on the failing phases.
export OMNI_KIT_ACCEPT_EULA=YES; cd ~/rss/fixes/f1z; J=$PWD/jolt; mkdir -p $J; sid=egoinfinity__Video_1ddaa6de304d
[ -d $J/isaac ] || gcloud storage cp -r gs://rss-frozen1000-sync/to_gcp/doability/$sid/isaac gs://rss-frozen1000-sync/to_gcp/doability/$sid/twin $J/ > $J/pull.log 2>&1
for rt in b6:$HOME/rss/isaac_doab/level2 v2:$J/rt_v2; do n=${rt%%:*}; R=${rt#*:}
  for ph in none tray frame_push frame_twist; do for nt in 0 1; do
    JT_NOTHREAD=$nt timeout 600 nice -n 5 ~/rss/isaac/bin/python $J/jolt_test.py --bundle $J/isaac --twin $J/twin --rt $R --phase $ph --out $J/${n}_${ph}_nt$nt.json > $J/${n}_${ph}_nt$nt.log 2>&1
    echo "$n $ph nt$nt $(grep -h JOLT_TEST $J/${n}_${ph}_nt$nt.log | cut -c1-400 || tail -2 $J/${n}_${ph}_nt$nt.log)" >> $J/summary.txt
  done; done
done; echo JOLTDONE >> $J/summary.txt
