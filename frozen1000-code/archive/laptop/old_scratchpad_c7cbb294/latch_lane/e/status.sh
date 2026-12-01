#!/bin/bash
# latch1 lane on E at a glance: runner, scenes running, counts, cost, loops, last digest lines
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
ssh -n -o BatchMode=yes rss-e-u 'T=/home/rss/latch1; echo "runner: $(pgrep -f "[r]unner.py --retrofit $T/" | head -1 || echo none)"; grep -E "retrofit with|in [0-9]+ s$|error" $T/runner/run.out | tail -4; echo "finished: $(ls $T/results/*/status.json 2>/dev/null | wc -l) / 58 on E (6 done on C)"; echo "waiting/running twins: $(ls -d $T/sources/*/twin 2>/dev/null | wc -l)"; df -h /root/autodl-tmp | tail -1 | awk "{print \"E local disk free: \"\$4}"' 2>&1 | grep -v setlocale
echo "pull loop: $(pgrep -f '^bash \./pull_retrofits_latch1_e\.sh' | tr '\n' ' ')  push loop: $(pgrep -f '^bash \./push_latch1_e\.sh' | tr '\n' ' ')  STOP: $([ -e $S/latch_lane/e/STOP ] && echo yes || echo no)"
head -2 $S/latch_lane/e_cost.txt 2>/dev/null | tail -1
echo "digest (E): delivered $(grep -c 'DELIVERED \[E' $S/latch_lane_digest.txt)  failed $(grep -c 'FAILED \[E' $S/latch_lane_digest.txt)"
tail -4 $S/latch_lane_digest.txt
