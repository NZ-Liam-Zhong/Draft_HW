#!/bin/bash
# waitn.sh <n> <max_s>: wait until n more done markers appear (or max_s), then print them
cd ~/rss/agents/tri2/runs; n0=$(ls */*/done */*.log/done 2>/dev/null | wc -l); t=0
until [ $(ls */*/done */*.log/done 2>/dev/null | wc -l) -ge $((n0+$1)) ] || [ $t -ge $2 ]; do sleep 15; t=$((t+15)); done
ls -t */*/done */*.log/done | head -$(( $1 + 2 )); uptime
