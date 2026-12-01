#!/bin/bash
# prune_d_leftover.sh [--delete] [loop]  (rule approved by the user 2026-11-06)
# Deletes leftover D twin folders (shared robosimstudio/examples/live/twins/<name>) that prune_d_twins.sh skips
# (no D result, time-capped, finished early, ...) when ALL hold:
#   - the twin folder and its D result (if any) are untouched for > 24 h
#   - no page is serving it on D, and no queued job (job.json.hold/.pending, or job.json with no result yet)
#   - its scene is on the NAS (Finished_Scenes/rss/<scene>) OR its best attempt is saved (hosts/D/attempts/<name>)
# Dry run unless --delete. With "loop": every 6 h.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; NAS=/mnt/nas/Finished_Scenes/rss; LOG=$S/prune_d_leftover.log
once() {
  running=$(ssh -n -o BatchMode=yes rss-d-u 'pgrep -af "[s]erve --port" | grep -o "twins/[^/ ]*" | cut -c7- | sort -u' 2>/dev/null | grep -v setlocale)
  cand=$(ssh -n -o BatchMode=yes rss-d-u 'python3 - <<PY
import os, time
T = "/autodl-fs/data/rss/shared/robosimstudio/examples/live/twins/"; H = "/autodl-fs/data/rss/hosts/D/"
now = time.time()
for n in sorted(os.listdir(T)):
    if not n.endswith("__codex"): continue
    s = n[:-len("__codex")]
    st = H + "results/" + n + "/status.json"
    # D keeps job.json after a job ends: a job is queued only if it is held/pending, or has job.json but no result yet
    if any(os.path.exists(H + "sources/" + s + "/" + j) for j in ("job.json.hold", "job.json.pending")): continue
    if os.path.exists(H + "sources/" + s + "/job.json") and not os.path.exists(st): continue
    m = os.path.getmtime(T + n)
    if os.path.exists(st): m = max(m, os.path.getmtime(st))
    if now - m < 86400: continue
    print(n, "att" if os.path.isdir(H + "attempts/" + n) else "-")
PY' 2>/dev/null | grep -v setlocale)
  n=0; f=0; kept=0
  while read -r name att; do
    [ -z "$name" ] && continue
    echo "$running" | grep -qx "$name" && { kept=$((kept+1)); continue; }
    s=${name%__codex}
    [ -d "$NAS/$s" ] || [ "$att" = att ] || { kept=$((kept+1)); continue; }
    c=$(ssh -n -o BatchMode=yes rss-d-u "find /autodl-fs/data/rss/shared/robosimstudio/examples/live/twins/$name | wc -l" 2>/dev/null | grep -v setlocale)
    n=$((n+1)); f=$((f+c))
    [ "$DEL" = --delete ] && ssh -n -o BatchMode=yes rss-d-u "rm -rf /autodl-fs/data/rss/shared/robosimstudio/examples/live/twins/$name" >/dev/null 2>&1
    [ "$DEL" = --delete ] && echo "$(date +%T) deleted $name ($c files)" >> $LOG
  done <<< "$cand"
  free=$(ssh -n -o BatchMode=yes rss-d-u 'df -i /autodl-fs/data | tail -1' 2>/dev/null | grep -v setlocale | awk '{print $4}')
  echo "$(date +%T) leftover twins: $n ($f files) $([ "$DEL" = --delete ] && echo deleted || echo '(dry run)'); $kept skipped; free slots now $free" | tee -a $LOG
}
DEL=$1
if [ "$2" = loop ]; then while true; do once; sleep 21600; done; else once; fi
