#!/bin/bash
cd "$(dirname "$0")"
tr '\t' '\n' < upload.tsv | xargs -n2 -P3 ./stage.sh >> staged.log 2>&1
echo "runner done" >> staged.log
