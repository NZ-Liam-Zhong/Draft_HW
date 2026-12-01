#!/bin/bash
for p in $(pgrep -f "go_pushin.sh|run_pushin.sh|level2.py .*--out /home/test/rss/filmtest/patch_eval/pushin/"); do [ $p != $$ ] && kill $p 2>/dev/null; done
sleep 3; pgrep -fa "level2.py .*pushin/" | cut -c1-100
