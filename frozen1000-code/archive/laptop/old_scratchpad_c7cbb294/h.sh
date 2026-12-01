#!/bin/bash
gcloud compute ssh rss-fix-l4h --zone asia-southeast1-c --project domino-514406 --command "$1" 2>&1 | grep -v -e '^Warning' -e 'Updating project' -e 'known_hosts'
