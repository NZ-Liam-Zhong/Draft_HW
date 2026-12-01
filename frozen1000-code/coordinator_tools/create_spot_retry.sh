#!/bin/bash
# create_spot_retry.sh VM: recreate a deleted Spot runner in whichever zone (c, a, b) first has L4 capacity; retry every 15 min, up to 12 h.
set -u; VM=$1; P="--project domino-514406"; T=~/rss_coordinator/tools; SP=/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad
ip=$(gcloud compute addresses describe ${VM}-ip --region asia-southeast1 $P --format='value(address)') || exit 1
SA=$(gcloud compute instances describe rss-pool-s16 --zone asia-southeast1-a $P --format='value(serviceAccounts[0].email)')
for i in $(seq 48); do
  [ -e ~/rss_coordinator/autoscale.STOP ] && exit 0
  for z in asia-southeast1-c asia-southeast1-a asia-southeast1-b; do
    if gcloud compute instances create $VM --zone $z $P --machine-type g2-standard-32 --accelerator type=nvidia-l4,count=1 \
      --provisioning-model SPOT --instance-termination-action STOP --maintenance-policy TERMINATE \
      --labels pool=spot,experiment=none --service-account "$SA" \
      --scopes https://www.googleapis.com/auth/devstorage.read_write,https://www.googleapis.com/auth/logging.write,https://www.googleapis.com/auth/monitoring.write \
      --create-disk=boot=yes,auto-delete=yes,source-snapshot=rss-pool-snap-20261115,size=300GB,type=pd-balanced \
      --address $ip --metadata-from-file startup-script=$SP/startup.sh >/dev/null 2>&1; then
      echo "$(date -u +%FT%TZ) $VM created in $z"; sleep 90; bash $T/setup_pool_vm.sh $VM $z 2>&1 | tail -3; exit 0
    fi
  done
  echo "$(date -u +%FT%TZ) $VM: no capacity in c/a/b, retry in 15 min"; sleep 900
done
