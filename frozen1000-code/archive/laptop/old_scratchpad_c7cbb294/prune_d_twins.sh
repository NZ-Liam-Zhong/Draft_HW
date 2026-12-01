#!/bin/bash
# prune_d_twins.sh [--delete] [loop]: free shared-disk file slots (approved 2026-11-06) by deleting D twin folders of
# scenes that PASSED Isaac on D, finished more than 6 h ago (was 24 h until 2026-11-06), and are on the NAS. Failed scenes keep their twins
# (C's repair lane imports them). Dry run unless --delete. With "loop": every 6 h.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; NAS=/mnt/nas/Finished_Scenes/rss; LOG=$S/prune_d_twins.log
once() {
  cand=$(ssh -n -o BatchMode=yes rss-d-u 'python3 - <<PY
import json, glob, os, time
T = "/autodl-fs/data/rss/shared/robosimstudio/examples/live/twins/"; R = "/autodl-fs/data/rss/hosts/D/results/"
for st in glob.glob(R + "*__codex/status.json"):
    n = os.path.basename(os.path.dirname(st))
    if not os.path.isdir(T + n) or time.time() - os.path.getmtime(st) < 21600: continue
    try: i = json.load(open(st)).get("isaac") or {}
    except Exception: continue
    if i.get("isaac_check_ok") is True and i.get("validation_ok") is True: print(n)
PY' 2>/dev/null | grep -v setlocale)
  del=""; for n in $cand; do s=${n%__codex}; [ -f $NAS/$s/status.json ] && [ -f $NAS/$s/twin/task.json ] && del="$del $n"; done
  cnt=$(echo $del | wc -w)
  if [ "$1" = --delete ] && [ $cnt -gt 0 ]; then
    files=$(ssh -n -o BatchMode=yes rss-d-u "cd /autodl-fs/data/rss/shared/robosimstudio/examples/live/twins && n=0; for d in $del; do [ -d \$d ] && n=\$((n+\$(find \$d | wc -l))) && rm -rf -- \$d; done; echo \$n" 2>/dev/null | grep -v setlocale | tail -1)
    echo "$(date +%T) deleted $cnt D twins ($files files); free slots now $(ssh -n rss-d 'df -i /autodl-fs/data | tail -1' 2>/dev/null | awk '{print $4}')" >> $LOG
  else
    echo "$(date +%T) dry run: $cnt D twins would be deleted:$(echo $del | tr ' ' '\n' | head -3 | tr '\n' ' ')..."
  fi
}
once "$1"; while [ "$2" = loop ]; do sleep 21600; once "$1"; done
