#!/bin/bash
# up6.sh SID "accept note": upload ~/rss/fixes6/SID/out (+FIX.md) to fixes_staged; refuses if the dir exists from another agent
S=$1; cd ~/rss/fixes6/$S/out || exit 1; B=gs://rss-frozen1000-sync/fixes_staged/$S
[ -f FIX.md ] || { echo "no FIX.md"; exit 1; }
if gcloud storage ls $B/ >/dev/null 2>&1; then gcloud storage cat $B/VERIFY.json 2>/dev/null | grep -q '"agent": "fixer6"' || { echo "EXISTS (not fixer6): $B"; exit 1; }; fi
gcloud storage cp -q -r VERIFY.json FIX.md DIFF.patch goal_used.json staged_twin results $B/
if grep -q '"verdict": "PASS"' VERIFY.json; then echo "ACCEPTED $(date -u +%FT%H:%MZ) fixer6: $2" > ACCEPTED; gcloud storage cp -q ACCEPTED $B/ACCEPTED; echo ACCEPTED; fi
gcloud storage ls -r $B/ | grep -v '/$' | wc -l
