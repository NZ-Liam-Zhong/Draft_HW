#!/bin/bash
# launch.sh <file of job lines>: run each line detached as rss, each from its own script file (no quoting games)
J=/home/rss/rss/dev/cable/jobs; mkdir -p $J; chown rss:rss $J; n=0
while IFS= read -r line; do [ -z "$line" ] && continue; n=$((n+1))
  f=$J/job_$(date +%s%N).sh; printf '#!/bin/bash\ncd /home/rss/rss/dev/cable\n%s\n' "$line" > $f; chown rss:rss $f
  su - rss -c "nohup setsid bash $f > /dev/null 2>&1 < /dev/null &"; done < "$1"
echo launched $n
