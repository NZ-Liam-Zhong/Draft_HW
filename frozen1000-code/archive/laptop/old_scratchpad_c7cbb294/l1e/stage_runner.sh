#!/bin/bash
cd "$(dirname "$0")"
until grep -q "runner done" ../l1r/staged.log 2>/dev/null; do sleep 30; done
tr '\t' '\n' < upload.tsv | xargs -n2 -P3 ./stage.sh >> staged.log 2>&1
echo "runner done" >> staged.log
