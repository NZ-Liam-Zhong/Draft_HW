#!/bin/bash
# spot_deploy_watch.sh -- laptop loop (60 s). shared_deploy.py does not deploy to the Spot runners (rss-pool-*), so:
# on every new deploy-ledger entry: HOLD_SYNC on each running Spot runner (pool_runner claims nothing), then vm_sync.sh
# on all of them in parallel (it verifies every file and clears HOLD_SYNC only on a full match). Log: spot_deploy_watch.log
set -u
T=~/rss_coordinator/tools; LOG=~/rss_coordinator/spot_deploy_watch.log; ST=~/rss_coordinator/.spot_deploy_last
S="ssh -n -o BatchMode=yes -o ConnectTimeout=20"; BVM=rss-fix-l4d.asia-southeast1-c.domino-514406
exec 7> ~/rss_coordinator/.spot_deploy_watch.flock; flock -n 7 || { echo already running; exit 1; }
log(){ echo "$(date -u +%FT%TZ) $*" >> $LOG; }
log "start pid=$$"
while [ ! -e ~/rss_coordinator/spot_deploy_watch.STOP ]; do
  last=$(timeout 90 $S $BVM 'gsutil ls gs://rss-frozen1000-sync/deploy/ledger/ | sort | tail -1' 2>/dev/null)
  if [ -n "$last" ] && [ "$last" != "$(cat $ST 2>/dev/null)" ]; then
    log "new deploy: ${last##*/}"
    vms=$(timeout 120 gcloud compute instances list --project domino-514406 --filter='labels.pool=spot AND status=RUNNING' --format='value(name,zone.basename())' < /dev/null)
    while read -r vm z; do [ -n "$vm" ] && timeout 30 $S $vm.$z.domino-514406 "mkdir -p ~/rss/pool_runner; echo 'deploy ${last##*/}: sync pending' > ~/rss/pool_runner/HOLD_SYNC" 7>&-; done <<< "$vms"
    while read -r vm z; do [ -n "$vm" ] && { r=$(bash $T/vm_sync.sh $vm 2>&1 7>&- | tail -1); log "vm_sync $vm: $r"; } & done <<< "$vms"; wait
    echo "$last" > $ST
  fi
  sleep 60 7>&-
done
log "STOP file; exit"
