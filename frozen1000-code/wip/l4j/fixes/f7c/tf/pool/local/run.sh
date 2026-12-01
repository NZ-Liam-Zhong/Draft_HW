#!/bin/bash
for j in "$@"; do spec=~/rss/fixes/f7c/tf/pool/local/$j.md
 ( sed -n '/^## Setup/,/^## Run/p' $spec | grep -v '^##' | bash && sed -n '/^## Run/,/^## Output/p' $spec | grep -v '^##' | bash ) > ~/rss/fixes/f7c/tf/pool/local/$j.log 2>&1
done
