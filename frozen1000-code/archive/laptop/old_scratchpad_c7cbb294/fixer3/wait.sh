# wait.sh SID [max_min]: wait on l4h until fixes/SID/f3.done exists
for i in $(seq 1 ${2:-60}); do timeout 60 ssh -o BatchMode=yes -o ConnectTimeout=20 rss-fix-l4h.asia-southeast1-c.domino-514406 "test -f ~/rss/fixes/$1/f3.done" && { echo DONE; exit 0; }; sleep 60; done; echo TIMEOUT
