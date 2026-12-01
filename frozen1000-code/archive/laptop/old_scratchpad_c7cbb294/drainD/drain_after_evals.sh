#!/bin/bash
# drain_after_evals.sh (user-approved 2026-11-07): once D's 10 remaining eval rebuilds have finished (status.json, or
# blocked by the content filter), drain D (stop feeder, hold released-but-unstarted clips, let builds in progress finish)
# and restart it from start_d.sh (current 7-worker layout) via restart_d.sh 1. The restart rebuilds aee1d1f8 and loads
# the approved fidelity.py + runner rigid-fix. Log: drain.log next to this script. Nothing is deleted.
IDS="egoinfinity__84d6a129f48e4aea8a256564a738e8db egoinfinity__GX011295_24050c68d6aa egoinfinity__GX011552_571886955dda egoinfinity__Video_2bcd9d92b6c9 egoinfinity__Video_3e274029bb41 egoinfinity__Video_8bc3521c5a3f egoinfinity__Video_cbb2f78c881c egoinfinity__a2d9ed4881a4429b93dc8c141cea6a19 egoinfinity__a49865cb4f894fdca772d8a26ce6c9ba egoinfinity__b80fb5cca9ec4654b60bdb65c6ad9fe9"
LOG=$(dirname $0)/drain.log; log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
d() { timeout 120 ssh -n -o BatchMode=yes rss-d-u "$1" 2>&1 | grep -v setlocale; }
log "waiting for 10 D evals"
while :; do
  left=$(d "n=0; for s in $IDS; do [ -f ~/rss/results/\${s}__codex/status.json ] || [ -d ~/rss/results/\${s}__blocked ] || n=\$((n+1)); done; echo \$n" | tail -1)
  [ "$left" = 0 ] && break; sleep 300
done
log "all 10 evals finished; draining D"
d "pkill -f '[f]eeder.py --round'; cd ~/rss; n=0; for j in sources/*/job.json; do [ -e \$j ] || continue; s=\$(basename \$(dirname \$j)); ls -d results/\${s}__* >/dev/null 2>&1 || { mv \$j \$j.hold; n=\$((n+1)); }; done; echo held \$n" >> $LOG
while :; do  # keep the feeder down (the Azure throttle may restart it) until builds in progress finish
  busy=$(d "pkill -f '[f]eeder.py --round'; n=0; for x in ~/rss/results/*__codex/; do [ -f \$x/status.json ] || n=\$((n+1)); done; echo \$n" | tail -1)
  [ "$busy" = 0 ] && break; sleep 60
done
log "builds finished; restarting D"
d "cd ~/rss/runner && bash restart_d.sh 1" >> $LOG
log "done: $(d "pgrep -fc '[r]unner.py --gpus'; pgrep -fc '[f]eeder.py --round'" | tr '\n' ' ')"
