#!/bin/bash
# vcp.sh LOCAL REMOTE_PATH
scp -q -o BatchMode=yes rss-fix-l4h.asia-southeast1-c.domino-514406 2>/dev/null; scp -q -o BatchMode=yes "$1" "rss-fix-l4h.asia-southeast1-c.domino-514406:$2"
