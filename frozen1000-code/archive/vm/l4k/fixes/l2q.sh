#!/bin/bash
# Level 2 on staged fixed scenes: 3 at a time (fix VM, 2026-11-12)
cd ~/rss; mkdir -p ~/rss/fixes/l2
run() { python3 dq_fixed.py $1 --key ~/.claude-rss/$2 --port $3 --level level2 --minutes 60 > ~/rss/fixes/l2/$1.log 2>&1; echo "$(date -u +%FT%TZ) done $1" >> ~/rss/fixes/l2/queue.log; }
run egoinfinity__GX011133_b4e4e51e327b k1.env 8201 &
run egoinfinity__8435c2a298a249e292291837267632d8 k2.env 8301 &
run egoinfinity__raw_81aae0002258 k1.env 8401 &
wait -n
run egoinfinity__Video_ed2a305838d7 k2.env 8501 &
wait
echo ALLDONE >> ~/rss/fixes/l2/queue.log
