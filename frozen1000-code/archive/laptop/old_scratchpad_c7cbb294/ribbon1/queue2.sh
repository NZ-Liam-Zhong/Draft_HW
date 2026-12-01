#!/bin/bash
# ribbon1 lane: start scene 2 (list2.csv) only after the scene-1 runner has exited (one at a time: Azure token rate).
R=/home/rss/ribbon1; S1=openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_3__t0000__codex
until [ -f $R/results/$S1/status.json ] && ! pgrep -f "[r]unner.py --retrofit $R/list.csv" >/dev/null; do sleep 60; done
bash $R/start.sh list2.csv; echo "$(date +%T) scene 2 started"
