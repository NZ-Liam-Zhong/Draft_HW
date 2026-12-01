#!/bin/bash
# Every 6 h (2026-11-06): C pilot attempts of finished scenes on the NAS (>2 h), diag working copies idle >6 h with no
# queued job, and agents' isaac_try check folders >6 h old. Same rules as the approved D clean-ups.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
while true; do
  sleep 21600
  bash $S/prune_c_attempts.sh --delete >> $S/housekeep_c.log 2>&1
  ssh -n -o BatchMode=yes rss-c 'cd /autodl-fs/data/rss/hosts/C; n=0; for d in diag/*; do b=$(basename $d); [ "$b" = seatwork ] && continue; ls exportq/diag_$b.* >/dev/null 2>&1 && continue; [ $(( $(date +%s) - $(stat -c %Y $d) )) -lt 21600 ] && continue; n=$((n+$(find $d | wc -l))); rm -rf -- "$d"; done; m=0; for d in isaac_try/*; do [ $(( $(date +%s) - $(stat -c %Y $d) )) -lt 21600 ] && continue; m=$((m+$(find $d | wc -l))); rm -rf -- "$d"; done; echo "$(date +%T) diag $n, isaac_try $m files deleted; $(df -i /autodl-fs/data | tail -1 | awk "{print \$4}") free"' 2>&1 | grep -v setlocale >> $S/housekeep_c.log
done
