#!/bin/bash
# go_pushin.sh <scene> <routine> <start> <tag>: archive the previous push-in dirs, run, write pushin_<tag>.txt + DONE
cd ~/rss/filmtest/patch_eval
mkdir -p pushin/prev_$(date +%H%M); for V in base patched cap0.5; do [ -d pushin/$V/$1 ] && mv pushin/$V/$1 pushin/prev_$(date +%H%M)/${V}_$1; done
./run_pushin.sh $1 $2 $3 > pushin_$4.txt 2>&1
echo PUSHDONE >> pushin_$4.txt
