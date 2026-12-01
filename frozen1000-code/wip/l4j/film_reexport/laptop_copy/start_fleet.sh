#!/bin/bash
# start_fleet.sh: one fleet worker per VM (backfill). VM zone queue parallel reserved slots
start() { timeout 90 gcloud compute ssh $1 --project domino-514406 --zone $2 --command "cd ~/rss/film_reexport && (FR_SLOTS=$6 DOAB_ISAAC_SLOTS=$6 setsid nohup bash tools/fr_fleet.sh tools/$3 $4 $5 > fleet.log 2>&1 < /dev/null &); echo started-$1" 2>&1 | tail -1; }
start rss-fix-l4g asia-southeast1-c q_all.txt 4 0 8
start rss-fix-l4i asia-southeast1-c q_all.txt 2 4 8
start rss-fix-l4d asia-southeast1-c q_all.txt 2 0 4
start rss-fix-l4e asia-southeast1-c q_all.txt 2 0 4
start rss-fix-l4f asia-southeast1-c q_all.txt 2 0 4
start rss-fix-l4j asia-southeast1-c q_all.txt 2 0 4
start rss-fix-l4 asia-southeast1-a q_p23first.txt 1 0 4
start rss-fix-l4b asia-southeast1-a q_p23first.txt 1 0 4
start rss-fix-l4k asia-southeast1-c q_all.txt 4 0 6  # + FR_YIELD=m34_yield.py (started manually 2026-11-13 ~09:00Z)
start rss-fix-l4h asia-southeast1-c q_all.txt 3 2 8  # + FR_YIELD=fixer_yield.py (started manually 2026-11-13 ~13:35Z, ssh)
# 2026-11-14 00:00Z: l4i fleet stopped (evaluator Release L gate); l4h restarted at 2 parallel (shared with fixer 6)
