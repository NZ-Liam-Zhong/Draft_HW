#!/bin/bash
for V in V1 V2; do cd ~/rss/film_reexport/coilgate/$V && bash packjob_local.sh coilgate_$V 0 > packjob.out 2>&1; echo "$V done $(date -u +%T)" >> ../runV.done; done
