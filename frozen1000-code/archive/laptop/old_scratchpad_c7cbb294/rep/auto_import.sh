#!/bin/bash
# auto_import.sh: every 10 min, send D's finished Isaac failures (D's own ladder done) to C's repair lane
# (re-export + at most one repair; never a fresh build) and start its runner if it is idle. 2026-11-06.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/rep/auto_import.log
while true; do
  out=$(ssh -n -o BatchMode=yes rss-c 'cd /tmp; new=$(python3 - <<PY
import json, glob, os, time
D = "/autodl-fs/data/rss/hosts/D/results/"; R = "/autodl-fs/data/rss/hosts/C/rep/results/"
for st in sorted(glob.glob(D + "*__codex/status.json")):
    n = os.path.basename(os.path.dirname(st)); g = n.rsplit("__", 1)[0] + "__gemini"
    if os.path.exists(R + g) or time.time() - os.path.getmtime(st) > 12 * 3600: continue
    s = json.load(open(st)); i = s.get("isaac") or {}
    if i.get("isaac_check_ok") is False and len(s.get("attempts") or []) > 1:
        print(n)
PY
); [ -n "$new" ] || exit 0; python3 -I /opt/rss/rep/import_repairs.py $new; chown -R rss:rss /home/rss/gem_rep/ /autodl-fs/data/rss/hosts/C/rep /opt/rss/r2/robosimstudio/examples/live/twins/*__gemini
pgrep -f "[r]unner.py --retry-failed" >/dev/null || su - rss -c "bash /home/rss/gem_rep/start.sh"' 2>&1 | grep -v setlocale)
  [ -n "$out" ] && echo "$(date +%T) $out" >> $LOG
  sleep 600
done
