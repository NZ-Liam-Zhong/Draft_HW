#!/bin/bash
# azure_throttle.sh [loop] (user-approved 2026-11-07): D runs 7 Codex workers and C 3 to fill idle Azure time.
# Every 5 min count Codex sessions (agent.jsonl touched in the last 30 min) that hit Azure auth/quota/rate errors
# (the watcher's pattern). If >= 3 on D+C together: step down to D 6 / C 2 (restart both runners; in-progress builds
# restart). Step back up to D 7 / C 3 only after 120 min with no such errors AND at least 3 h since the last change
# (the 120 min doubles after a step-up that failed within 1 h, up to 16 h; see once()).
# State in azure_throttle.state ("full|reduced <epoch of last change> <epoch of last error>"); log azure_throttle.log.
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad; ST=$S/azure_throttle.state; LOG=$S/azure_throttle.log
P='"status":(401|403|429)|rate limit|Rate limit|quota|Unauthorized|exceeded retry'
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
[ -f $ST ] || echo "full $(date +%s) 0" > $ST
count() { timeout 90 ssh -n -o BatchMode=yes $1 "find /home/rss/rss/runner/logs -name agent.jsonl -mmin -30 2>/dev/null | xargs -r grep -lE '$P' 2>/dev/null | wc -l" 2>/dev/null | grep -v setlocale | tail -1; }
set_d() {  # $1 = workers: GPU list cycles 0,1,2 so 7 -> 0,1,2,0,1,2,0
  g=$(python3 -c "print(','.join(str(i%3) for i in range($1)))")
  timeout 300 ssh -n -o BatchMode=yes rss-d-u "cd ~/rss/runner && sed -i -E 's/--gpus [0-9,]+ --per-gpu [0-9]+ --agents codex/--gpus $g --per-gpu 1 --agents codex/; s/--ready [0-9]+ >>/--ready $1 >>/' start_d.sh && bash restart_d.sh 1" 2>&1 | grep -v setlocale | tail -2 >> $LOG
}
set_c() {
  g=$(python3 -c "print(','.join(str(i%3) for i in range($1)))")
  timeout 300 ssh -n -o BatchMode=yes rss-c-u "cd ~/rss/runner && sed -i -E 's/--gpus [0-9,]+ --per-gpu [0-9]+ --agents codex/--gpus $g --per-gpu 1 --agents codex/; s/--ready [0-9]+ >>/--ready $1 >>/' start_c.sh && \
    pkill -f '[f]eeder.py --round'; tree() { for c in \$(pgrep -P \$1); do tree \$c; done; echo \$1; }; pids=''; for q in \$(pgrep -f '[r]unner.py --gpus'); do pids=\"\$pids \$(tree \$q)\"; done; \
    kill -TERM \$pids 2>/dev/null; sleep 12; kill -KILL \$pids 2>/dev/null; sleep 2; \
    for p in \$(pgrep -f '[r]eal2sim_agent.serve'); do n=\$(tr '\0' ' ' < /proc/\$p/cmdline | grep -o '\-\-scene \S*' | sed 's#.*/twins/##; s#/.*##'); [ -n \"\$n\" ] && [ ! -f ~/rss/results/\$n/status.json ] && kill -9 \$p; done; \
    bash start_c.sh" 2>&1 | grep -v setlocale | tail -1 >> $LOG
}
once() {
  read mode changed lasterr quiet < $ST; now=$(date +%s); quiet=${quiet:-7200}
  d=$(count rss-d-u); c=$(count rss-c-u); n=$(( ${d:-0} + ${c:-0} ))
  [ $n -gt 0 ] && lasterr=$now
  if [ "$mode" = full ] && [ $n -ge 3 ]; then
    # backoff (2026-11-08): a step-up that hits rate limits within 1 h doubles the quiet time needed for the next one
    # (max 16 h); a step-up that held for 1 h+ resets it to 2 h. Each step restarts D and C, so flapping loses builds.
    if [ $((now - changed)) -lt 3600 ]; then quiet=$(( quiet * 2 > 57600 ? 57600 : quiet * 2 )); else quiet=7200; fi
    log "Azure errors in $n sessions (D $d, C $c): stepping down to D 6 / C 2 (next step-up after $((quiet/3600)) h without errors)"; set_d 6; set_c 2; mode=reduced; changed=$now
  elif [ "$mode" = reduced ] && [ $((now - lasterr)) -ge $quiet ] && [ $((now - changed)) -ge 10800 ]; then
    log "no Azure errors for $((quiet/3600)) h: stepping back up to D 7 / C 3"; set_d 7; set_c 3; mode=full; changed=$now
  fi
  echo "$mode $changed $lasterr $quiet" > $ST
}
once
while [ "$1" = loop ]; do sleep 300; once; done
