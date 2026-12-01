#!/bin/bash
# Deterministic-planner batch for THIS VM (2026-11-12): plan the missing operations of every scene whose Level 2 /
# Level 2a twins live here (plan_level2op.py, by action: one strict group per still-missing by-action group, groups
# already shown skipped), then run planner.py SID K --record --upload on free Isaac slots only.
#   setsid nohup bash ~/rss/isaac_doab/level2/planner_batch.sh [MAXJ] > ~/rss/doab_level2plan/_batch/loop.log 2>&1 &
# * at most MAXJ planner jobs at once (default 2 on a 4-slot VM, 3 on 8 slots); a job starts only while an Isaac
#   slot lock is free (dq sessions are never preempted: the slot wrapper queues, it never takes a held slot)
# * a scene with a dq.py session running (any level) is deferred until that session ends (re-checked each pass)
# * each group is claimed once across VMs: gs://rss-frozen1000-sync/planner_claims/<sid>__g<K> (create-if-absent)
# * idempotent: groups with a finished result.json here are skipped
# Stop: kill the bash PID in ~/rss/doab_level2plan/_batch/loop.pid (running planner jobs finish on their own).
cd ~/rss || exit 1
PY=~/rss/robosimstudio/.venv/bin/python
S=~/rss/doab_level2plan/_batch; mkdir -p $S/logs
echo $$ > $S/loop.pid
NS=$(ls /tmp/isaac_slot_* 2>/dev/null | wc -l); [ "$NS" -ge 1 ] || NS=4
MAXJ=${1:-$([ "$NS" -ge 8 ] && echo 3 || echo 2)}
CLAIM=gs://rss-frozen1000-sync/planner_claims
LIVE=~/rss/robosimstudio/examples/live/twins

free_slots() {
  local n=0 f
  for f in /tmp/isaac_slot_*; do flock -n "$f" true 2>/dev/null && n=$((n + 1)); done
  echo $n
}
mine() { ls $S/running 2>/dev/null | wc -l; }
mkdir -p $S/running

if [ ! -s $S/q.txt ] || [ -n "$REPLAN" ]; then
  sids=$(ls -d $LIVE/*__level2 $LIVE/*__level2a 2>/dev/null | sed 's#.*/##; s/__level2a$//; s/__level2$//' | sort -u)
  echo "$(date +%T) planning $(echo $sids | wc -w) scenes"
  $PY plan_level2op.py $sids --queue $S/q.txt --plan $S/plan.tsv > $S/plan.log 2>&1
  echo "$(date +%T) queue: $(wc -l < $S/q.txt) groups"
fi

todo=$(cat $S/q.txt)
while [ -n "$todo" ]; do
  next=""
  while IFS=$'\t' read -r sid k; do
    [ -n "$sid" ] || continue
    W=~/rss/doab_level2plan/${sid}__g$k
    [ -f $W/result.json ] && continue
    if pgrep -f -- "/dq.py $sid " > /dev/null; then next+="$sid	$k"$'\n'; continue; fi
    # wait for room: our cap and a free Isaac slot
    while [ "$(mine)" -ge "$MAXJ" ] || [ "$(free_slots)" -lt 1 ]; do sleep 15; done
    if pgrep -f -- "/dq.py $sid " > /dev/null; then next+="$sid	$k"$'\n'; continue; fi
    if ! echo "$(hostname) $(date -u +%FT%T)" | gcloud storage cp --if-generation-match=0 - $CLAIM/${sid}__g$k > /dev/null 2>&1; then
      owner=$(gcloud storage cat $CLAIM/${sid}__g$k 2>/dev/null | awk '{print $1}')
      [ "$owner" = "$(hostname)" ] || { echo "$(date +%T) $sid g$k: claimed by $owner, skip"; continue; }
    fi
    echo "$(date +%T) start $sid g$k (free slots $(free_slots), running $(mine))"
    touch $S/running/${sid}__g$k
    ( $PY ~/rss/isaac_doab/level2/planner.py "$sid" "$k" --record --upload < /dev/null > $S/logs/${sid}__g$k.log 2>&1
      tail -1 $S/logs/${sid}__g$k.log >> $S/results.jsonl
      rm -f $S/running/${sid}__g$k ) < /dev/null &
    sleep 20   # let the job take its slot before counting free slots again
  done <<< "$todo"
  todo="$next"
  [ -n "$todo" ] && { echo "$(date +%T) deferred (dq running): $(echo "$todo" | grep -c .)"; sleep 120; }
done
wait
echo "$(date +%T) batch done"
