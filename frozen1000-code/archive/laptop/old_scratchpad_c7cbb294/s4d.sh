#!/bin/bash
timeout ${T:-120} gcloud compute ssh rss-fix-l4d --zone asia-southeast1-c --project domino-514406 --command "$1" 2>&1 | grep -v -e '^Warning' -e 'External IP'
