#!/bin/bash
# setup_pool_vm.sh VM ZONE : bring a new Spot runner into service (ssh/fleet entry, pool_runner copy, full vm_sync + verify,
# then pool_runner install = @reboot cron + loop). The runner only starts claiming after a clean sync (.vm_sync_ok, no HOLD_SYNC).
set -u; VM=$1; Z=$2; T=~/rss_coordinator/tools; H=$VM.$Z.domino-514406; S="ssh -n -o BatchMode=yes -o ConnectTimeout=20"
bash $T/add_pool_host.sh $VM $Z 2>&1 | grep -v Warning | head -2
for i in $(seq 20); do $S $H true 2>/dev/null && break; sleep 10; done
$S $H 'mkdir -p ~/rss/pool_runner' && scp -q -o BatchMode=yes $T/pool_runner.sh $H:rss/pool_runner/pool_runner.sh || { echo "$VM: copy failed"; exit 1; }
r=$(bash $T/vm_sync.sh $VM 2>&1); echo "$r" | grep -E 'MISMATCH|FAIL|SKIP' | head -3; echo "$r" | tail -1
echo "$r" | tail -1 | grep -q 'rc=0' || { echo "$VM: sync not clean, runner NOT installed"; exit 1; }
$S $H 'bash ~/rss/pool_runner/pool_runner.sh install >/dev/null 2>&1; sleep 3; echo "$(hostname) runner=$(fuser ~/rss/pool_runner/runner2.flock 2>/dev/null | wc -w)holders cron=$(crontab -l | grep -c pool_runner) sync_ok=$(cat ~/rss/.vm_sync_ok)"'
