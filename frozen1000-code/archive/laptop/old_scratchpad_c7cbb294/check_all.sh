#!/bin/bash
# One health pass over both build hosts, the cutting and the dispatcher.
for h in scene-creation scene-creation-2 scene-creation-3; do
  echo "######## $h"
  ssh -o BatchMode=yes -o ConnectTimeout=20 $h 'bash ~/rss/runner/health.sh | grep -vE "^  in progress"; ~/rss/robosimstudio/.venv/bin/python ~/rss/trial/tally.py 2>/dev/null | head -4; grep -E "re-read" ~/rss/runner/batch.out | tail -1; awk -v t="$(date -u -d "-30 min" +%FT%T)" "\$1 > t" ~/rss/runner/batch.out ~/rss/runner/retry_old.out 2>/dev/null | grep -vE "build with" | cut -c1-170' 2>/dev/null || echo "UNREACHABLE"
done
L=/home/test/rss_real2sim_pipeline/queue/egoinfinity_cut.log
echo "######## egoinfinity cut: ok $(grep -c '"status": "ok"' $L)/322 err $(grep -c '"status": "error"' $L); done: $(grep -c '^queue: added' $L)"
grep '"status": "error"' $L | tail -2 | cut -c1-200
D=/home/test/rss_real2sim_pipeline/runner/dispatch.log
echo "######## dispatcher alive: $(pgrep -fc '[d]ispatch.py'); pushes ok $(grep -c 'push .*: ok' $D) failed $(grep -c FAILED $D)"; tail -2 $D | cut -c1-150
echo "######## pull_results alive: $(pgrep -fc '[p]ull_results.py')"
