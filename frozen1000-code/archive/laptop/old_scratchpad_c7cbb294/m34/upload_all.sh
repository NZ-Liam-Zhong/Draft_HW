#!/bin/bash
cd /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/m34
while IFS=$'\t' read -r p s; do
  [ -z "$p" ] && continue
  ./upload.sh "$p" "$s" &
  while [ $(jobs -r | wc -l) -ge 2 ]; do sleep 2; done
done < uploads.tsv
wait; echo ALLDONE
