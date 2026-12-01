#!/bin/bash
# Delete the C pilot's saved attempts (hosts/C/attempts/<name>) of scenes that are finished (results/<name>/status.json), on the
# NAS, older than 2 h, and have no page running. Attempts only matter while a job runs (restore of the best attempt).
# usage: prune_d_attempts.sh [--delete]   (without --delete: dry run)
NAS=/mnt/nas/Finished_Scenes/rss; DEL=$1; n=0; f=0
running=$(ssh -n -o BatchMode=yes rss-c-u 'pgrep -af "[s]erve --port" | grep -o "twins/[^/]*" | cut -c7-' 2>/dev/null | grep -v setlocale)
for name in $(ssh -n -o BatchMode=yes rss-c-u 'cd /autodl-fs/data/rss/hosts/C/attempts && for d in *; do [ -f ../results/$d/status.json ] && [ $(( $(date +%s) - $(stat -c %Y ../results/$d/status.json) )) -gt 7200 ] && echo $d; done' 2>/dev/null | grep -v setlocale); do
  s=${name%__codex}; [ -d $NAS/$s ] || continue
  echo "$running" | grep -qx "$name" && continue
  c=$(ssh -n -o BatchMode=yes rss-c-u "find /autodl-fs/data/rss/hosts/C/attempts/$name | wc -l" 2>/dev/null | grep -v setlocale)
  n=$((n+1)); f=$((f+c))
  [ "$DEL" = --delete ] && ssh -n -o BatchMode=yes rss-c-u "rm -rf /autodl-fs/data/rss/hosts/C/attempts/$name" >/dev/null 2>&1
done
echo "$(date +%T) attempts: $n scenes, $f files $([ "$DEL" = --delete ] && echo deleted || echo '(dry run)')"
