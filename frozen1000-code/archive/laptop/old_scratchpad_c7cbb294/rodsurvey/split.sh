#!/bin/bash
# split.sh: restart the cable survey as two halves, on E GPU 0 and GPU 2
D=/home/rss/rss/dev/rodsurvey; cd $D
for p in $(pgrep -f "rodsurvey/[o]ne.py") $(pgrep -f "bash [r]un.sh"); do kill $p 2>/dev/null; done; sleep 2
awk 'NR%2==1' list.txt > list_a.txt; awk 'NR%2==0' list.txt > list_b.txt
rm -f results.jsonl
setsid nohup bash run.sh $D/list_a.txt 0 > run_a.out 2>&1 < /dev/null &
setsid nohup bash run.sh $D/list_b.txt 2 > run_b.out 2>&1 < /dev/null &
sleep 3; echo "halves: $(wc -l < list_a.txt) + $(wc -l < list_b.txt); runs: $(pgrep -fc 'bash [r]un.sh')"
