#!/bin/bash
cd ~/rss/filmtest/patch_eval
until grep -q CAPDONE cap_summary.txt; do sleep 60; done
./fixeval.sh > fix_summary.txt 2>&1 &
CAP_VARIANTS="near0.02" ./cap_eval_near.sh > capnear_summary.txt 2>&1
wait
