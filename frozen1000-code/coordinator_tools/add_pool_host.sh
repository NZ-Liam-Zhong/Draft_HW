#!/bin/bash
# add_pool_host.sh VM ZONE : ~/.ssh/config entry + fleet.tsv row for a pool VM (static IP from its reserved address)
VM=$1; Z=$2; P="--project domino-514406"; H=$VM.$Z.domino-514406
IP=$(gcloud compute addresses describe $VM-ip --region asia-southeast1 $P --format='value(address)')
ID=$(gcloud compute instances describe $VM --zone $Z $P --format='value(id)')
grep -q "^Host $H\$" ~/.ssh/config || printf '\nHost %s\n    HostName %s\n    IdentityFile /home/test/.ssh/google_compute_engine\n    UserKnownHostsFile=/home/test/.ssh/google_compute_known_hosts\n    HostKeyAlias=compute.%s\n    IdentitiesOnly=yes\n    CheckHostIP=no\n    StrictHostKeyChecking=accept-new\n' $H $IP $ID >> ~/.ssh/config
grep -q "^$VM	" ~/rss_coordinator/tools/fleet.tsv || printf '%s\t%s\tspot\n' $VM $Z >> ~/rss_coordinator/tools/fleet.tsv
timeout 40 ssh -o BatchMode=yes -o ConnectTimeout=20 $H 'echo $(hostname) $(nproc) cores; nvidia-smi --query-gpu=name,memory.used --format=csv,noheader'
