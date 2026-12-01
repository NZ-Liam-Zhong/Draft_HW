#!/bin/bash
# User-approved 2026-11-06: when both soft-motion lanes on C are finished (lane A 30, lane B 24 results), stop their idle
# runners, give C more clips from D's parked backlog, weight the dispatcher toward C, and restart the creation pilot with
# 4 workers (GPUs 0,1 x 2) via the usual drain (in-progress builds finish first). Logs to auto_switch_c.log.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; LOG=$S/auto_switch_c.log
cnt() { ssh -n -o BatchMode=yes rss-c "ls -d /home/rss/$1/results/*/status.json 2>/dev/null | wc -l" 2>/dev/null | grep -v setlocale | tail -1; }
while true; do a=$(cnt gem_c14); b=$(cnt gem_c14b); [ "${a:-0}" -ge 30 ] && [ "${b:-0}" -ge 24 ] && break; sleep 300; done
echo "$(date +%T) soft-motion lanes finished (A $a/30, B $b/24): switching C to creation" >> $LOG
ssh -n -o BatchMode=yes rss-c-u 'for l in gem_c14 gem_c14b; do for p in $(pgrep -f "[r]unner.py --retrofit /home/rss/$l/list.csv"); do kill $p; done; done' 2>&1 | grep -v setlocale >> $LOG
# 30 more of D's parked, never-started clips, spread over D's queue order (instant moves on the shared disk)
ssh -n -o BatchMode=yes rss-d-u 'cd ~/rss/sources && for d in */; do d=${d%/}; [ -e $d/job.json.hold ] && [ ! -e $d/job.json ] && ! ls -d ~/rss/results/${d}__* >/dev/null 2>&1 && echo $d; done' 2>/dev/null | grep -v setlocale > $S/d_held2.txt
python3 -I - "$S" <<'PY' > $S/to_c2.txt
import csv, sys
S = sys.argv[1] + "/"
held = set(open(S + "d_held2.txt").read().split())
order = [r["scene_id"] for r in csv.DictReader(open("/home/test/rss_real2sim_pipeline/queue/queue.csv")) if r["scene_id"] in held]
n = 30; step = max(1, len(order) // n)
print("\n".join(order[i] for i in range(step // 2, len(order), step)[:n]))
PY
ssh -o BatchMode=yes rss-d-u 'n=0; while read s; do [ -n "$s" ] || continue; src=/autodl-fs/data/rss/hosts/D/sources/$s; dst=/autodl-fs/data/rss/hosts/C/sources/$s; if [ -e $src/job.json.hold ] && [ ! -e $src/job.json ] && ! ls -d /autodl-fs/data/rss/hosts/D/results/${s}__* >/dev/null 2>&1 && [ ! -e $dst ]; then mv $src $dst && n=$((n+1)); fi; done; echo "moved $n clips D -> C"' < $S/to_c2.txt 2>&1 | grep -v setlocale >> $LOG
sed -i 's/^rss-c-u 4$/rss-c-u 8/' /home/test/rss_real2sim_pipeline/runner/hosts.txt
ssh -n -o BatchMode=yes rss-c-u 'sed -i "s/--gpus 0,1 --per-gpu 1 --agents codex/--gpus 0,1 --per-gpu 2 --agents codex/; s/--ready 2 >>/--ready 4 >>/; s/(gpus 0,1 x 1)/(gpus 0,1 x 2)/" ~/rss/runner/start_c.sh; grep -c "per-gpu 2" ~/rss/runner/start_c.sh' 2>&1 | grep -v setlocale >> $LOG
ssh -f -n -o BatchMode=yes rss-c-u 'cd ~/rss/runner && nohup setsid bash drain_restart_c.sh > drain_restart_c_switch.log 2>&1 < /dev/null &' 2>/dev/null
echo "$(date +%T) C pilot drain-restart to 4 workers started" >> $LOG
