#!/bin/bash
# usage: claim_film.sh <jobfile-basename-without-.md>
set -u
G=gs://rss-frozen1000-sync/jobpool; J=$1
S=$(gsutil cat $G/queue/$J.md) || { echo "nospec"; exit 1; }
gsutil -q ls $G/claimed/$J.md 2>/dev/null && { echo "already claimed"; exit 1; }
for l in $J.lock $J.md.lock; do gsutil -q ls $G/queue/$l 2>/dev/null && { echo "locked $l"; exit 1; }; done
echo pool1 > /tmp/pool1.lock
gsutil -q cp -n /tmp/pool1.lock $G/queue/$J.lock && gsutil -q cp -n /tmp/pool1.lock $G/queue/$J.md.lock || exit 1
[ "$(gsutil cat $G/queue/$J.lock)" = pool1 ] && [ "$(gsutil cat $G/queue/$J.md.lock)" = pool1 ] || { echo "lock lost"; exit 1; }
gsutil -q mv $G/queue/$J.md $G/claimed/ && gsutil -q ls $G/claimed/$J.md || { echo "mv failed"; for l in $J.lock $J.md.lock; do [ "$(gsutil cat $G/queue/$l 2>/dev/null)" = pool1 ] && gsutil -q rm $G/queue/$l; done; exit 1; }
SETUP=$(echo "$S" | sed -n '/^## Setup/,/^## Run/p' | grep -v '^##')
RUN=$(echo "$S" | sed -n '/^## Run/,/^## Output/p' | grep -v '^##' | grep .)
echo "SETUP: $SETUP"; echo "RUN: $RUN"
bash -ec "$SETUP" || { echo "setup failed"; exit 2; }
ID=$(echo "$RUN" | awk '{print $3}')
mkdir -p ~/rss/pool/film/runs
setsid nohup bash -c "$RUN" > ~/rss/pool/film/runs/$ID.out 2>&1 < /dev/null &
sleep 2; echo "STARTED $ID pid=$(pgrep -f "filmjob.sh $ID" | head -1) $(date -u +%T)"
