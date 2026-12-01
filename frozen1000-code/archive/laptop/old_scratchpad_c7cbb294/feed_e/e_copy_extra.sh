#!/bin/bash
# C side: stage a delivered-but-failing rebuild's source for Claude on E (user-approved 2026-11-06). Nothing on this
# host is renamed (its results/<id>__codex/status.json already stops the runner here).   e_copy_extra.sh <id> <xfer>
s=$1; X=$2; S=~/rss/sources/$s
[ -e $S/clip.mp4 ] || { echo "skip no_source"; exit 0; }
j=$(ls $S/job.json $S/job.json.* 2>/dev/null | head -1); [ -n "$j" ] || { echo "skip no_job"; exit 0; }
mkdir -p $X/$s.tmp
for f in clip.mp4 camera.json previous_attempts.md; do [ -e $S/$f ] && cp $S/$f $X/$s.tmp/; done
cp $j $X/$s.tmp/job.json && mv $X/$s.tmp $X/$s && echo claimed
