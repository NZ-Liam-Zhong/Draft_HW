#!/bin/bash
# D/C side: stage an Azure content-blocked clip for E (Claude is not behind that filter; coordinator 2026-11-06).
# The blocked markers stay as they are (job.json.blocked, results/<id>__blocked) so this host never retries it;
# sent_to_E records the hand-over.   e_claim_blocked.sh <scene_id> <xfer dir>   prints: claimed | skip <why>
s=$1; X=$2; S=~/rss/sources/$s
[ -e $S/job.json.blocked ] || { echo "skip not_blocked"; exit 0; }
[ -e $S/sent_to_E ] && { echo "skip already_sent"; exit 0; }
mkdir -p $X/$s.tmp
for f in clip.mp4 camera.json previous_attempts.md; do [ -e $S/$f ] && cp $S/$f $X/$s.tmp/; done
cp $S/job.json.blocked $X/$s.tmp/job.json
mv $X/$s.tmp $X/$s && date -u +%FT%TZ > $S/sent_to_E
echo claimed
