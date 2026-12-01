#!/bin/bash
# $1 id $2 path: scp to l4k staging, then copy to the bucket from l4k
V=rss-fix-l4k.asia-southeast1-c.domino-514406
ssh -o BatchMode=yes $V "mkdir -p ~/rss/m34/soft10_src/$1" && \
nice -n 19 scp -q -o BatchMode=yes "$2" $V:rss/m34/soft10_src/$1/ && \
ssh -o BatchMode=yes $V "gsutil -q cp ~/rss/m34/soft10_src/$1/$(basename "$2") gs://rss-frozen1000-sync/to_gcp/m34_src/$1/$(basename "$2")" && echo "ok $1" || echo "FAIL $1 $2"
