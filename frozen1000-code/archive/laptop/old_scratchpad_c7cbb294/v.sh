#!/bin/bash
# usage: v.sh 'remote command'   (direct ssh; gcloud auth expired)
timeout ${T:-120} ssh -o BatchMode=yes -o ConnectTimeout=15 rss-fix-l4h.asia-southeast1-c.domino-514406 "$1" 2>&1 | grep -v -e '^Warning' -e 'known_hosts'
