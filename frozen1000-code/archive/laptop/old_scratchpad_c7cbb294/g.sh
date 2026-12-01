#!/bin/bash
# run on rss-fix-l4g
timeout ${TO:-300} gcloud compute ssh rss-fix-l4g --project domino-514406 --zone ${Z:-asia-southeast1-c} --command "$*" 2>&1 | grep -v "^Warning\|^Updating\|^Existing host\|^$"
