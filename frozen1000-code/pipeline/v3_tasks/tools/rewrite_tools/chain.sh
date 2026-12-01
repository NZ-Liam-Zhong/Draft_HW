#!/bin/bash
# runs helper batches sequentially on one key
k=$1; shift
for b in "$@"; do OUT_DIR=$PWD/reports bash ~/Lambda2/autonomy/tools/helper.sh rw_$b sonnet $k $PWD/prompt_$b.md; done
