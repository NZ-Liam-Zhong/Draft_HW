#!/bin/bash
# run a command on rss-fix-l4j (plain ssh; laptop gcloud auth expired)
timeout ${TO:-300} ssh -o BatchMode=yes -o ConnectTimeout=20 rss-fix-l4j.asia-southeast1-c.domino-514406 "$*" 2>&1 | grep -v "^Warning\|^$"
