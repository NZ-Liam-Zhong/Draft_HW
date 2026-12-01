#!/bin/bash
# xfer VM ZONE SRCDIR SID
vm=$1; zone=$2; src=$3; sid=$4
gcloud compute ssh $vm --zone $zone --command "cd ~/rss/$src && tar cf - isaac twin" 2>/dev/null | \
 gcloud compute ssh rss-fix-l4g --zone asia-southeast1-c --command "mkdir -p ~/rss/prim_test/$sid && cd ~/rss/prim_test/$sid && tar xf - && du -sh ." 2>&1 | tail -1
