#!/bin/bash
# latch1 lane: free the shared disk after a scene was pulled: its source twin, the live twin copy, the bundle and the
# orig copies (status.json, retrofit.diff and the logs stay, so the runner never redoes it). usage: cleanup.sh <scene_id>
T=/home/rss/latch1; s=$1; n=${s}__codex
[ -n "$s" ] && [ -f $T/results/$n/status.json ] || { echo "not finished: $s"; exit 1; }
pgrep -f "[s]erve .*twins/$n/" >/dev/null && { echo "page still up: $n"; exit 1; }
rm -rf -- "$T/sources/$s" "$T/results/$n/isaac" "$T/results/$n/orig" "/autodl-fs/data/rss/shared/robosimstudio/examples/live/twins/$n"
echo "cleaned $s"
