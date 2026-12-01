#!/bin/bash
# Waits for no diagnosis job in flight, then restarts exportd with the GPU 2 sharing patch. Runs on C as root.
Q=/autodl-fs/data/rss/hosts/C/exportq
while ls $Q/diag_*.work.json >/dev/null 2>&1; do sleep 20; done
P=$(pgrep -f "[e]xportd.py --gpus"); echo "$(date +%T) restarting exportd pid $P"
for c in $(pgrep -P $P); do g=$(ps -o pgid= -p $c | tr -d ' '); echo "stop child $c pgid $g"; kill -TERM -- -$g 2>/dev/null || kill -TERM $c; done
kill -TERM $P; sleep 8; kill -KILL $P 2>/dev/null
for c in $(pgrep -f "[r]ss_isaac_export"); do ps -o args= -p $c | grep -q "hosts/C/diag\|exportq" && kill -KILL $c; done
cp /home/rss/exportd.py /home/rss/exportd.py.bak_shared; cp /home/rss/exportd.py.new /home/rss/exportd.py; chown rss:rss /home/rss/exportd.py
su - rss -c "cd /home/rss/tmp; nohup /autodl-fs/data/rss/shared/robosimstudio/.venv/bin/python -u /home/rss/exportd.py --gpus 0,1,2 --d-only 2 >> /home/rss/exportd.log 2>&1 < /dev/null &"
sleep 15; tail -6 /home/rss/exportd.log
