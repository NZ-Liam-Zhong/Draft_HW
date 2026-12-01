#!/bin/bash
# Pause the latch1 lane (user, 2026-11-06: keep Azure at 8 Codex sessions): hide pushed-but-unstarted sources, let the
# running scene finish, then stop the lane runner. The pull loop keeps delivering. Resume: restart_after.sh-style
# (un-hide sources/*/twin.hold, bash /home/rss/latch1/start.sh, restart push_latch1.sh).
R=/home/rss/latch1; sid=$1
ssh -n -o BatchMode=yes rss-c-u "for t in $R/sources/*/twin; do s=\$(basename \$(dirname \$t)); [ \"\$s\" = \"$sid\" ] && continue; [ -e $R/results/\${s}__codex/status.json ] && continue; mv \$t \$t.hold && echo hid \$s; done" 2>&1 | grep -v setlocale
until ssh -n -o BatchMode=yes rss-c-u "test -f $R/results/${sid}__codex/status.json" 2>/dev/null; do sleep 30; done
sleep 40
ssh -n -o BatchMode=yes rss-c-u "for p in \$(pgrep -f '[r]unner.py --retrofit $R/'); do kill \$p; done; sleep 5; pgrep -af '[r]unner.py --retrofit $R/' || echo 'latch1 runner stopped'" 2>&1 | grep -v setlocale
echo "$(date +%T) latch1 lane paused after $sid"
