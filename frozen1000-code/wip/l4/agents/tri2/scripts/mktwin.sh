#!/bin/bash
# mktwin.sh <base>: runs/<base>/twin_fix = twin with symlinked contents except task.json (copied)
D=~/rss/agents/tri2/runs/$1; cd $D || exit 1
mkdir -p twin_fix; for f in twin/*; do n=$(basename $f); [ "$n" = task.json ] && continue; ln -sfn ../twin/$n twin_fix/$n; done
[ -f twin_fix/task.json ] || cp twin/task.json twin_fix/task.json
