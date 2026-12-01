#!/bin/bash
# D/C side (as rss), for machine E's Claude builders (user-approved 2026-11-06): claim one WAITING eval clip for E
# (job.json.hold, or job.json not started -> job.json.on_E) and stage its source on the shared disk for E to take.
#   e_claim.sh <scene_id> <xfer dir>     prints: claimed | skip <why>
s=$1; X=$2; S=~/rss/sources/$s; R=~/rss/results
started() { compgen -G "$R/${s}__*" >/dev/null; }
started && { echo "skip started"; exit 0; }
[ -e $S/job.json.on_E ] && { echo "skip on_E"; exit 0; }
if [ -e $S/job.json.hold ]; then mv -n $S/job.json.hold $S/job.json.on_E 2>/dev/null || { echo "skip race"; exit 0; }
elif [ -e $S/job.json ]; then mv -n $S/job.json $S/job.json.on_E 2>/dev/null || { echo "skip race"; exit 0; }
else echo "skip absent"; exit 0; fi
[ -e $S/job.json.on_E ] || { echo "skip race"; exit 0; }
sleep 4
if started; then mv -n $S/job.json.on_E $S/job.json; echo "skip started_during_claim"; exit 0; fi
mkdir -p $X/$s.tmp
for f in clip.mp4 camera.json previous_attempts.md; do [ -e $S/$f ] && cp $S/$f $X/$s.tmp/; done
cp $S/job.json.on_E $X/$s.tmp/job.json
mv $X/$s.tmp $X/$s
echo claimed
