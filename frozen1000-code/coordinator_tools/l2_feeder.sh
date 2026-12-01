#!/bin/bash
# l2_feeder.sh [--dry-run] [--once] -- laptop loop (10 min): L1 re-score VALID -> Level 2 pool jobs (step 7 of the ops plan).
# Input: l1rs/l2_feed.tsv  (utc <TAB> sid <TAB> fid), appended by orch.py's L2 hook when a re-score is GOAL VALID.
# For each new sid: needs groups in gs://.../level2gap/queue.tsv and an authored graph gs://.../level2gap/graphs/<sid>/;
# otherwise logged as skipped. Queues via l2op's template script jobpool/inputs/l2op/toolkit/l2_queue.sh (prio 6, publish on),
# run on the bucket VM. Fed sids: ~/rss_coordinator/l2_fed.tsv (never fed twice for the same toolkit). Log: l2_feeder.log
set -u
FEED=${L2FEED:-/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/l2_feed.tsv}
FED=~/rss_coordinator/l2_fed.tsv; LOG=~/rss_coordinator/l2_feeder.log; touch $FED
BVM=rss-fix-l4d.asia-southeast1-c.domino-514406; S="ssh -n -o BatchMode=yes -o ConnectTimeout=20"
DRY=0; ONCE=0; for a in "$@"; do [ $a = --dry-run ] && DRY=1; [ $a = --once ] && ONCE=1; done
log(){ echo "$(date -u +%FT%TZ) $([ $DRY = 1 ] && echo '[dry] ')$*" >> $LOG; }
while true; do
  [ -e ~/rss_coordinator/l2_feeder.STOP ] && { log "STOP"; exit 0; }
  if [ -s $FEED ]; then
    new=$(awk -F'\t' 'FILENAME==ARGV[1]{f[$2]=1; next} !f[$2] && !s[$2]++ {print $2}' $FED $FEED)
    if [ -n "$new" ]; then
      ok=$(timeout 600 $S $BVM "B=gs://rss-frozen1000-sync/level2gap; gsutil cat \$B/queue.tsv | cut -f1 | sort -u > /tmp/l2q.txt
        for s in $(echo $new); do grep -qx \$s /tmp/l2q.txt || { echo NOGROUPS \$s; continue; }
          gsutil -q ls \$B/graphs/\$s/ >/dev/null 2>&1 && echo OK \$s || echo NOGRAPH \$s; done")
      grep -v '^OK' <<< "$ok" | while read -r why s; do [ -n "$s" ] && log "skip $s ($why)" && [ $DRY = 0 ] && printf '%s\t%s\t%s\n' "$(date -u +%FT%TZ)" $s "skip:$why" >> $FED; done
      go=$(awk '$1=="OK"{print $2}' <<< "$ok")
      if [ -n "$go" ]; then
        args=$([ $DRY = 1 ] && echo -n "-n ")
        out=$(timeout 900 $S $BVM "cd /tmp && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/l2_queue.sh l2_queue_feed.sh && bash l2_queue_feed.sh -p 6 $args$(echo $go)" 2>&1)
        log "l2_queue: $(echo "$out" | tr '\n' ';' | cut -c1-900)"
        [ $DRY = 1 ] || for s in $go; do grep -q "queued .*_l2op_l2_${s}_" <<< "$out" && printf '%s\t%s\tqueued\n' "$(date -u +%FT%TZ)" $s >> $FED; done
      fi
    fi
  fi
  [ $ONCE = 1 ] && exit 0; sleep 600
done
