#!/bin/bash
# Every 3 min: for scenes in ~/rss/l2_extra20.txt whose full-task Level 2 finished on THIS VM and is not DOABLE, plan
# their missing operation groups once (plan_level2op.py over this VM's Level 2/2a runs) and run them with
# dqq.py --level level2op (25 min each), using only free Isaac slots. A group is never queued twice
# (~/rss/auto_l2op/queued.txt). Start: setsid nohup bash ~/rss/auto_l2op.sh > ~/rss/auto_l2op/loop.log 2>&1 &
cd ~/rss
# scenes this VM owns (its l2x_* list); falls back to l2_extra20.txt. Groups are also claimed in the bucket
# (gs://.../auto_l2op/claims/<sid>__g<k>, create-if-absent) so no two VMs ever queue the same group.
case "$(hostname)" in
  rss-fix-l4) LIST=${AUTO_L2OP_LIST:-$HOME/rss/l2x_a.txt};;
  rss-fix-l4d) cat ~/rss/l2x_batch1.txt ~/rss/l2x_d.txt 2>/dev/null > ~/rss/.l2x_l4d_all.txt; LIST=${AUTO_L2OP_LIST:-$HOME/rss/.l2x_l4d_all.txt};;
  rss-fix-l4f) LIST=${AUTO_L2OP_LIST:-$HOME/rss/l2x_f.txt};;
  *) LIST=${AUTO_L2OP_LIST:-$HOME/rss/l2_extra20.txt};;
esac
[ -s "$LIST" ] || LIST=$HOME/rss/l2_extra20.txt
CLAIM=gs://rss-frozen1000-sync/auto_l2op/claims
S=~/rss/auto_l2op; mkdir -p $S/planned $S/batches; touch $S/queued.txt
PY=~/rss/robosimstudio/.venv/bin/python
SLOTS=${DOAB_ISAAC_SLOTS:-4}
KEYS=$(ls ~/.claude-rss/k*.env 2>/dev/null | paste -sd, -)
n=0
while true; do
  # 1. plan newly finished, not-DOABLE scenes (once each)
  for sid in $(grep -v '^#' "$LIST" | awk '{print $1}'); do
    r=~/rss/doab_level2/$sid/result.json
    [ -f "$r" ] || continue
    [ -f $S/planned/$sid ] && continue
    v=$(python3 -c "import json;print(json.load(open('$r')).get('verdict_line',''))" 2>/dev/null)
    case "$v" in DOABLE*) echo "$(date +%T) $sid $v: nothing to do"; echo "$v" > $S/planned/$sid; continue;; esac
    $PY plan_level2op.py "$sid" --queue $S/q_$sid.txt --plan $S/plan_$sid.tsv >> $S/plan.log 2>&1
    echo "$(date +%T) planned $sid ($v): $(wc -l < $S/q_$sid.txt 2>/dev/null || echo 0) missing groups"
    echo "$v" > $S/planned/$sid
  done
  # 2. queue not-yet-queued groups into free Isaac slots
  pending=$(cat $S/q_*.txt 2>/dev/null | grep -v -x -F -f $S/queued.txt)
  running=$(pgrep -fc "dq.py .*--level" || true)
  free=$((SLOTS - running))
  if [ -n "$pending" ] && [ "$free" -gt 0 ]; then
    n=$((n + 1)); b=$S/batches/b$(date +%H%M%S)_$n.txt; : > $b
    while IFS= read -r line; do
      [ "$(wc -l < $b)" -ge "$free" ] && break
      echo "$line" >> $S/queued.txt   # decided once, whether we or another VM run it
      tag=$(echo "$line" | awk -F'\t' '{print $1"__g"$2}')
      echo "$(hostname) $(date -u +%FT%TZ)" > $S/.claim
      if gcloud storage cp -q --if-generation-match=0 $S/.claim $CLAIM/$tag >/dev/null 2>&1; then
        echo "$line" >> $b
      else
        echo "$(date +%T) $tag already claimed by another VM: skipped"
      fi
    done <<< "$pending"
    k=$(wc -l < $b)
    [ "$k" -eq 0 ] && { sleep 180; continue; }
    setsid nohup $PY dqq.py $b --keys "$KEYS" --slots $k --level level2op --minutes 25 \
        --port-base $((8900 + (n * 4) % 400)) > $b.log 2>&1 &
    echo "$(date +%T) started $k group(s) [$(paste -sd' ' $b | tr '\t' ':')] free=$free running=$running"
  fi
  sleep 180
done
