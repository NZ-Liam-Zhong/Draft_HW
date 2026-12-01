#!/bin/bash
# 17:45Z: if releases flowed in the last hour, swap loop7 (PID 1628677) -> loop8 (END 2026-11-16T06:00Z) at loop7's post-cycle sleep; kill that PID only
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release; P=1628677
while [ $(date +%s) -lt $(date -d '2026-11-15T17:45:00Z' +%s) ]; do sleep 60; done
n=$(python3 -I -c "
import datetime as D
c=D.datetime.now(D.timezone.utc)-D.timedelta(hours=1); k=0
for l in open('/mnt/nas/Finished_Scenes/Usable_Scenes_1278/RELEASE_LOG.tsv').read().splitlines()[1:]:
    f=l.split('\t')
    if len(f)>2 and f[2]!='BACKUP_MOVE':
        try:
            if D.datetime.fromisoformat(f[0])>=c: k+=1
        except Exception: pass
print(k)")
echo "CHECK $(date -u +%FT%TZ) release rows in last hour: $n"
[ "$n" -gt 0 ] || { echo "no release flow: not extending"; exit 0; }
while kill -0 $P 2>/dev/null; do
  kids=$(ps -o args= --ppid $P)
  if [ "$kids" = "sleep 2700" ] && flock -n $S/.cycle.lock true; then
    sp=$(ps -o pid= --ppid $P); kill $P; sleep 1; kill $sp 2>/dev/null
    echo "SWAP $(date -u +%FT%TZ) killed loop7 $P (+its sleep $sp)"; break
  fi
  sleep 20
done
nohup nice -n 19 $S/scripts/loop8.sh $S >> $S/loop.log 2>&1 &
echo "SWAP started loop8 pid $! $(date -u +%FT%TZ)"
