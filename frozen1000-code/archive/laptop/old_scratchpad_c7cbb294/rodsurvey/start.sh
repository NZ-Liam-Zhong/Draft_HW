#!/bin/bash
# copy any missing twins to E, then run the survey on E GPU 0 (background)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; NAS=/mnt/nas/Finished_Scenes/rss
while read s; do
  ssh -n -o BatchMode=yes rss-e-u "test -f /home/rss/rss/dev/rodsurvey/$s/twin/scene.py" 2>/dev/null && continue
  ssh -n -o BatchMode=yes rss-e-u "mkdir -p /home/rss/rss/dev/rodsurvey/$s" 2>/dev/null
  rsync -a --exclude run --exclude __pycache__ --exclude '*.mp4' -e "ssh -o BatchMode=yes" $NAS/$s/twin/ rss-e-u:/home/rss/rss/dev/rodsurvey/$s/twin/ < /dev/null 2>/dev/null || echo "copy failed $s"
done < $S/rodsurvey/list.txt
ssh -n -o BatchMode=yes rss-e-u 'cd /home/rss/rss/dev/rodsurvey && rm -f results.jsonl && setsid nohup bash run.sh list.txt 0 > run.out 2>&1 < /dev/null &'
echo "survey started $(date +%T)"
