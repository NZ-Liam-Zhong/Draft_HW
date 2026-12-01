#!/bin/bash
# move_spot_zone.sh VM OLDZONE [NEWZONE]: recreate a capacity-stuck Spot runner in another zone (user-approved 2026-11-16).
# Same name, same regional static IP, same machine/GPU/labels/SA/scopes/startup script; boot disk from rss-pool-snap-20261115.
# Then setup_pool_vm.sh (ssh entry, pool_runner, vm_sync). Only acts on a TERMINATED Spot runner.
set -u; VM=$1; OZ=$2; NZ=${3:-asia-southeast1-c}; P="--project domino-514406"; T=~/rss_coordinator/tools
SP=/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad
st=$(gcloud compute instances describe $VM --zone $OZ $P --format='value(status,labels.pool)' 2>/dev/null)
[ "$st" = "TERMINATED	spot" ] || { echo "$VM: not a TERMINATED spot runner in $OZ ($st); skip"; exit 1; }
ip=$(gcloud compute addresses describe ${VM}-ip --region asia-southeast1 $P --format='value(address)') || exit 1
SA=$(gcloud compute instances describe rss-pool-s16 --zone asia-southeast1-a $P --format='value(serviceAccounts[0].email)')
echo "$VM: delete in $OZ (ip $ip kept)"; gcloud compute instances delete $VM --zone $OZ $P --quiet 2>&1 | tail -1
echo "$VM: create in $NZ"
gcloud compute instances create $VM --zone $NZ $P --machine-type g2-standard-32 --accelerator type=nvidia-l4,count=1 \
  --provisioning-model SPOT --instance-termination-action STOP --maintenance-policy TERMINATE \
  --labels pool=spot,experiment=none --service-account "$SA" \
  --scopes https://www.googleapis.com/auth/devstorage.read_write,https://www.googleapis.com/auth/logging.write,https://www.googleapis.com/auth/monitoring.write \
  --create-disk=boot=yes,auto-delete=yes,source-snapshot=rss-pool-snap-20261115,size=300GB,type=pd-balanced \
  --address $ip --metadata-from-file startup-script=$SP/startup.sh 2>&1 | tail -2 || exit 1
sleep 60; bash $T/setup_pool_vm.sh $VM $NZ 2>&1 | tail -4
